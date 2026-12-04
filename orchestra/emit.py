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
from crewai.flow.flow import Flow, and_, listen, or_, router, start


@pytest.mark.asyncio
async def test_flow_{id}() -> None:
    """{doc}"""
    trace: list = []
    visits: dict = {{}}
    last: dict = {{}}           # method or label -> its latest completed (emitting) occurrence
    order: list = []          # completed occurrences in completion order
    current = contextvars.ContextVar("current", default=None)
    and_inputs = {and_inputs}
    inputs = {inputs}           # other listeners -> their inputs (methods or labels)
    routers = {routers}
    unmatched = {{n: [] for n in inputs}}        # emissions of a listener's inputs not yet matched to a start
    and_pending = {{n: [] for n in and_inputs}}  # (input, emission) since an and_ listener's last start

    def visit(name, arg):
        # the round of an occurrence is keyed by its cause, matched as the contract says: an and_ listener to the
        # first point at which every input has emitted since its last start; another listener to an emission of
        # its inputs not yet matched (the token it received if it names one, else the latest); a start: the kickoff
        if name in and_inputs:
            seen, cause = {{}}, None
            for j, (i, o) in enumerate(and_pending[name]):
                seen[i] = o
                if all(x in seen for x in and_inputs[name]):
                    cause = tuple(sorted(seen[x] for x in and_inputs[name]))
                    del and_pending[name][: j + 1]
                    break
            if cause is None:
                cause = tuple(sorted(last.get(i, "?") for i in and_inputs[name]))
        elif name in inputs:
            pool = unmatched[name]
            if isinstance(arg, str) and arg in pool:
                pool.remove(arg)
                cause = arg
            elif pool:
                cause = pool.pop()
            else:
                cause = max((last[i] for i in inputs[name] if i in last), key=order.index, default="kickoff")
        else:
            cause = "kickoff"
        visits[name] = visits.get(name, 0) + 1
        occ = f"{{name}}#{{visits[name]}}"
        current.set(occ)
        trace.append((cause, name))
        return visits[name]

    class F(Flow):
        async def _execute_method(self, method_name, method, *args, **kwargs):
            result, fid = await Flow._execute_method(self, method_name, method, *args, **kwargs)
            occ = current.get()
            order.append(occ)
            emitted = [str(method_name)] + ([str(result)] if str(method_name) in routers else [])
            for x in emitted:
                last[x] = occ
                for t, ins in inputs.items():
                    if x in ins:
                        unmatched[t].append(occ)
                for t, ins in and_inputs.items():
                    if x in ins:
                        and_pending[t].append((x, occ))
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


AGENT_FRAMEWORK = '''import asyncio
from collections import Counter

import pytest
from agent_framework import FunctionExecutor, WorkflowBuilder, WorkflowContext

ANSWERS = {answers}  # (executor, visit) -> label of a router; plain executors send None
ORDER = {order}  # the completion order the test forces
EXPECTED = {expected}  # per superstep: (executor, sorted senders of what it received) -> runs
STRANDED = {stranded}  # (target, sorted senders) of the messages left in fan-in buffers at the end
END = {end!r}


async def _settle() -> None:
    """Lets every runnable task run until it waits (the executors only wait at their gates)."""
    for _ in range(200):
        await asyncio.sleep(0)


@pytest.mark.asyncio
async def test_agent_framework_{id}() -> None:
    """{doc}"""
    visits, pending, gates, trace = {{}}, [], {{}}, []

    def make(name):
        async def body(msg: object, ctx: WorkflowContext) -> None:
            toks = msg if isinstance(msg, list) else [msg]
            if not all(isinstance(t, tuple) for t in toks):
                toks = [("<input>", 0, None, -1)]
            step = max(t[3] for t in toks) + 1
            v = visits[name] = visits.get(name, 0) + 1
            trace.append((step, name, tuple(sorted(t[0] for t in toks))))
            gates[(name, v)] = asyncio.Event()
            pending.append((name, v))
            await gates[(name, v)].wait()
            await ctx.send_message((name, v, ANSWERS.get((name, v)), step))
        return FunctionExecutor(body, id=name, input=object, output=object)

    ex = {{n: make(n) for n in {nodes!r}}}
    builder = WorkflowBuilder(start_executor=ex[{entry!r}])
{edges}
    workflow = builder.build()
    task = asyncio.ensure_future(workflow.run(("<input>", 0, None, -1)))
    for key in ORDER:
        await _settle()
        assert key in pending, f"{{key}} is not waiting; waiting: {{pending}}"
        pending.remove(key)
        gates[key].set()
    await _settle()
    if END == "complete":
        await asyncio.wait_for(task, 10)
    else:
        assert not task.done(), "the run ended where the expected word is cut by the bound"
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    got = [Counter((n, s) for k, n, s in trace if k == step) for step in range(len(EXPECTED))]
    assert got == [Counter(r) for r in EXPECTED]
    if END == "complete":
        assert not any(k >= len(EXPECTED) for k, _, _ in trace)
        # the fan-in buffers are not public; the engine keeps them in its runner's edge runners
        left = sorted((r._edges[0].target_id, tuple(sorted(m.data[0] for ms in r._buffer.values() for m in ms)))
                      for r in workflow._runner._edge_runners if getattr(r, "_buffer", None))
        assert left == STRANDED
'''


