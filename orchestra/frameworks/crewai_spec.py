"""S_CrewAIFlow: the family R of docs/contracts/crewai-flow.md Section 4, as interpreters.

Written from the contract's rules (which cite the CrewAI 1.15.47 documentation 'Flows' and 'Mastering Flow State
Management', read 2026-12-01); the engine source is not used here.

R = {A-consume, A-sticky, A-once} (CF-5's silence on repeated emissions into an and_), with CF-10's single reading
T-quiescent and CF-7r's resolution (only the returned label's listeners run; CF-7, that they do run, is
documented). Events: the kickoff and every
completion, in the instance's linearisation; an event's round is the occurrences the completion triggers; an and_
listener that becomes ready is caused by the set of the latest emission of each input (a label's emission is the
router occurrence that returned it); the and_ listeners made ready by one completion form one event after that
completion's own, whose cause is the union of their cause sets. Bounds (CF-13): B events, V occurrences per method. End states: complete
(with CF-9's value), bound, unfinished (the instance completes nothing more while the reading has started
occurrences), undefined (a router occurrence the instance gives no label).
"""
from __future__ import annotations

from orchestra.model import ALL, KICKOFF, End, Event, Occ, Word
from orchestra.spec import DOCUMENTED, RESOLUTION, SILENT, Answers, Decision, Rule, SpecFamily, SpecRun

FL = "CrewAI docs 'Flows' (concepts/flows.md, v1.15.47), read 2026-12-01"
ST = "CrewAI docs 'Mastering Flow State Management' (guides/flows/mastering-flow-state.md, v1.15.47), read 2026-12-01"

RULES = [
    Rule("CF-1", DOCUMENTED, f"{FL} 'Getting Started', 'Running Flows'"),
    Rule("CF-2", DOCUMENTED, f"{FL} '@start()' ('All satisfied @start() methods will execute (often in parallel) when "
                             f"the Flow begins')"),
    Rule("CF-3", DOCUMENTED, f"{FL} '@listen()' ('When that method completes, the listener method will be "
                             f"triggered'; 'can access the output of the task it is listening to as an argument')"),
    Rule("CF-4", DOCUMENTED, f"{FL} 'Conditional Logic: or' (prose; printed output with two 'Logger:' lines)"),
    Rule("CF-5", DOCUMENTED, f"{FL} 'Conditional Logic: and' (prose; printed output, one run)"),
    Rule("CF-5s", SILENT, f"{FL} 'Conditional Logic: and': repeated emissions and what an and_ keeps after it fired "
                          f"are not stated (A-consume, A-sticky, A-once)", "and_mem"),
    Rule("CF-7", DOCUMENTED, f"{FL} 'Router' ('You can specify different routes based on the output of the method'; "
                             f"'execute based on the returned value'); {ST} 'State-Based Conditional Logic': the "
                             f"listeners of the returned label run (prose and printed output agree on this part)"),
    Rule("CF-7r", RESOLUTION, f"{FL} 'Router' prose against its printed output (both branches print): the listeners "
                              f"of a label the router did not return do not run (resolution: the prose)"),
    Rule("CF-9", DOCUMENTED, f"{FL} 'Retrieving the Final Output' ('the final output is determined by the last method "
                             f"that completes')"),
    Rule("CF-10", SILENT, "termination: not stated (T-quiescent: no method running and none triggered)", "term"),
    Rule("CF-11", DOCUMENTED, f"{FL} 'Overview' item 4 (loops); {ST} 'Conditional starts and resumable execution'"),
    Rule("CF-12", DOCUMENTED, f"{FL} '@listen()' and 'Conditional Logic: or': one run per completion or emission"),
    Rule("CF-13", DOCUMENTED, "tool bound: B events, V occurrences per method (mirrors the adapter)"),
]


class _Bound(Exception):
    pass


