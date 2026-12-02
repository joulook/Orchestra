"""Regression-test emitter: one test per minimal instance, in the framework's own test style.

Disposition of order-sensitive instances (contracts, emitter sections): an instance is emitted only if its expected
word, with the completion order erased, is the same for every order choice of the same answers (the caller passes
`order_insensitive` from the exploration). Otherwise no test is emitted and the disposition names the replay command.
"""
from __future__ import annotations

from collections import Counter

from .model import DEFAULT, Occ, Word

GRAPHFLOW = '''import pytest
from collections import Counter
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import DiGraphBuilder, GraphFlow
from autogen_ext.models.replay import ReplayChatCompletionClient


@pytest.mark.asyncio
async def test_graphflow_{id}() -> None:
    """{doc}"""
    agents = {{
{agents}
    }}
    builder = DiGraphBuilder()
{nodes}
{edges}
{entry}    flow = GraphFlow(participants=builder.get_participants(), graph=builder.build(), max_turns={bound})
    result = await flow.run(task="task")
    speakers = [m.source for m in result.messages if m.source != "user"]
{check}
'''

CREWAI = '''import contextvars

import pytest
from collections import Counter
from crewai.events.event_context import get_triggering_event_id
from crewai.flow.flow import Flow, and_, listen, or_, router, start


@pytest.mark.asyncio
async def test_flow_{id}() -> None:
    """{doc}"""
    trace: list = []
    visits: dict = {{}}
    finished: dict = {{}}       # MethodExecutionFinishedEvent id -> occurrence
    last: dict = {{}}           # method or label -> its latest completed (emitting) occurrence
    current = contextvars.ContextVar("current", default=None)
    and_inputs = {and_inputs}
    routers = {routers}

    def visit(name, arg):
        # the round of an occurrence is keyed by its cause: the and_ inputs' latest completions, the output token
        # it received, or the occurrence behind the engine's triggering event id (a router label); else the kickoff
        if name in and_inputs:
            cause = tuple(sorted(last[i] for i in and_inputs[name]))
        elif isinstance(arg, str) and "#" in arg:
            cause = arg
        else:
            cause = finished.get(get_triggering_event_id(), "kickoff")
        visits[name] = visits.get(name, 0) + 1
        occ = f"{{name}}#{{visits[name]}}"
        current.set(occ)
        trace.append((cause, name))
        return visits[name]

    class F(Flow):
        async def _execute_method(self, method_name, method, *args, **kwargs):
            result, fid = await Flow._execute_method(self, method_name, method, *args, **kwargs)
            occ = current.get()
            if fid is not None:
                finished[fid] = occ
            last[str(method_name)] = occ
            if str(method_name) in routers:
                last[str(result)] = occ
            return result, fid

{methods}

    result = await F().kickoff_async()
{check}
'''


def _cond_py(c) -> str:
    """A condition as GraphFlow source: a keyword string, or a lambda over the message text for a truth table."""
    if c is None:
        return "None"
    if c[0] == "kw":
        return repr(c[1])
    if c[0] == "tt":
        ks, table = c[1], sorted(sorted(s) for s in c[2])
        return (f"lambda m: frozenset(k for k in {list(ks)!r} if k in m.to_model_text()) in "
                f"{{{', '.join('frozenset(' + repr(s) + ')' for s in table)}}}")
    raise ValueError(c)


def _text(answer) -> str:
    """The representative message of an answer (as the GraphFlow adapter sends it)."""
    if isinstance(answer, frozenset):
        return " ".join(sorted(answer)) or "."
    return str(answer)


def emit(template: str, test_id: str, doc: str, instance, word: Word, bound: int,
         order_insensitive: bool) -> tuple[str | None, str]:
    """The regression test of one minimal instance as source text, with its disposition: (source, "emitted"),
    or (None, reason) when the expected word depends on the order choice. `template` is "graphflow" or "crewai";
    `word` is the expected word and `bound` the round bound of the test."""
    if not order_insensitive:
        return None, (f"not emitted: the expected word depends on the order choice; replay with "
                      f"orchestra.explore.replay on instance {test_id}")
    if template == "graphflow":
        return _graphflow(test_id, doc, instance, word, bound), "emitted"
    if template == "crewai":
        return _crewai(test_id, doc, instance, word), "emitted"
    raise ValueError(template)


