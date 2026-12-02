"""TEST FIXTURE, independent of the GraphFlow specification in orchestra/frameworks/graphflow_spec.py: a reduced
S_GraphFlow with the rules of docs/contracts/graphflow.md Section 4 that the unit tests need. Dimensions:
credit {C-node, C-group} (C-sticky omitted here), mult {M-once, M-per-group}, entry {E-entry, E-all},
msg {G-own, G-step-end}: 16 readings. Resolutions GF-5a, GF-7, GF-8 fixed; restriction: synchronous steps."""
from __future__ import annotations

from orchestra.model import ALL, ANY, DEFAULT, End, Occ, Word, holds
from orchestra.spec import DOCUMENTED, RESOLUTION, SILENT, Answers, Decision, Rule, SpecFamily, SpecRun

UG = "AutoGen 0.7.5 user guide 'GraphFlow (Workflows)', read 2026-12-01"
API = "AutoGen 0.7.5 API reference autogen_agentchat.teams, read 2026-12-01"


class GFFixture(SpecFamily):
    """A reduced GraphFlow specification for the tests, independent of orchestra/frameworks/graphflow_spec.py."""
    framework = "graphflow-fixture"
    rules = {r.id: r for r in [
        Rule("GF-2", DOCUMENTED, f"{UG} cell 2; {API} DiGraphBuilder.set_entry_point"),
        Rule("GF-2s", SILENT, f"{API} set_entry_point ('the default start node')", "entry"),
        Rule("GF-3", DOCUMENTED, f"{API} DiGraphEdge.condition"),
        Rule("GF-3s", SILENT, f"{API} DiGraphEdge.condition ('the last agent chat message'), several speakers", "msg"),
        Rule("GF-5", DOCUMENTED, f"{API} DiGraphEdge.activation_group"),
        Rule("GF-5a", RESOLUTION, f"{API} DiGraphEdge.activation_group vs GraphFlow 'Loops are permitted'"),
        Rule("GF-6", DOCUMENTED, f"{API} DiGraphEdge.activation_condition"),
        Rule("GF-7", RESOLUTION, f"{UG} cells 12, 13, 17, 18"),
        Rule("GF-8", RESOLUTION, f"{API} GraphFlow (activation) vs DiGraphEdge.activation_condition"),
        Rule("GF-9", SILENT, "credit across runs: not stated", "credit"),
        Rule("GF-10", SILENT, "multiplicity in one step: not stated", "mult"),
        Rule("GF-12", DOCUMENTED, f"{UG} cell 2 ('no nodes are left to execute')"),
        Rule("GF-15", DOCUMENTED, "tool bound B (mirrors the adapter's max_turns)"),
    ]}
    dimensions = {"credit": ("C-node", "C-group"), "mult": ("M-once", "M-per-group"),
                  "entry": ("E-entry", "E-all"), "msg": ("G-own", "G-step-end")}

    def interpret(self, reading, instance, bounds):
        """Runs the fixture reading on a step-structured instance."""
        w = instance.workflow
        ans = Answers(instance.answer_map())
        rank = {k: i for i, k in enumerate(instance.order)}
        has_other_source = bool(w.entry) and any(n not in w.entry for n in w.sources())
        if w.entry:
            starts = list(w.entry) + ([n for n in w.sources() if n not in w.entry]
                                      if reading.get("entry") == "E-all" else [])
        else:
            starts = list(w.sources())
        r0 = ("GF-2",) + (("GF-2s",) if has_other_source else ())
        trace = [{n: Decision(1 if n in starts else 0, r0) for n in w.nodes}]
        sel = {n: 1 for n in starts}
        credit = {n: {g: set() for g in w.groups(n)} for n in w.nodes}
        visits, ran = {}, set()
        rounds = []
        k = 0
        while True:
            if bounds.visits is not None and any(visits.get(n, 0) + m > bounds.visits for n, m in sel.items()):
                # GF-15: cut before an occurrence that would be visit V+1 (as the adapter does)
                trace[-1]["END"] = Decision(1, ("GF-15",))  # trace[-1] holds the decisions of the cut round
                return SpecRun(Word.of_rounds(rounds, End("bound")), trace)
            occs = []
            for n in sorted(sel):
                for _ in range(sel[n]):
                    visits[n] = visits.get(n, 0) + 1
                    v = visits[n]
                    occs.append(Occ(n, v, ans.get(n, v)))
            occs.sort(key=lambda o: (rank.get(o.key, 10 ** 9), o.node, o.visit))
            rounds.append(tuple(occs))
            multi = len(occs) >= 2
            last = occs[-1].answer
            evaluated = set()
            for o in occs:
                ran.add(o.node)
                msg = last if (multi and reading.get("msg") == "G-step-end") else o.answer
                for e in w.outgoing(o.node):
                    evaluated.add(e.dst)
                    if holds(e.cond, msg):
                        credit[e.dst][w.group_of(e)].add(e)
            # selection of the next step
            nxt, dec = {}, {}
            for t in w.nodes:
                groups = w.groups(t)
                sat = [g for g, (rule, es) in groups.items()
                       if (all(e in credit[t][g] for e in es) if rule == ALL else bool(credit[t][g]))]
                cnt = 0 if not sat else (1 if reading.get("mult") == "M-once" else len(sat))
                rules = ["GF-3", "GF-5", "GF-6"]
                if multi and t in evaluated:
                    rules.append("GF-3s")
                if any(e.src == t and e.group is None for e in w.incoming(t)):
                    rules.append("GF-5a")
                if len(groups) >= 2:
                    rules += ["GF-7", "GF-10"]
                if w.rule(t, DEFAULT) == ANY:
                    rules.append("GF-8")
                if t in ran:
                    rules.append("GF-9")
                dec[t] = Decision(cnt, tuple(rules))
                if cnt:
                    nxt[t] = cnt
                    if reading.get("credit") == "C-node":
                        credit[t] = {g: set() for g in groups}
                    else:
                        for g in sat:
                            credit[t][g] = set()
            k += 1
            if ans.undefined:
                trace.append({**dec, "END": Decision(0, ())})
                return SpecRun(Word.of_rounds(rounds, End("undefined")), trace)
            if not nxt:
                trace.append({**dec, "END": Decision(0, ("GF-12",))})
                return SpecRun(Word.of_rounds(rounds, End("complete")), trace)
            if k >= bounds.rounds:
                trace.append({**dec, "END": Decision(1, ("GF-15",))})
                return SpecRun(Word.of_rounds(rounds, End("bound")), trace)
            trace.append(dec)
            sel = nxt
