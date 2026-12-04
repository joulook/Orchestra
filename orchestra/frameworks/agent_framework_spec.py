"""S_AgentFramework: the family R of docs/contracts/agent-framework.md Section 4, as interpreters.

Written from the contract's rules, which cite the docstrings of agent-framework-core 1.26.0 (the package has no other
documentation of the workflow engine); the engine's code is not used here.

R = {F-eager, F-batch} (AF-4s: how a fan-in batches the messages of one superstep). Events: the kickoff (the start
executor, AF-1), then one event per superstep (AF-2) whose round is one occurrence per delivered message of the
previous superstep (AF-3, AF-5) and per fan-in batch that becomes complete (AF-4); its cause lists, per occurrence,
the source nodes of the messages it received. Sources deliver in the order of their first completion in the previous
superstep (the instance's order; AF-5: "in any order"), each source's messages in the order sent. End states:
complete when a superstep sends no deliverable message (AF-6), with the messages left in fan-in buffers as the value;
bound (AF-7); undefined.
"""
from __future__ import annotations

from orchestra.model import ALL, KICKOFF, End, Event, Occ, Word, holds
from orchestra.spec import DOCUMENTED, SILENT, Answers, Decision, Rule, SpecFamily, SpecRun

PKG = "agent-framework-core 1.26.0, agent_framework/_workflows/"

RULES = [
    Rule("AF-1", DOCUMENTED, f"{PKG}_workflow_builder.py:101-103 (max_iterations: 'The first iteration is the initial "
                             f"run of the start executor'); _workflow.py:253-258"),
    Rule("AF-2", DOCUMENTED, f"{PKG}_workflow.py:253 ('a Pregel-like model, running in supersteps until the graph "
                             f"becomes idle'), :256-263 ('Is invoked when it receives messages'; 'Messages between "
                             f"executors are delivered at the end of each superstep')"),
    Rule("AF-3", DOCUMENTED, f"{PKG}_workflow_builder.py:235-242 (add_edge: 'Messages sent by the source executor "
                             f"will be routed to the target executor'; condition 'determines whether the edge should "
                             f"be traversed'); _edge.py:121 ('When omitted, the edge is unconditionally active')"),
    Rule("AF-4", DOCUMENTED, f"{PKG}_workflow_builder.py:515-518 (add_fan_in_edges: 'the target executor will only be "
                             f"executed once all source executors have completed'; 'will receive a list of messages "
                             f"aggregated from all source executors'); _edge.py:630 ('receives every message emitted "
                             f"by the sources')"),
    Rule("AF-4s", SILENT, f"{PKG}_workflow_builder.py:515-518, _edge.py:630: whether a fan-in fires at the first "
                          f"delivery that completes it (F-eager) or once per superstep with every message delivered "
                          f"in it (F-batch) is not stated", "fanin"),
    Rule("AF-5", DOCUMENTED, f"internal docstring: {PKG}_runner.py:194-197, private method _run_iteration "
                             f"('Multiple messages from a source to the same target are delivered in the order they "
                             f"were sent'; 'Multiple messages from different sources to the same target can be "
                             f"delivered to the target one at a time in any order'); code comment _executor.py:209 "
                             f"('processes them one at a time'); one invocation per delivered message is inferred "
                             f"with AF-2 ('Is invoked when it receives messages')"),
    Rule("AF-6", DOCUMENTED, f"{PKG}_workflow.py:253 ('until the graph becomes idle')"),
    Rule("AF-7", DOCUMENTED, "tool bound: B supersteps, V occurrences per executor (mirrors the adapter)"),
]


def _groups(w):
    """(target, group) -> sorted source nodes of every explicit 'all' group (the fan-ins)."""
    out: dict = {}
    for e in w.edges:
        if e.group is not None and w.rule(e.dst, e.group) == ALL:
            out.setdefault((e.dst, e.group), []).append(e.src)
    return {k: tuple(sorted(v)) for k, v in out.items()}


