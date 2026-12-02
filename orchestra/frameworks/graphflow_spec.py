"""S_GraphFlow: the family R of docs/contracts/graphflow.md Section 4, as interpreters.

Written from the contract's rules (which cite the AutoGen 0.7.5 user guide 'GraphFlow (Workflows)' and the API
reference of autogen_agentchat.teams, read 2026-12-01); the engine source is not used here.

R = {C-node, C-group, C-sticky} x {M-once, M-per-group} x {E-entry, E-all} x {G-own, G-step-end}: 24 readings.
Fixed resolutions: GF-5a (a default self edge is a member of the target's default group: literal), GF-7 (groups
combine by OR), GF-8 (node activation is the condition of a group of unset edges; a group with an explicitly set
edge keeps its own condition). Declared restriction GF-11: synchronous steps ("W: synchronous steps").
"""
from __future__ import annotations

from orchestra.model import ALL, ANY, DEFAULT, End, Occ, Word, holds
from orchestra.spec import DOCUMENTED, RESOLUTION, SILENT, Answers, Decision, Rule, SpecFamily, SpecRun

UG = "AutoGen user guide 'GraphFlow (Workflows)' (graph-flow.ipynb, python-v0.7.5), read 2026-12-01"
API = "AutoGen API reference autogen_agentchat.teams (stable = 0.7.5), read 2026-12-01"

RULES = [
    Rule("GF-1", DOCUMENTED, f"{API}, DiGraphBuilder ('Each node in the graph represents an agent'); {UG} cell 1"),
    Rule("GF-2", DOCUMENTED, f"{UG} cell 2 ('the execution starts at all the source nodes'); {API}, "
                             f"DiGraph.get_start_nodes; DiGraphBuilder.set_entry_point; {UG} cell 10 comment"),
    Rule("GF-2s", SILENT, f"{API}, DiGraphBuilder.set_entry_point ('the default start node'): whether other sources "
                          f"also start", "entry"),
    Rule("GF-3", DOCUMENTED, f"{API}, DiGraphEdge.condition; add_edge; DiGraphEdge.check_condition; {UG} cells 9, 13"),
    Rule("GF-3s", SILENT, f"{API}, DiGraphEdge.condition ('the last agent chat message') in a step with several "
                          f"speakers", "msg"),
    Rule("GF-4", DOCUMENTED, f"{API}, GraphFlow ('Conditional branching is supported using edge conditions'); {UG} cell 1"),
    Rule("GF-5", DOCUMENTED, f"{API}, DiGraphEdge.activation_group ('Defaults to the target node name'); {UG} cell 18"),
    Rule("GF-5a", RESOLUTION, f"{API}, DiGraphEdge.activation_group vs GraphFlow ('Loops are permitted'): literal"),
    Rule("GF-6", DOCUMENTED, f"{API}, DiGraphEdge.activation_condition ('all' / 'any'); {UG} cell 18"),
    Rule("GF-7", RESOLUTION, f"{UG} cells 13, 17, 18 (OR) vs cell 12 (AND): OR"),
    Rule("GF-8", RESOLUTION, f"{API}, GraphFlow (activation='all'/'any'), DiGraphNode.activation, add_node vs "
                             f"DiGraphEdge.activation_condition: node activation for groups of unset edges"),
    Rule("GF-9", SILENT, "credit across runs: not stated (readings C-node, C-group, C-sticky)", "credit"),
    Rule("GF-10", SILENT, "multiplicity when several groups hold in one step: not stated (M-once, M-per-group)",
         "mult"),
    Rule("GF-12", DOCUMENTED, f"{UG} cell 2 ('completes execution when no nodes are left to execute')"),
    Rule("GF-15", DOCUMENTED, "tool bound: B steps, V occurrences per node (mirrors the adapter's max_turns)"),
]


