"""A_CrewAIFlow: the adapter for CrewAI's Flow (docs/contracts/crewai-flow.md Sections 1-3, 5, 7).

Builds W as a Flow subclass whose methods are gated `async def` stubs, runs `kickoff_async()` in the worker's own
event loop, forces the linearisation of completions (one gate released at a time, after loop quiescence), projects
the engine's activity to a word by cause, and reports the end state with its value (CF-9). Imports crewai only inside
the worker (crewai is not a dependency of the package); the telemetry switches are set when this module is imported,
so a worker that preloads it imports crewai with them set.

W in CrewAI's terms: a node without incoming edges is a start (@start(); with labels, a start router); a node with
one incoming edge listens to its source (an unconditional edge from a method) or to a label (an edge with
("label", l) from a router); a node with two or more incoming edges listens to or_(...) (node rule "any") or and_(...)
(node rule "all") over those inputs; a node with labels is a router (@router(trigger, emit=labels)). Answers: a
router's label per visit (the chooser's choice); a plain method returns the token "name#visit".

Instrumentation points (contract Section 3): (1) stub entry: arrival, visit, argument, triggering event id;
(2) stub return / cancellation at the gate; (3) the driver's releases; (4) kickoff_async()'s return value;
(5) exceptions, timeout; (6) class construction: validity; (7) loop quiescence (orchestra.stub.quiescent).
Bounds: B events (the kickoff and every completion, and every and_ event, as in the word) and V visits per method; a
cut ends the run as bound exhausted and keeps the events before the one that would exceed the bound.
Pruning: none.
"""
from __future__ import annotations

import asyncio
import contextlib
import io
import contextvars
import os
import re
import time

from orchestra.adapter import Adapter, Chooser, EngineRun
from orchestra.model import ALL, ANY, DEFAULT, KICKOFF, Bounds, End, Event, Occ, Word, Workflow

for _k, _v in (("CREWAI_DISABLE_TELEMETRY", "true"), ("CREWAI_TRACING_ENABLED", "false"),
               ("OTEL_SDK_DISABLED", "true")):
    os.environ.setdefault(_k, _v)

TOKEN = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)#([0-9]+)$")
IDENT = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
CUR = contextvars.ContextVar("orchestra_crewai_occ", default=None)


def inputs_of(w: Workflow, n: str) -> list:
    """The trigger inputs of a listener: method names for unconditional edges, labels for label edges."""
    return [e.cond[1] if e.cond is not None and e.cond[0] == "label" else e.src for e in w.incoming(n)]


