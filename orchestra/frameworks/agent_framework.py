"""A_AgentFramework: the adapter for Microsoft Agent Framework workflows (docs/contracts/agent-framework.md).

Builds W with `WorkflowBuilder`: every node is a `FunctionExecutor` whose body is a gated `async` stub, an edge without
an explicit group is an `add_edge` (with the router label as its condition), and an explicit "all" group is an
`add_fan_in_edges`. Runs `Workflow.run()` once on a fresh instance in the worker's own event loop, forces the
completion order (one gate released at a time, after loop quiescence) and projects the run to a word with one event
per superstep. Imports agent_framework only inside the worker and in `validity` (it is not a dependency of the
package).

Messages are tokens (node, visit, answer, superstep). A stub learns its superstep from the tokens it receives (one
more than the latest sender's) and its cause from their senders; a fan-in target receives the list of the buffered
tokens. The end value of a completed run is the content of the fan-in buffers left at the end (the stranded
messages, by source node), read from the engine's edge runners.

Instrumentation points (contract Section 3): (1) stub entry: the received tokens, visit, superstep; (2) the gate and
the token sent on release; (3) the driver's releases; (4) the return or exception of `Workflow.run()`; (5) the fan-in
buffers after the run (a private attribute of the engine's runner); (6) build: validity; (7) loop quiescence
(orchestra.stub.quiescent). Bounds: B supersteps and V visits per node; an occurrence that would be in superstep B+1
or visit V+1 cuts the run (end state bound) and the word keeps the supersteps before the one it would be in.
Pruning: none.
"""
from __future__ import annotations

import asyncio
import logging
import time

from orchestra.adapter import Adapter, Chooser, EngineRun, MissingChoice
from orchestra.model import ALL, ANY, DEFAULT, KICKOFF, Bounds, End, Event, Occ, Word, Workflow

INPUT = "<input>"


def fan_in_groups(w: Workflow, n: str) -> dict:
    """The explicit groups of node n's incoming edges: group name -> edges, in sorted order."""
    out: dict = {}
    for e in w.incoming(n):
        if e.group is not None:
            out.setdefault(e.group, []).append(e)
    return out


def single_edges(w: Workflow, n: str) -> list:
    """Node n's outgoing edges that are not in an explicit group (each an `add_edge`)."""
    return [e for e in w.outgoing(n) if e.group is None]


def entry_of(w: Workflow) -> str:
    """The start executor: the single entry node (validity has checked there is exactly one)."""
    return w.starts()[0]


def stranded_value(buffers) -> tuple | None:
    """The end value from fan-in buffers given as (target, [source node, ...]) pairs: the sorted pairs with a
    nonempty source list, or None if every buffer is empty."""
    out = tuple(sorted((t, tuple(sorted(srcs))) for t, srcs in buffers if srcs))
    return out or None