class GraphFlowSpec(SpecFamily):
    """The family R of the GraphFlow contract (module docstring): 24 readings over four silent dimensions, with
    the cited rules GF-1 to GF-15 and the candidate readings excluded because they contradict the documentation."""
    framework = "AutoGen GraphFlow"
    rules = {r.id: r for r in RULES}
    dimensions = {"credit": ("C-node", "C-group", "C-sticky"), "mult": ("M-once", "M-per-group"),
                  "entry": ("E-entry", "E-all"), "msg": ("G-own", "G-step-end")}
    excluded = {
        "C-firings": "an 'all' group satisfied by repeated takings of one edge (contradicts GF-6, GF-8)",
        "C-never": "credit never cleared and the node reconsidered every step (contradicts GF-12 on UG cell 2)",
        "AND of groups": "contradicts the resolution of GF-7",
        "node activation ignored / overriding explicit groups": "contradicts GF-8 as resolved",
        "self-own (a default self edge as its own group)": "contradicts GF-5a as resolved (literal reading of "
                                                           "DiGraphEdge.activation_group)",
        "asynchronous activation": "outside W (GF-11, restriction 'W: synchronous steps')",
    }
    restrictions = ("W: synchronous steps",)

    def interpret(self, reading, instance, bounds):
        """Runs one reading step by step: the speakers of a step are the nodes whose groups are satisfied by the
        credit of taken edges, under the reading's choices for credit reset, multiplicity, entry and the message a
        condition reads. Records per step and node the count and the rules that fixed it, and at the end the rules of
        the end state together with the readiness rules behind it."""
        w = instance.workflow
        ans = Answers(instance.answer_map())
        rank = {k: i for i, k in enumerate(instance.order)}
        credit_mode, mult, entry, msgr = (reading.get(d) for d in ("credit", "mult", "entry", "msg"))
        has_other_source = bool(w.entry) and any(n not in w.entry for n in w.sources())
        if w.entry:
            starts = list(w.entry) + ([n for n in w.sources() if n not in w.entry] if entry == "E-all" else [])
        else:
            starts = list(w.sources())
        r0 = ("GF-1", "GF-2") + (("GF-2s",) if has_other_source else ())
        trace = [{n: Decision(1 if n in starts else 0, r0) for n in w.nodes}]
        groups = {n: w.groups(n) for n in w.nodes}
        credit = {n: {g: set() for g in groups[n]} for n in w.nodes}
        sel = {n: 1 for n in starts}
        visits, ran, rounds, states = {}, set(), [], []
        while True:
            if bounds.visits is not None and any(visits.get(n, 0) + m > bounds.visits for n, m in sel.items()):
                basis = tuple(dict.fromkeys(r for n in sel for r in trace[-1][n].rules)) if len(trace) > 1 else r0
                trace[-1]["END"] = Decision(1, ("GF-15",), basis)
                return SpecRun(Word.of_rounds(rounds, End("bound")), trace, states=states)
            occs = []
            for n in sorted(sel):
                for _ in range(sel[n]):
                    visits[n] = visits.get(n, 0) + 1
                    occs.append(Occ(n, visits[n], ans.get(n, visits[n])))
            # the order inside a round is the instance's order choice (occurrences it does not list go last)
            occs.sort(key=lambda o: (rank.get(o.key, 10 ** 9), o.node, o.visit))
            rounds.append(tuple(occs))
            multi = len(occs) >= 2
            last = occs[-1].answer if occs else None
            arrived, conditional_into = set(), set()
            for o in occs:
                ran.add(o.node)
                # GF-3s: in a step with several speakers, G-step-end evaluates conditions on the step's last message
                msg = last if (multi and msgr == "G-step-end") else o.answer
                for e in w.outgoing(o.node):
                    if multi and e.cond is not None:
                        conditional_into.add(e.dst)
                    if holds(e.cond, msg):
                        credit[e.dst][w.group_of(e)].add(e)
                        arrived.add(e.dst)
            nxt, dec = {}, {}
            for t in w.nodes:
                gs = groups[t]
                if not gs:
                    dec[t] = Decision(0, ("GF-2",))
                    continue
                # GF-9 readings: C-node clears all of t's credit when t runs, C-group only the satisfied groups',
                # C-sticky keeps credit but considers t only in a step where an edge into t was taken
                considered = credit_mode != "C-sticky" or t in arrived
                sat = [g for g, (rule, es) in gs.items()
                       if considered and (all(e in credit[t][g] for e in es) if rule == ALL else bool(credit[t][g]))]
                cnt = 0 if not sat else (1 if mult == "M-once" else len(sat))
                rules = ["GF-3", "GF-4", "GF-5", "GF-6"]
                if t in conditional_into:
                    rules.append("GF-3s")
                if any(e.src == t and e.group is None for e in w.incoming(t)):
                    rules.append("GF-5a")
                if len(gs) >= 2:
                    rules += ["GF-7", "GF-10"]
                if w.rule(t, DEFAULT) == ANY or any(rule == ANY for rule, _ in gs.values()):
                    rules.append("GF-8")
                if t in ran:
                    rules.append("GF-9")
                dec[t] = Decision(cnt, tuple(rules))
                if cnt:
                    nxt[t] = cnt
                    if credit_mode == "C-node":
                        credit[t] = {g: set() for g in gs}
                    elif credit_mode == "C-group":
                        for g in sat:
                            credit[t][g] = set()
            states.append((tuple(sorted((t, g, tuple(sorted((e.src, repr(e.cond)) for e in c)))
                                        for t in credit for g, c in credit[t].items() if c)),
                           tuple(sorted(visits.items())), tuple(sorted(nxt.items()))))
            if ans.undefined:
                trace.append({**dec, "END": Decision(0, ())})
                return SpecRun(Word.of_rounds(rounds, End("undefined")), trace, states=states)
            if not nxt:  # no node ready: every node's activation rules fixed that
                basis = tuple(dict.fromkeys(r for t in w.nodes for r in dec[t].rules))
                trace.append({**dec, "END": Decision(0, ("GF-12",), basis)})
                return SpecRun(Word.of_rounds(rounds, End("complete")), trace, states=states)
            if len(rounds) >= bounds.rounds:  # a node is ready: the ready nodes' activation rules fixed that
                basis = tuple(dict.fromkeys(r for t in nxt for r in dec[t].rules))
                trace.append({**dec, "END": Decision(1, ("GF-15",), basis)})
                return SpecRun(Word.of_rounds(rounds, End("bound")), trace, states=states)
            trace.append(dec)
            sel = nxt