class CrewAIAdapter(Adapter):
    """The CrewAI Flow adapter: builds, runs and projects one flow per run (module docstring)."""
    framework = "CrewAI Flow"
    erase_order = True
    restrictions = ()
    instrumentation = ("stub entry (arrival, argument, triggering event id)", "stub return / cancellation",
                       "driver releases", "kickoff_async() return value", "exceptions / timeout",
                       "class construction: validity", "loop quiescence")
    template = "crewai"
    late_starts = True            # fact (c): label and plain listeners start after the routers' cascades

    def __init__(self, version: str = "1.15.47", timeout: float = 30.0):
        self.version = version
        self.timeout = timeout

    # ---- validity -------------------------------------------------------------------------------------------
    def validity(self, w: Workflow) -> str | None:
        """None if w is in the fragment and the engine builds it; else the rejection rule or engine error."""
        if w.entry:
            return "no entry points in CrewAI (starts are the sources)"
        routers = dict(w.labels)
        names = set(w.nodes)
        for n in w.nodes:
            if not IDENT.match(n) or n in ("state", "kickoff", "name", "method", "flow") or n.startswith("_"):
                return f"method name {n} is not usable"
        declared = [l for _, ls in w.labels for l in ls]
        if len(declared) != len(set(declared)):
            return "C11: two routers declare the same label (a label listener cannot tell them apart)"
        for r, ls in w.labels:
            if not ls:
                return "C6: a router without declared labels"
            for l in ls:
                if l in names:
                    return "C7: a label equal to a method name"
        for e in w.edges:
            if e.group is not None:
                return "C10: explicit groups (nested or_/and_) are out of the fragment"
            if e.cond is None:
                if e.src in routers:
                    return "C8: listening to a router by its method name"
            elif e.cond[0] == "label":
                if e.src not in routers or e.cond[1] not in routers[e.src]:
                    return "C6: a label the source does not declare"
            else:
                return "keyword conditions are not CrewAI triggers"
        for n in w.nodes:
            ins = inputs_of(w, n)
            if len(ins) != len(set(ins)):
                return "the same input twice in one trigger"
            for g in w.groups(n):
                if g != n:
                    return "C10: explicit groups"
        try:
            self._flow_class(w, None)
        except Exception as e:  # noqa: BLE001
            return f"engine: {type(e).__name__}: {e}"[:300]
        return None

    def alphabet(self, w: Workflow, node: str) -> list:
        """A router's declared labels; a plain method has no choice (its token)."""
        return list(w.labels_of(node))

    # ---- build ----------------------------------------------------------------------------------------------
    def _flow_class(self, w: Workflow, ctl):
        import logging
        logging.disable(logging.CRITICAL)
        from crewai.flow.flow import Flow, and_, listen, or_, router, start

        ns = {}
        for n in w.nodes:
            labels = list(w.labels_of(n))
            ins = inputs_of(w, n)
            is_and = len(ins) > 1 and w.rule(n, DEFAULT) == ALL

            def make(n=n, labels=labels, ins=ins, is_and=is_and):
                async def stub(self, x=None):
                    return await ctl.step(n, x, ins if is_and else None, bool(labels))
                stub.__name__ = stub.__qualname__ = n
                return stub
            f = make()
            if not ins:
                f = router(emit=labels)(f) if labels else f
                f = start()(f)
            else:
                trig = ins[0] if len(ins) == 1 else (and_ if is_and else or_)(*ins)
                f = router(trig, emit=labels)(f) if labels else listen(trig)(f)
            ns[n] = f

        async def _execute_method(self, method_name, method, *args, **kwargs):
            r, fid = await Flow._execute_method(self, method_name, method, *args, **kwargs)
            if ctl is not None:
                ctl.finished(r, fid)
            return r, fid
        ns["_execute_method"] = _execute_method
        return type("OrchestraFlow", (Flow,), ns)

    # ---- run ------------------------------------------------------------------------------------------------
    def run(self, w: Workflow, chooser: Chooser, bounds: Bounds) -> EngineRun:
        """Runs the installed engine once, with the chooser's labels and completion order, and projects the run."""
        ctl = _Ctl(w, chooser, bounds)
        try:
            cls = self._flow_class(w, ctl)
            flow = cls()
        except Exception as e:  # noqa: BLE001
            return EngineRun(Word((), End("crash", detail=f"build: {e}")), {}, [], detail="build failed")
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            # no asyncio.wait_for: its timer would keep the loop from ever looking quiescent; the driver checks a
            # deadline between releases, and the worker's own timeout bounds the process
            with contextlib.redirect_stdout(io.StringIO()):  # the engine prints flow panels; output only
                end = loop.run_until_complete(ctl.drive(flow, time.monotonic() + self.timeout))
        except BaseException as e:  # noqa: BLE001
            from orchestra.adapter import MissingChoice
            if isinstance(e, MissingChoice):
                raise
            end = End("crash", detail=f"{type(e).__name__}: {e}"[:300])
        finally:
            try:
                loop.run_until_complete(loop.shutdown_asyncgens())
            except BaseException:  # noqa: BLE001
                pass
            loop.close()
        if ctl.missing is not None:
            raise ctl.missing
        word = ctl.word(end)
        odd = ctl.numbering_differs(word)
        info = (f"xcheck {ctl.xcheck}; arrival-time attribution differs for {ctl.arrival_differs} occurrences")
        return EngineRun(word, dict(ctl.used), list(ctl.order), forcing_ok=ctl.forcing_ok, detail=info,
                         inconclusive=odd)


class _Cut(Exception):
    pass