class AgentFrameworkAdapter(Adapter):
    """The adapter for agent-framework workflows (module docstring)."""
    framework = "Agent Framework workflows"
    erase_order = True
    restrictions = ("W: one entry executor", "W: fan-in edges unconditional",
                    "W: one run per Workflow instance", "W: one message per occurrence")
    instrumentation = ("stub entry: received tokens, visit, superstep", "gate and sent token", "driver releases",
                       "Workflow.run() return or exception", "fan-in buffers after the run (private attribute)",
                       "build: validity", "loop quiescence")
    template = "agent_framework"

    def __init__(self, version: str = "1.26.0", timeout: float = 30.0):
        self.version, self.timeout = version, timeout

    def validity(self, w: Workflow) -> str | None:
        """None if w is in the fragment (contract Section 1) and the engine builds it, else the reason."""
        if len(w.starts()) != 1:
            return "AF1: exactly one entry executor"
        for e in w.edges:
            ls = w.labels_of(e.src)
            if e.cond is not None and (e.cond[0] != "label" or e.cond[1] not in ls):
                return f"AF2: condition {e.cond!r} on {e.src}->{e.dst} is not a label of {e.src}"
            if e.cond is None and ls and e.group is None:
                return f"AF2: unconditional edge {e.src}->{e.dst} from router {e.src}"
        pairs = [(e.src, e.dst) for e in w.edges]
        if len(pairs) != len(set(pairs)):
            return "AF3: two edges with the same source and target"
        for n in w.nodes:
            for g, es in fan_in_groups(w, n).items():
                if w.rule(n, g) != ALL:
                    return f"AF4: explicit group {g} of {n} is not 'all' (an 'any' join is separate edges)"
                if len(es) < 2:
                    return f"AF4: fan-in group {g} of {n} has fewer than two edges"
                if any(e.cond is not None for e in es):
                    return f"AF4: fan-in group {g} of {n} has a conditional edge"
            unset = [e for e in w.incoming(n) if e.group is None]
            if len(unset) >= 2 and w.rule(n, DEFAULT) != ANY:
                return f"AF5: {n} has several single edges but node activation 'all'"
        try:
            self._build(w, None)
        except Exception as e:  # noqa: BLE001
            return f"AF6: the engine rejects the workflow: {type(e).__name__}: {e}"[:300]
        return None

    def alphabet(self, w: Workflow, node: str) -> list:
        """A router's labels, else the single answer None."""
        return list(w.labels_of(node)) or [None]

    def _build(self, w: Workflow, ctl):
        """The engine workflow of w with stub executors bound to ctl (None: stubs that only send)."""
        from agent_framework import FunctionExecutor, WorkflowBuilder, WorkflowContext

        def make(n):
            async def stub(msg: object, ctx: WorkflowContext) -> None:
                tok = await ctl.step(n, msg) if ctl is not None else (n, 0, None, 0)
                if tok is not None:
                    await ctx.send_message(tok)
            # this module uses postponed annotations; the engine inspects the real types
            stub.__annotations__ = {"msg": object, "ctx": WorkflowContext, "return": None}
            return FunctionExecutor(stub, id=n, input=object, output=object)
        ex = {n: make(n) for n in w.nodes}
        b = WorkflowBuilder(start_executor=ex[entry_of(w)], max_iterations=10 ** 6)
        for e in w.edges:
            if e.group is None:
                if e.cond is None:
                    b.add_edge(ex[e.src], ex[e.dst])
                else:
                    b.add_edge(ex[e.src], ex[e.dst], condition=lambda m, l=e.cond[1]: m[2] == l)
        for n in w.nodes:
            for g, es in sorted(fan_in_groups(w, n).items()):
                b.add_fan_in_edges([ex[e.src] for e in es], ex[n])
        return b.build()

    def run(self, w: Workflow, chooser: Chooser, bounds: Bounds) -> EngineRun:
        """Runs the installed engine once with the chooser's labels and completion order and projects the run."""
        logging.getLogger("agent_framework").setLevel(logging.CRITICAL)
        ctl = _Ctl(w, chooser, bounds)
        try:
            wf = self._build(w, ctl)
        except Exception as e:  # noqa: BLE001
            return EngineRun(Word((), End("crash", detail=f"build: {e}")), {}, [], detail="build failed")
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            end = loop.run_until_complete(ctl.drive(wf, time.monotonic() + self.timeout))
        except BaseException as e:  # noqa: BLE001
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
        word, odd = ctl.word(end)
        return EngineRun(word, dict(ctl.used), list(ctl.order), detail=ctl.detail, inconclusive=odd)