def _graphflow(tid, doc, inst, word, bound) -> str:
    """A pytest test that builds the workflow with DiGraphBuilder, replays the instance's answers and checks the
    speakers round by round (as a multiset where a round has several speakers) and the stop reason."""
    w, ans = inst.workflow, inst.answer_map()
    agents = []
    for n in w.nodes:
        replies = [_text(ans[(n, v)]) for v in sorted(v for (m, v) in ans if m == n)] or ["."]
        agents.append(f'        "{n}": AssistantAgent("{n}", model_client=ReplayChatCompletionClient({replies!r})),')
    nodes = []
    for n in w.nodes:
        act = w.rule(n, DEFAULT)
        nodes.append(f'    builder.add_node(agents["{n}"]' + (f', activation="{act}"' if act != "all" else "") + ")")
    edges = []
    for e in w.edges:
        extra = ""
        if e.group is not None:
            extra = f', activation_group="{e.group}", activation_condition="{w.rule(e.dst, e.group)}"'
        edges.append(f'    builder.add_edge(agents["{e.src}"], agents["{e.dst}"], condition={_cond_py(e.cond)}{extra})')
    entry = "".join(f'    builder.set_entry_point(agents["{n}"])\n' for n in w.entry)
    rounds = [[o.node for o in r] for r in word.rounds()]
    if all(len(r) == 1 for r in rounds):
        check = f"    assert speakers == {[r[0] for r in rounds]!r}"
    else:
        lines = ["    pos = 0"]
        for r in rounds:
            lines.append(f"    assert Counter(speakers[pos:pos + {len(r)}]) == Counter({r!r})")
            lines.append(f"    pos += {len(r)}")
        lines.append("    assert pos == len(speakers)")
        check = "\n".join(lines)
    stop = {"complete": "Digraph execution is complete", "bound": "Maximum number of turns"}.get(word.end.kind)
    if stop:
        check += f"\n    assert {stop!r} in (result.stop_reason or '')"
    return GRAPHFLOW.format(id=tid, doc=doc, agents="\n".join(agents), nodes="\n".join(nodes),
                            edges="\n".join(edges), entry=entry, bound=bound, check=check)


def _crewai(tid, doc, inst, word) -> str:
    """Triggers are strings (method names or labels), so the order of the methods in the class does not matter and
    cycles work. The test attributes each occurrence to its cause as the adapter does (and_ inputs, output token,
    triggering event id) and compares one multiset per round, keyed by the cause: repeated router labels from
    different router occurrences stay apart. A start node with labels is a start router (@start() and @router)."""
    w, ans = inst.workflow, inst.answer_map()
    methods, and_inputs = [], {}
    for n in w.nodes:
        labels = w.labels_of(n)
        if not w.incoming(n):
            deco = "@start()" + (f"\n        @router(emit={list(labels)!r})" if labels else "")
        else:
            (rule, es), = w.groups(n).values()
            ins = [e.cond[1] if e.cond and e.cond[0] == "label" else e.src for e in es]
            trig = [repr(x) for x in ins]
            t = trig[0] if len(trig) == 1 else f"{'and_' if rule == 'all' else 'or_'}({', '.join(trig)})"
            if rule == "all" and len(ins) > 1:
                and_inputs[n] = sorted(ins)
            deco = f"@router({t}, emit={list(labels)!r})" if labels else f"@listen({t})"
        if labels:
            by_visit = [ans[(n, v)] for v in sorted(v for (m, v) in ans if m == n)]
            ret = f"{by_visit!r}[v - 1]"
        else:
            ret = f"f\"{n}#{{v}}\""
        methods.append(f"        {deco}\n        async def {n}(self, arg=None):\n"
                       f"            v = visit({n!r}, arg)\n            return {ret}\n")

    def key(cause):
        if cause == "kickoff":
            return "kickoff"
        if isinstance(cause, frozenset):
            return tuple(sorted(f"{n}#{v}" for n, v in cause))
        return f"{cause[0]}#{cause[1]}"

    expected = {}
    for e in word.events:
        for o in e.round:
            k = (key(e.cause), o.node)
            expected[k] = expected.get(k, 0) + 1
    check = f"    assert Counter(trace) == Counter({expected!r})  # one multiset per round, keyed by its cause"
    if word.end.value is not None:
        check += f"\n    assert result == {word.end.value!r}"
    routers = sorted(n for n, _ in w.labels)
    return CREWAI.format(id=tid, doc=doc, methods="\n".join(methods), check=check, and_inputs=repr(and_inputs),
                         routers=repr(set(routers)) if routers else "set()")