def _text(answer) -> str:
    """The representative message of an answer (as the GraphFlow adapter sends it)."""
    if isinstance(answer, frozenset):
        return " ".join(sorted(answer)) or "."
    return str(answer)


def emit(template: str, test_id: str, doc: str, instance, word: Word, bound: int,
         order_insensitive: bool, counts_insensitive: bool = False) -> tuple[str | None, str]:
    """The regression test of one minimal instance as source text, with its disposition: (source, "emitted"),
    or (None, reason) when the expected word depends on the order choice. `template` is "graphflow", "crewai" or
    "agent_framework"; `word` is the expected word and `bound` the round bound of the test. A CrewAI instance whose
    expected word depends on the order choice but whose expected number of runs per method does not
    (`counts_insensitive`) gets a test on those counts only."""
    if template == "agent_framework":
        # the test forces the instance's completion order, so it does not depend on the order being irrelevant
        return _agent_framework(test_id, doc, instance, word), "emitted (completion order forced)"
    if not order_insensitive:
        if template == "crewai" and counts_insensitive:
            return _crewai(test_id, doc, instance, word, counts_only=True), "emitted (runs per method only)"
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


def _crewai(tid, doc, inst, word, counts_only: bool = False) -> str:
    """Triggers are strings (method names or labels), so the order of the methods in the class does not matter and
    cycles work. The test attributes each occurrence to its cause as the adapter does (matching starts to unmatched
    emissions of their inputs; an and_ listener to the first point where every input has emitted) and compares one
    multiset per round, keyed by the cause: repeated router labels from
    different router occurrences stay apart. A start node with labels is a start router (@start() and @router)."""
    w, ans = inst.workflow, inst.answer_map()
    methods, and_inputs, inputs = [], {}, {}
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
            else:
                inputs[n] = sorted(ins)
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

    owner = {l: r for r, ls in w.labels for l in ls}  # a label's emitting router

    def ekey(cause, node):
        """The key the test computes for an occurrence: for an and_ listener, the latest emission of each of its
        inputs, taken from the event's cause (one event groups the and_ listeners made ready by one completion and
        carries the union of their causes); a label input is emitted by its router."""
        if isinstance(cause, frozenset) and node in and_inputs:
            ks = []
            for i in and_inputs[node]:
                ks += [f"{n}#{v}" for n, v in sorted(cause) if n == owner.get(i, i)]
            return tuple(sorted(ks))
        return key(cause)

    expected = {}
    for e in word.events:
        for o in e.round:
            k = (ekey(e.cause, o.node), o.node)
            expected[k] = expected.get(k, 0) + 1
    if counts_only:
        runs = Counter(node for (_, node), n in expected.items() for _ in range(n))
        check = (f"    assert Counter(name for _, name in trace) == Counter({dict(sorted(runs.items()))!r})"
                 f"  # runs per method; the rounds depend on the completion order")
        word = Word(word.events, type(word.end)(word.end.kind, None), word.cancelled)
    else:
        check = f"    assert Counter(trace) == Counter({expected!r})  # one multiset per round, keyed by its cause"
    if word.end.value is not None:
        check += f"\n    assert result == {word.end.value!r}"
    routers = sorted(n for n, _ in w.labels)
    return CREWAI.format(id=tid, doc=doc, methods="\n".join(methods), check=check, and_inputs=repr(and_inputs),
                         inputs=repr(inputs),
                         routers=repr(set(routers)) if routers else "set()")


def _agent_framework(tid, doc, inst, word) -> str:
    """A test that builds the workflow with WorkflowBuilder and gated FunctionExecutors, as the adapter does, forces
    the instance's completion order, and checks per superstep the multiset of (executor, senders), the end (complete
    or cut) and the messages left in fan-in buffers."""
    w = inst.workflow
    answers = {k: v for k, v in inst.answers if v is not None}
    edges = []
    for e in w.edges:
        if e.group is None:
            cond = "" if e.cond is None else f", condition=lambda m: m[2] == {e.cond[1]!r}"
            edges.append(f'    builder.add_edge(ex["{e.src}"], ex["{e.dst}"]{cond})')
    for n in w.nodes:
        groups: dict = {}
        for e in w.incoming(n):
            if e.group is not None:
                groups.setdefault(e.group, []).append(e.src)
        for g, srcs in sorted(groups.items()):
            edges.append(f'    builder.add_fan_in_edges([{", ".join(f"ex[{s!r}]" for s in srcs)}], ex["{n}"])')
    expected = []
    for i, e in enumerate(word.events):
        if i == 0:
            expected.append(dict(Counter((o.node, ("<input>",)) for o in e.round)))
        else:
            expected.append(dict(Counter(e.cause[2])))
    stranded = list(word.end.value) if word.end.value else []
    return AGENT_FRAMEWORK.format(id=tid, doc=doc, answers=repr(answers), order=repr([tuple(k) for k in inst.order]),
                                  expected=repr(expected), stranded=repr(stranded), end=word.end.kind,
                                  nodes=list(w.nodes), entry=w.starts()[0], edges="\n".join(edges))