class _Ctl:
    """Gates, visits, answers, supersteps and causes of one run, and its driver."""

    def __init__(self, w, chooser, bounds):
        self.w, self.chooser, self.bounds = w, chooser, bounds
        self.visits, self.used, self.order = {}, {}, []
        self.gates, self.pending, self.arrivals = {}, [], 0
        self.occs = []                   # (superstep, Occ, sources) in arrival order
        self.cut = None                  # the first occurrence beyond a bound
        self.missing = None
        self.detail = ""

    async def step(self, n, msg):
        """The body of every stub: derives superstep and cause from the received tokens, checks the bounds, asks for
        the answer, waits at the gate and returns the token to send."""
        toks = msg if isinstance(msg, list) else [msg]
        if any(not isinstance(t, tuple) for t in toks):
            toks = [(INPUT, 0, None, -1)]
        k = max(t[3] for t in toks) + 1
        v = self.visits.get(n, 0) + 1
        if k >= self.bounds.rounds or Adapter.over_visit_bound(v, self.bounds):
            if self.cut is None:
                self.cut = (n, v, k)
            await asyncio.Event().wait()  # never released: the driver ends the run
        self.visits[n] = v
        key = (n, v)
        try:
            a = self.chooser.answer(n, v, list(self.w.labels_of(n)) or [None])
        except BaseException as e:  # noqa: BLE001  (MissingChoice of a strict replay)
            self.missing = e
            await asyncio.Event().wait()
        self.used[key] = a
        src = tuple(sorted(t[0] for t in toks))
        self.occs.append((k, Occ(n, v, a), src))
        self.arrivals += 1
        ev = asyncio.Event()
        self.gates[key] = ev
        self.pending.append(key)
        await ev.wait()
        return (n, v, a, k)

    async def drive(self, wf, deadline):
        """Runs Workflow.run() and releases one gate at a time after quiescence; returns the end state."""
        from orchestra.stub import quiescent
        task = asyncio.ensure_future(wf.run((INPUT, 0, None, -1)))
        end = None
        while True:
            if time.monotonic() > deadline:
                end = End("crash", detail="timeout")
                break
            if not await quiescent(self, task.done):
                end = End("crash", detail="loop not quiescent")
                break
            if self.missing is not None:
                end = End("crash", detail="missing choice")
                break
            if self.cut is not None:
                end = End("bound")
                break
            if task.done():
                break
            if not self.pending:
                end = End("crash", detail="no pending gate and the run not done")
                break
            try:
                key = self.chooser.release(list(self.pending))
            except BaseException as e:  # noqa: BLE001
                self.missing = e
                end = End("crash", detail="missing choice")
                break
            self.pending.remove(key)
            self.order.append(key)
            self.gates[key].set()
        if end is not None and not task.done():
            task.cancel()
            try:
                await task
            except BaseException:  # noqa: BLE001
                pass
            return end
        if end is None:
            try:
                res = task.result()
                state = res.get_final_state()
                self.detail = f"final state {getattr(state, 'name', state)}"
                end = End("complete", stranded_value(self._buffers(wf)))
            except BaseException as e:  # noqa: BLE001
                end = End("crash", detail=f"{type(e).__name__}: {e}"[:300])
        return end

    @staticmethod
    def _buffers(wf):
        """(target, [source node of each buffered message]) for every fan-in edge runner of the engine."""
        out = []
        for r in getattr(wf._runner, "_edge_runners", []):
            buf = getattr(r, "_buffer", None)
            if buf is None:
                continue
            srcs = [m.data[0] for msgs in buf.values() for m in msgs]
            out.append((r._edges[0].target_id, srcs))
        return out

    def word(self, end):
        """The word: one event per superstep (the kickoff, then ("step", k-1, deliveries)), and a reason when the
        supersteps observed are not contiguous (the projection is then inconclusive)."""
        by_k: dict = {}
        for k, o, src in self.occs:
            if self.cut is not None and k >= self.cut[2]:
                continue  # the superstep of the cut is not in the word
            by_k.setdefault(k, []).append((o, src))
        ks = sorted(by_k)
        odd = "" if ks == list(range(len(ks))) else f"supersteps observed {ks}"
        evs = []
        for k in ks:
            rnd = tuple(o for o, _ in by_k[k])
            if k == 0:
                evs.append(Event(KICKOFF, rnd))
            else:
                evs.append(Event(("step", k - 1, tuple(sorted((o.node, s) for o, s in by_k[k]))), rnd))
        return Word(tuple(evs), end), odd