class AgentFrameworkSpec(SpecFamily):
    """The family R of the agent-framework contract (module docstring)."""
    framework = "Agent Framework workflows"
    rules = {r.id: r for r in RULES}
    dimensions = {"fanin": ("F-eager", "F-batch")}
    excluded = {
        "a fan-in satisfied by several messages of one source": "contradicts AF-4 ('all source executors')",
        "one invocation for several messages delivered in one superstep": "contradicts AF-5 ('one at a time')",
        "fan-in buffers cleared at the end of a superstep": "contradicts AF-4 (every message of a source is "
                                                            "buffered for the target)",
    }

    def interpret(self, reading, instance, bounds):
        """Runs one reading superstep by superstep (module docstring) and records per superstep and node the count
        and the rules that fixed it."""
        w = instance.workflow
        ans = Answers(instance.answer_map())
        rank = {k: i for i, k in enumerate(instance.order)}
        eager = reading.get("fanin") == "F-eager"
        groups = _groups(w)
        by_src: dict = {}
        for g, srcs in groups.items():
            for s in srcs:
                by_src.setdefault(s, []).append(g)
        buf = {g: [] for g in groups}   # buffered source nodes, one entry per message
        start = w.starts()[0]
        rules_of = {}
        for n in w.nodes:
            r = ["AF-2"]
            if any(e.group is None for e in w.incoming(n)):
                r += ["AF-3", "AF-5"]
            if any(g[0] == n for g in groups):
                r += ["AF-4", "AF-4s"]
            rules_of[n] = tuple(r)
        visits = {}
        deliveries = [(start, ())]      # (target, sources) of the next superstep, in delivery order
        events = []
        trace = [{n: Decision(1 if n == start else 0, ("AF-1",)) for n in w.nodes}]  # trace[k]: round k
        while True:
            counts: dict = {}
            for t, _ in deliveries:
                counts[t] = counts.get(t, 0) + 1
            over = bounds.visits is not None and any(visits.get(n, 0) + c > bounds.visits for n, c in counts.items())
            if over or len(events) >= bounds.rounds:  # the ready nodes' rules fixed that the run goes on
                basis = tuple(dict.fromkeys(r for n in counts for r in trace[-1][n].rules))
                trace[-1]["END"] = Decision(1, ("AF-7",), basis)
                return SpecRun(Word(tuple(events), End("bound")), trace)
            occs, srcs_of = [], []
            for t, s in deliveries:
                visits[t] = visits.get(t, 0) + 1
                occs.append(Occ(t, visits[t], ans.get(t, visits[t])))
                srcs_of.append((t, s))
            k = len(events)
            events.append(Event(KICKOFF if k == 0 else ("step", k - 1, tuple(sorted(srcs_of))), tuple(occs)))
            # deliveries of the next superstep: sources in the order of their first completion, each source's
            # messages in the order sent (AF-5)
            done = sorted(occs, key=lambda o: (rank.get(o.key, 10 ** 9), o.node, o.visit))
            nxt = []
            for s in dict.fromkeys(o.node for o in done):
                for o in (x for x in done if x.node == s):
                    for e in w.outgoing(s):
                        if e.group is None and holds(e.cond, o.answer):
                            nxt.append((e.dst, (s,)))
                    for g in by_src.get(s, []):
                        buf[g].append(s)
                        if eager and set(buf[g]) >= set(groups[g]):
                            nxt.append((g[0], tuple(sorted(buf[g]))))
                            buf[g] = []
            if not eager:
                for g in sorted(groups):
                    if set(buf[g]) >= set(groups[g]):
                        nxt.append((g[0], tuple(sorted(buf[g]))))
                        buf[g] = []
            cnt: dict = {}
            for t, _ in nxt:
                cnt[t] = cnt.get(t, 0) + 1
            trace.append({n: Decision(cnt.get(n, 0), rules_of[n]) for n in w.nodes})
            if ans.undefined:
                trace[-1]["END"] = Decision(0, ())
                return SpecRun(Word(tuple(events), End("undefined")), trace)
            if not nxt:  # no message delivered: every node's rules fixed that
                stranded = tuple(sorted((g[0], tuple(sorted(b))) for g, b in buf.items() if b)) or None
                basis = tuple(dict.fromkeys(r for n in w.nodes for r in trace[-1][n].rules))
                trace[-1]["END"] = Decision(0, ("AF-6",) + (("AF-4", "AF-4s") if stranded else ()), basis)
                return SpecRun(Word(tuple(events), End("complete", stranded)), trace)
            deliveries = nxt
