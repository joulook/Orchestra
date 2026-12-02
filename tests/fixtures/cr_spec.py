"""TEST FIXTURE, not the CrewAI specification of the tool: a reduced S_CrewAIFlow (docs/contracts/crewai-flow.md
Section 4) for the unit tests. Dimension and_ memory {A-consume, A-sticky, A-once}; CF-7's resolution fixed (only
the returned label's listeners run). Events: the kickoff and every completion, in the instance's linearisation;
each event's round = the occurrences it triggers; an and_ listener is caused by the set of the latest emission of
each input (a label's emission is the router occurrence that returned it)."""
from __future__ import annotations

from orchestra.model import ALL, KICKOFF, End, Event, Occ, Word
from orchestra.spec import DOCUMENTED, RESOLUTION, SILENT, Answers, Decision, Rule, SpecFamily, SpecRun

FL = "CrewAI 1.15.47 docs 'Flows', read 2026-12-01"


class BoundHit(Exception):
    """Raised by the fixture interpreter when the event bound is reached."""
    pass


class CRFixture(SpecFamily):
    """A reduced CrewAI Flow specification for the tests: the rules of the CrewAI contract needed by the
    documentation examples and check flows."""
    framework = "crewai-fixture"
    rules = {r.id: r for r in [
        Rule("CF-2", DOCUMENTED, f"{FL} '@start()'"),
        Rule("CF-3", DOCUMENTED, f"{FL} '@listen()'"),
        Rule("CF-4", DOCUMENTED, f"{FL} 'Conditional Logic: or'"),
        Rule("CF-5", DOCUMENTED, f"{FL} 'Conditional Logic: and'"),
        Rule("CF-5s", SILENT, "and_ after it fired: not stated", "and_mem"),
        Rule("CF-7", RESOLUTION, f"{FL} 'Router' prose vs printed output"),
        Rule("CF-9", DOCUMENTED, f"{FL} 'Retrieving the Final Output'"),
        Rule("CF-10", SILENT, "termination: not stated", "term"),
    ]}
    dimensions = {"and_mem": ("A-consume", "A-sticky", "A-once"), "term": ("T-quiescent",)}

    def interpret(self, reading, instance, bounds):
        """Runs the fixture reading on an event-structured instance."""
        w = instance.workflow
        ans = Answers(instance.answer_map())
        visits = {}
        events = []
        pending = []
        seen = {n: {} for n in w.nodes}    # and_ listener -> {input: emitting occurrence key}
        ever = {n: set() for n in w.nodes}
        fired = {n: 0 for n in w.nodes}
        latest = {}                        # input name (method or label) -> emitting occurrence key
        trace = []

        class Cut(Exception):
            pass

        def new_occ(n):
            if bounds.visits is not None and visits.get(n, 0) + 1 > bounds.visits:
                raise Cut()
            visits[n] = visits.get(n, 0) + 1
            o = Occ(n, visits[n], ans.get(n, visits[n]) if w.labels_of(n) else f"{n}#{visits[n]}")
            pending.append(o)
            return o

        try:
            return self._body(w, ans, visits, events, pending, seen, ever, fired, latest, trace, new_occ, bounds,
                              reading, instance)
        except Cut:
            trace.append({"END": Decision(1, ("CF-10",))})
            return SpecRun(Word(tuple(events), End("bound")), trace)

    def _body(self, w, ans, visits, events, pending, seen, ever, fired, latest, trace, new_occ, bounds, reading,
              instance):
        def add_event(ev):
            if len(events) >= bounds.rounds:  # B events: checked before the event would exceed it
                raise BoundHit()
            events.append(ev)

        starts = list(w.starts())
        add_event(Event(KICKOFF, tuple(new_occ(n) for n in sorted(starts))))
        trace.append({n: Decision(1 if n in starts else 0, ("CF-2",)) for n in w.nodes})
        last = None
        for key in instance.order:
            o = next((p for p in pending if p.key == key), None)
            if o is None:
                break
            pending.remove(o)
            last = o
            emitted = [o.node] + ([str(o.answer)] if w.labels_of(o.node) else [])
            for x in emitted:
                latest[x] = o.key
            plain, joined, dec = [], [], {}
            for t in w.nodes:
                es = w.incoming(t)
                if not es:
                    continue
                (rule, ges), = w.groups(t).values()
                inputs = [(e.cond[1] if e.cond and e.cond[0] == "label" else e.src) for e in ges]
                hit = [x for x in inputs if x in emitted]
                if not hit:
                    continue
                if rule == ALL and len(inputs) > 1:
                    mem = reading.get("and_mem")
                    for x in hit:
                        seen[t][x] = latest[x]
                        ever[t].add(x)
                    ready = all(x in seen[t] for x in inputs)
                    if mem == "A-sticky":
                        ready = all(x in ever[t] for x in inputs)
                    if mem == "A-once" and fired[t]:
                        ready = False
                    dec[t] = Decision(1 if ready else 0, ("CF-5", "CF-5s") if fired[t] else ("CF-5",))
                    if ready:
                        cause = frozenset(latest[x] for x in inputs)
                        joined.append((cause, t))
                        fired[t] += 1
                        if mem == "A-consume":
                            seen[t] = {}
                else:
                    rules = ("CF-4",) if len(inputs) > 1 else ("CF-3",)
                    if any(x != o.node for x in hit):
                        rules += ("CF-7",)
                    dec[t] = Decision(len(hit), rules)
                    plain += [t] * len(hit)
            try:
                add_event(Event(o.key, tuple(new_occ(t) for t in sorted(plain))))
                trace.append(dec)
                for cause, t in joined:
                    add_event(Event(cause, (new_occ(t),)))
                    trace.append({t: Decision(1, ("CF-5",))})
            except BoundHit:
                trace.append({"END": Decision(1, ("CF-10",))})
                return SpecRun(Word(tuple(events), End("bound")), trace)
        value = None if last is None else last.answer
        trace.append({"END": Decision(0, ("CF-9", "CF-10"))})
        kind = "undefined" if ans.undefined else ("complete" if not pending else "stopped")
        return SpecRun(Word(tuple(events), End(kind, value)), trace)