class CrewAIFlowSpec(SpecFamily):
    """The family R of the CrewAI Flow contract (module docstring)."""
    framework = "CrewAI Flow"
    rules = {r.id: r for r in RULES}
    dimensions = {"and_mem": ("A-consume", "A-sticky", "A-once"), "term": ("T-quiescent",)}
    excluded = {
        "every label's listeners run": "contradicts CF-7r as resolved",
        "merged triggers (one run for several pending triggers)": "contradicts CF-3 and CF-4 (CF-12)",
    }
    restrictions = ()

    def interpret(self, reading, instance, bounds):
        """Runs one reading on one instance and returns its word with the rule trace."""
        w = instance.workflow
        ans = Answers(instance.answer_map())
        mem = reading.get("and_mem")
        visits, events, pending, trace, states = {}, [], [], [], []
        seen = {n: {} for n in w.nodes}     # and_ listener -> {input: emitting occurrence key} (since last fire)
        ever = {n: set() for n in w.nodes}  # and_ listener -> inputs that ever emitted
        fired = {n: 0 for n in w.nodes}
        latest = {}                         # input (method or label) -> its latest emitting occurrence key
        emits = {}                          # input -> number of emissions so far
        groups = {}
        for t in w.nodes:
            es = w.incoming(t)
            if es:
                (rule, ges), = w.groups(t).values()
                groups[t] = (rule == ALL and len(ges) > 1,
                             [e.cond[1] if e.cond and e.cond[0] == "label" else e.src for e in ges])

        def new_occ(n):
            v = visits.get(n, 0) + 1
            if bounds.visits is not None and v > bounds.visits:
                raise _Bound()
            visits[n] = v
            o = Occ(n, v, ans.get(n, v) if w.labels_of(n) else f"{n}#{v}")
            pending.append(o)
            return o

        def add_event(cause, occs, dec):
            if len(events) >= bounds.rounds:
                raise _Bound()
            events.append(Event(cause, tuple(occs)))
            trace.append(dec)

        def all_rules():
            return tuple(dict.fromkeys(r for d in trace for k, x in d.items() if k != "END" for r in x.rules))

        succ = {n: {e.dst for e in w.outgoing(n)} for n in w.nodes}
        cyclic = set()
        for n in w.nodes:  # nodes on a cycle (CF-11)
            seen_n, todo = set(), list(succ[n])
            while todo:
                m = todo.pop()
                if m not in seen_n:
                    seen_n.add(m)
                    todo += list(succ[m])
            if n in seen_n:
                cyclic.add(n)
        starts = list(w.starts())
        try:
            dec0 = {n: Decision(1 if n in starts else 0, ("CF-1", "CF-2")) for n in w.nodes}
            add_event(KICKOFF, [new_occ(n) for n in sorted(starts)], dec0)
            last = None
            for key in instance.order:
                o = next((p for p in pending if p.key == key), None)
                if o is None:
                    break  # the engine completed an occurrence this reading never started: the words differ earlier
                pending.remove(o)
                last = o
                emitted = [o.node] + ([str(o.answer)] if w.labels_of(o.node) else [])
                for x in emitted:
                    latest[x] = o.key
                    emits[x] = emits.get(x, 0) + 1
                plain, joined, dec = [], [], {}
                other = set(w.labels_of(o.node)) - set(emitted)  # labels this router occurrence did not return
                for t, (is_and, inputs) in groups.items():
                    hit = [x for x in inputs if x in emitted]
                    if not hit:
                        if any(x in other for x in inputs):  # a listener of a label not returned: does not run
                            dec[t] = Decision(0, ("CF-7r",))
                        continue
                    label_in = any(x not in w.nodes for x in hit)
                    if is_and:
                        for x in hit:
                            seen[t][x] = latest[x]
                            ever[t].add(x)
                        repeat = fired[t] > 0 or any(emits.get(x, 0) > 1 for x in inputs)
                        loop = t in cyclic
                        if mem == "A-sticky":
                            ready = all(x in ever[t] for x in inputs)
                        else:
                            ready = all(x in seen[t] for x in inputs)
                        if mem == "A-once" and fired[t]:
                            ready = False
                        rules = ("CF-5",) + (("CF-5s",) if repeat else ()) + (("CF-11",) if loop and repeat else ()) \
                            + (("CF-7",) if label_in else ())
                        dec[t] = Decision(1 if ready else 0, rules)
                        if ready:
                            joined.append((frozenset(latest[x] for x in inputs), t, rules))
                            fired[t] += 1
                            if mem == "A-consume":
                                seen[t] = {}
                    else:
                        rules = ("CF-4",) if len(inputs) > 1 else ("CF-3",)
                        if label_in:
                            rules += ("CF-7",)
                        if visits.get(t, 0) >= 1:
                            rules += ("CF-12",) + (("CF-11",) if t in cyclic else ())
                        dec[t] = Decision(len(hit), rules)
                        plain += [t] * len(hit)
                add_event(o.key, [new_occ(t) for t in sorted(plain)], dec)
                if joined:
                    add_event(frozenset().union(*(c for c, _, _ in joined)), [new_occ(t) for _, t, _ in joined],
                              {t: Decision(1, rules) for _, t, rules in joined})
                states.append((tuple(sorted((t, tuple(sorted(s.items()))) for t, s in seen.items() if s)),
                               tuple(sorted(visits.items())), tuple(sorted(p.key for p in pending))))
        except _Bound:
            basis = tuple(dict.fromkeys(r for o in pending for r in self._rules_of(trace, o.node))) or all_rules()
            trace.append({"END": Decision(1, ("CF-13",), basis)})
            return SpecRun(Word(tuple(events), End("bound")), trace, states=states)
        if ans.undefined:
            trace.append({"END": Decision(0, ())})
            return SpecRun(Word(tuple(events), End("undefined")), trace, states=states)
        if pending:
            if len(events) >= bounds.rounds:  # the next completion would be event B+1
                basis = tuple(dict.fromkeys(r for o in pending for r in self._rules_of(trace, o.node)))
                trace.append({"END": Decision(1, ("CF-13",), basis)})
                return SpecRun(Word(tuple(events), End("bound")), trace, states=states)
            # the instance completes nothing more, yet the reading has started occurrences: the engine ended without
            # completing them (it cancelled them, or the words differ earlier). The rules that started them say they
            # run (CF-3, CF-4, CF-5, CF-7): they decide this end state, not termination (CF-10).
            basis = tuple(dict.fromkeys(r for o in pending for r in self._rules_of(trace, o.node)))
            trace.append({"END": Decision(1, basis or ("CF-3",))})
            return SpecRun(Word(tuple(events), End("unfinished")), trace, states=states)
        value = None if last is None else last.answer
        trace.append({"END": Decision(0, ("CF-9", "CF-10"), all_rules())})
        return SpecRun(Word(tuple(events), End("complete", value)), trace, states=states)

    @staticmethod
    def _rules_of(trace, node):
        for d in reversed(trace):
            if node in d and d[node].count:
                return d[node].rules
        return ()