class _Ctl:
    """Gates, visits, answers, causes and the driver of one run."""

    def __init__(self, w, chooser, bounds):
        self.w, self.chooser, self.bounds = w, chooser, bounds
        self.visits, self.used, self.order = {}, {}, []
        self.gates, self.pending, self.arrivals = {}, [], 0
        self.cause, self.arrived_after = {}, {}
        self.arrival_seq = []            # occurrences in arrival order
        self.cancelled = []              # cancelled at their gate by the engine
        self.fid2occ, self.last_emit = {}, {}
        self.over_visit = None           # the first occurrence beyond V
        self.released = []
        self.missing = None
        self.forcing_ok = True
        self.arrival_differs = 0
        self.xcheck = {"arg_and_triggered_by": 0, "arg_vs_triggered_by_differ": 0, "no_cause_for_label": 0}
        self.unmatched = {n: [] for n in w.nodes}  # listener -> emissions of its inputs not yet matched to a start
        self.listeners = {}                        # input (method or label) -> listeners that are not and_
        self.and_listeners = {}                    # input -> and_ listeners
        self.and_pending = {n: [] for n in w.nodes}  # and_ listener -> (input, emission) since its last start
        for n in w.nodes:
            ins = inputs_of(w, n)
            is_and = len(ins) > 1 and w.rule(n, DEFAULT) == ALL
            for i in ins:
                (self.and_listeners if is_and else self.listeners).setdefault(i, []).append(n)

    # stub side
    async def step(self, n, x, and_inputs, is_router):
        """The body of every stub: records the arrival and its cause, asks for a router's label, waits at the gate
        and returns the label or the occurrence's token."""
        from crewai.events.event_context import get_triggering_event_id
        v = self.visits.get(n, 0) + 1
        self.visits[n] = v
        key = (n, v)
        self.arrival_seq.append(key)
        self.arrivals += 1
        if Adapter.over_visit_bound(v, self.bounds) and self.over_visit is None:
            self.over_visit = key
        mt = TOKEN.match(x) if isinstance(x, str) else None
        by_arg = (mt.group(1), int(mt.group(2))) if mt else None
        eid = get_triggering_event_id()
        by_tb = self.fid2occ.get(eid) if eid else None
        if by_arg is not None and by_tb is not None:
            self.xcheck["arg_and_triggered_by"] += 1
            if by_arg != by_tb:
                self.xcheck["arg_vs_triggered_by_differ"] += 1
        if and_inputs:
            c = self._and_cause(n, and_inputs)
        else:
            c = self._cause(n, by_arg, by_tb, x)
        self.cause[key] = c
        latest = self.released[-1] if self.released else KICKOFF
        if not isinstance(c, frozenset) and c != latest:
            self.arrival_differs += 1
        if is_router:
            try:
                a = self.chooser.answer(n, v, list(self.w.labels_of(n)))
            except BaseException as e:  # noqa: BLE001  (MissingChoice of a strict replay)
                self.missing = e
                raise asyncio.CancelledError()
        else:
            a = f"{n}#{v}"
        self.used[key] = a
        ev = asyncio.Event()
        self.gates[key] = ev
        self.pending.append(key)
        CUR.set(key)
        try:
            await ev.wait()
        except asyncio.CancelledError:
            if key in self.pending:
                self.pending.remove(key)
            self.cancelled.append(key)
            raise
        return a

    def _and_cause(self, n, inputs):
        """An and_ listener's cause: the latest emission of each input at the first point, among the emissions since
        its last start (in completion order), where every input has emitted; those emissions are consumed. The engine
        can start an and_ listener later than that point (it registers an input's completion only after that
        input's router cascade, fact (c)), so the point is taken from the emissions, not from the arrival time. If
        no such point exists: the latest emission of each input."""
        pend = self.and_pending[n]
        latest, j = {}, None
        for idx, (i, o) in enumerate(pend):
            latest[i] = o
            if all(x in latest for x in inputs):
                j = idx
                break
        if j is None:
            return frozenset(self.last_emit.get(i, ("?", 0)) for i in inputs)
        del pend[: j + 1]
        return frozenset(latest[i] for i in inputs)

    def _cause(self, n, by_arg, by_tb, x):
        """The emission that started n (not an and_ listener). Every emission of one of n's inputs (a method's
        completion, a router's label) owes n one start (CF-3, CF-4); starts are matched to the emissions not yet
        matched. The output token in the argument decides when it names such an emission (direct method input);
        otherwise the latest unmatched emission: the engine runs the listeners of a later emission inside the
        cascade of an earlier one before the earlier one's own listeners (fact (c)), so starts arrive last in,
        first out. With no unmatched emission (the engine starts n more often than its inputs emit): the latest
        emission of an input. A start: the kickoff."""
        ins = inputs_of(self.w, n)
        if not ins:
            return KICKOFF
        pool = self.unmatched[n]
        if by_arg is not None and by_arg in pool:
            pool.remove(by_arg)
            return by_arg
        if pool:
            return pool.pop()
        pos = {k: i for i, k in enumerate(self.released)}
        last = [self.last_emit[i] for i in ins if i in self.last_emit]
        if last:
            return max(last, key=lambda o: pos.get(o, -1))
        self.xcheck["no_cause_for_label"] += 1
        return KICKOFF

    def finished(self, result, fid):
        """Called when a method returns: maps its finished event to the occurrence and records its emissions."""
        key = CUR.get()
        if key is None:
            return
        if fid is not None:
            self.fid2occ[fid] = key
        self.last_emit[key[0]] = key
        emitted = [key[0]]
        if self.w.labels_of(key[0]) and result is not None:
            self.last_emit[str(result)] = key
            emitted.append(str(result))
        for i in emitted:
            for t in self.listeners.get(i, ()):
                self.unmatched[t].append(key)
            for t in self.and_listeners.get(i, ()):
                self.and_pending[t].append((i, key))

    # driver side
    async def drive(self, flow, deadline):
        """Runs kickoff_async() and releases one gate at a time after quiescence; returns the end state."""
        from orchestra.stub import quiescent
        kick = asyncio.ensure_future(flow.kickoff_async())
        end = None
        while True:
            if time.monotonic() > deadline:
                end = End("crash", detail="timeout")
                break
            if not await quiescent(self, kick.done):
                end = End("crash", detail="loop not quiescent")
                break
            if self.missing is not None:
                end = End("crash", detail="missing choice")
                break
            n_events = self._events_so_far()
            if self.over_visit is not None or n_events > self.bounds.rounds:
                end = End("bound")
                break
            if kick.done():
                break
            if self.pending and n_events >= self.bounds.rounds:
                # the next release would complete an occurrence whose event is beyond B: cut before releasing it
                end = End("bound")
                break
            if not self.pending:
                end = End("crash", detail="no pending gate and kickoff not done")
                break
            try:
                key = self.chooser.release(list(self.pending))
            except BaseException as e:  # noqa: BLE001
                self.missing = e
                end = End("crash", detail="missing choice")
                break
            self.pending.remove(key)
            self.released.append(key)
            self.order.append(key)
            self.gates[key].set()
        if end is not None and not kick.done():
            self.cancelled_before_cut = list(self.cancelled)
            kick.cancel()
            try:
                await kick
            except BaseException:  # noqa: BLE001
                pass
            self.cancelled = self.cancelled_before_cut
        if end is None:
            try:
                out = kick.result()
                end = End("complete", out)
            except BaseException as e:  # noqa: BLE001
                end = End("crash", detail=f"{type(e).__name__}: {e}"[:300])
        return end

    # projection
    def _events(self):
        """The word's events: the kickoff, then per released occurrence (in release order) its round of plain
        occurrences, followed by one event for the and_ occurrences whose latest input it is. That event's cause is
        the union of their cause sets and its round is a multiset, so the projection does not depend on method
        names (two and_ listeners made ready by one completion have no order of their own)."""
        by_cause, ands = {}, {}
        for key in self.arrival_seq:
            c = self.cause[key]
            if isinstance(c, frozenset):
                ands.setdefault(c, []).append(key)
            else:
                by_cause.setdefault(c, []).append(key)
        pos = {k: i for i, k in enumerate(self.released)}
        and_after = {}
        for c, keys in ands.items():
            last = max(c, key=lambda k: pos.get(k, -1))
            for k in keys:
                and_after.setdefault(last, []).append((c, k))
        evs = [(KICKOFF, by_cause.get(KICKOFF, []))]
        for r in self.released:
            evs.append((r, by_cause.get(r, [])))
            group = and_after.get(r, [])
            if group:
                evs.append((frozenset().union(*(c for c, _ in group)), [k for _, k in group]))
        return evs

    def numbering_differs(self, word) -> str:
        """Visits are numbered in arrival order; the specification numbers them in the order of the events that
        cause them. When the engine starts the occurrences of one method out of that order (a deferred start), the
        two numberings name different occurrences and router answers keyed by visit would be read for the wrong
        occurrence; such a run is not projected (tool error with this reason)."""
        seen = {}
        for e in word.events:
            for o in e.round:
                seen[o.node] = seen.get(o.node, 0) + 1
                if o.visit != seen[o.node]:
                    return f"{o.node}#{o.visit} is the {seen[o.node]}th occurrence of {o.node} in event order"
        return ""

    def _events_so_far(self):
        return len(self._events())

    def word(self, end: End) -> Word:
        """The projected word, cut at the bound if the run was cut."""
        evs = self._events()
        if end.kind == "bound":
            if self.over_visit is not None:
                cut = next(i for i, (_, keys) in enumerate(evs) if self.over_visit in keys)
                evs = evs[:cut]
            evs = evs[: self.bounds.rounds]
        events = tuple(Event(c, tuple(Occ(k[0], k[1], self.used.get(k)) for k in keys)) for c, keys in evs)
        cancelled = frozenset(k for k in self.cancelled)
        return Word(events, end, cancelled)
