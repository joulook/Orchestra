# Smoke code, not part of the package (docs/contracts/crewai-flow.md, Section 7).
# CrewAI Flow with gated async stubs: forces the completion order
# (a linearisation of completions) and the router labels, records the word (events with the rounds they cause,
# attributed by cause, plus cancelled occurrences) and the end state, and checks whether the word for fixed answers
# depends on the linearisation. Cause of an occurrence: the occurrence whose output token it received as argument;
# for a router label (or no token), the occurrence whose MethodExecutionFinishedEvent id is the engine's
# triggering event id; neither: the kickoff. The arrival-time attribution is kept to cross-check quiescence. Run under a network namespace without network
# (unshare -rn) or with the socket patch below.
import asyncio, contextvars, itertools, json, os, re, socket, sys, time
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")


def _blocked(*a, **k):
    raise RuntimeError("network blocked by the smoke code")


socket.socket.connect = _blocked
socket.socket.connect_ex = _blocked
socket.create_connection = _blocked
import logging
logging.disable(logging.CRITICAL)
from crewai.flow.flow import Flow, and_, listen, or_, router, start
from crewai.events.event_context import get_triggering_event_id

CUR_OCC = contextvars.ContextVar("CUR_OCC", default=None)
TOKEN = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)#([0-9]+)$")

# A flow spec: {name: (kind, trigger, labels)} with kind in {start, listen, router}; trigger: None (start),
# a name (method or label), ("or", [..]) or ("and", [..]); labels: list for routers.
QUIET = 3          # consecutive yields with an empty ready queue and no new arrival
MAX_YIELDS = 10000


class Ctl:
    """The run controller: visit counting, gates, the cause of each occurrence and the recorded events."""
    def __init__(self, V):
        self.V = V
        self.visits = {}
        self.pending = []      # occurrences waiting at their gate, in arrival order
        self.gates = {}
        self.events = []       # [(released occurrence, answer, [occurrences arrived after the release])]
        self.initial = []      # occurrences arrived before the first release (the kickoff round)
        self.cancelled = []
        self.over_bound = False
        self.fid2occ = {}      # finished-event id -> occurrence
        self.last_done = {}    # method or label -> its latest completed (emitting) occurrence
        self.cause = {}        # occurrence -> cause (occurrence or "kickoff")
        self.by_arrival = {}   # occurrence -> latest released occurrence at its arrival, or "kickoff"
        self.xcheck = {"arg_vs_triggered_by_differ": 0, "arg_and_triggered_by": 0, "cause_vs_arrival_differ": 0,
                       "no_triggered_by_for_label": 0}

    def arrive(self, m, x, and_inputs=None):
        """Registers an arriving occurrence of method m with argument x: its gate, its cause (output token,
        triggering event id, the and_ inputs' latest completions, or the kickoff) and the cross-checks."""
        v = self.visits.get(m, 0) + 1
        self.visits[m] = v
        occ = (m, v)
        self.gates[occ] = asyncio.Event()
        self.pending.append(occ)
        (self.events[-1][2] if self.events else self.initial).append(occ)
        self.by_arrival[occ] = self.events[-1][0] if self.events else "kickoff"
        mt = TOKEN.match(x) if isinstance(x, str) else None
        by_arg = (mt.group(1), int(mt.group(2))) if mt else None
        eid = get_triggering_event_id()
        by_tb = self.fid2occ.get(eid) if eid else None
        if by_arg is not None and by_tb is not None:
            self.xcheck["arg_and_triggered_by"] += 1
            if by_arg != by_tb:
                self.xcheck["arg_vs_triggered_by_differ"] += 1
        if by_arg is None and x is not None and by_tb is None:
            self.xcheck["no_triggered_by_for_label"] += 1
        c = by_arg or by_tb or "kickoff"
        if c != self.by_arrival[occ]:
            self.xcheck["cause_vs_arrival_differ"] += 1
        if and_inputs:
            # an and_ listener is caused by the set of inputs that satisfied it: the latest completion of each
            c = tuple(sorted(self.last_done.get(i, ("?", 0)) for i in and_inputs))
        self.cause[occ] = c
        if v > self.V:
            self.over_bound = True
        return occ


def build(spec, ctl, answers):
    """Builds a Flow subclass from a spec ({name: (kind, trigger, labels)}) with gated stub methods."""
    ns = {}
    for name, (kind, trig, labels) in spec.items():
        ai = trig[1] if isinstance(trig, tuple) and trig[0] == "and" else None

        def make(name=name, kind=kind, ai=ai):
            async def stub(self, x=None):
                occ = ctl.arrive(name, x, ai)
                CUR_OCC.set(occ)
                try:
                    await ctl.gates[occ].wait()
                except asyncio.CancelledError:
                    ctl.cancelled.append(occ)
                    raise
                return answers[occ] if kind == "router" else f"{name}#{occ[1]}"
            stub.__name__ = stub.__qualname__ = name
            return stub
        f = make()
        t = trig
        if isinstance(t, tuple):
            t = (or_ if t[0] == "or" else and_)(*t[1])
        if kind == "start":
            f = start()(f)
        elif kind == "listen":
            f = listen(t)(f)
        else:
            f = router(t, emit=list(labels))(f)
        ns[name] = f
    async def _execute_method(self, method_name, method, *args, **kwargs):
        r, fid = await Flow._execute_method(self, method_name, method, *args, **kwargs)
        o = CUR_OCC.get()
        if fid is not None:
            ctl.fid2occ[fid] = o
        if o is not None:
            ctl.last_done[o[0]] = o
            if spec[o[0]][0] == "router" and r is not None:
                ctl.last_done[str(r)] = o      # a label emission: its cause is the router occurrence
        return r, fid
    ns["_execute_method"] = _execute_method
    return type("F", (Flow,), ns)()


def _thread_wait(loop):
    """True if some task waits on a future chained from a thread (concurrent.futures), e.g. event-bus handlers."""
    me = asyncio.current_task()
    for t in asyncio.all_tasks(loop):
        if t is me or t.done():
            continue
        if t._fut_waiter is not None and _chained(t._fut_waiter):
            return True
    return False


def _chained(w):
    if w.done():
        return False
    if any("_chain_future" in repr(cb) for cb in (w._callbacks or [])):
        return True
    return any(_chained(c) for c in getattr(w, "_children", []) if not isinstance(c, asyncio.Task))


async def quiesce(ctl, kick):
    """Quiescent: the loop's ready queue is empty, no task waits on work in a thread, no timer is scheduled, and
    the set of arrivals has not changed, on QUIET consecutive checks."""
    loop = asyncio.get_running_loop()
    quiet, last, n = 0, None, 0
    while quiet < QUIET:
        thread = _thread_wait(loop)
        await asyncio.sleep(0.0005 if thread else 0)
        n += 1
        if n > MAX_YIELDS:
            return False
        state = (len(ctl.pending), sum(len(e[2]) for e in ctl.events) + len(ctl.initial), kick.done())
        idle = not loop._ready and not thread and not loop._scheduled
        quiet = quiet + 1 if (idle and state == last) else 0
        last = state
    return True


async def run_once(spec, V, choose):
    """choose(step, pending, ctl) -> (occurrence to release, answer for it); returns the record."""
    ctl = Ctl(V)
    answers = {}
    flow = build(spec, ctl, answers)
    kick = asyncio.ensure_future(flow.kickoff_async())
    end, step = None, 0
    while True:
        if not await quiesce(ctl, kick):
            end = "crash:not quiescent"
            break
        if kick.done():
            break
        if ctl.over_bound:
            end = "bound"
            break
        if not ctl.pending:
            end = "crash:no pending gate and kickoff not done"
            break
        occ, ans = choose(step, list(ctl.pending), spec)
        step += 1
        if ans is not None:
            answers[occ] = ans
        ctl.pending.remove(occ)
        ctl.events.append((occ, ans, []))
        ctl.gates[occ].set()
    ctl.cancelled_by_engine = list(ctl.cancelled)   # cancellations before the adapter's cut
    if end is not None and not kick.done():
        kick.cancel()
        try:
            await kick
        except BaseException:  # noqa: BLE001
            pass
    if end is None:
        try:
            out = kick.result()
            end = "complete:" + repr(out)
        except BaseException as e:  # noqa: BLE001
            end = "crash:" + f"{type(e).__name__}: {e}"[:200]
    return ctl, answers, end


def explore(spec, V, cap):
    """Enumerates every linearisation and label choice of a spec depth first (at most `cap` runs) and checks
    whether the word for fixed answers depends on the linearisation."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    prefix, recs, complete = [], [], True
    xc = {"arg_vs_triggered_by_differ": 0, "arg_and_triggered_by": 0, "cause_vs_arrival_differ": 0,
          "no_triggered_by_for_label": 0}
    while True:
        pos, arities = [0], []

        def choose(step, pending, spec_):
            opts = []
            for occ in pending:
                kind, _, labels = spec_[occ[0]]
                for a in (labels if kind == "router" else [None]):
                    opts.append((occ, a))
            idx = prefix[pos[0]] if pos[0] < len(prefix) else 0
            pos[0] += 1
            arities.append(len(opts))
            return opts[idx]

        ctl, answers, end = loop.run_until_complete(run_once(spec, V, choose))
        completed = [e[0] for e in ctl.events if e[0] not in ctl.cancelled_by_engine]
        rounds = {}
        for occ in ctl.cause:
            rounds.setdefault(ctl.cause[occ], []).append(occ)   # arrival order inside a round
        def fmt(o):
            if o == "kickoff":
                return o
            if isinstance(o[0], tuple):
                return "+".join(fmt(i) for i in o)
            return f"{o[0]}#{o[1]}"
        causal = {fmt(c): [fmt(o) for o in r] for c, r in rounds.items()}
        for k in xc:
            xc[k] += ctl.xcheck[k]
        recs.append({"answers": {f"{k[0]}#{k[1]}": v for k, v in sorted(answers.items())},
                     "initial": [f"{m}#{v}" for m, v in ctl.initial],
                     "events": [[f"{o[0]}#{o[1]}", a, [f"{m}#{v}" for m, v in r]] for o, a, r in ctl.events],
                     "completed": sorted(f"{m}#{v}" for m, v in completed),
                     "cancelled": sorted(f"{m}#{v}" for m, v in ctl.cancelled_by_engine),
                     "end": end, "causal_rounds": causal})
        pr = (prefix + [0] * len(arities))[: len(arities)]
        while pr and pr[-1] + 1 >= arities[len(pr) - 1]:
            pr.pop()
        if not pr:
            break
        pr[-1] += 1
        prefix = pr
        if len(recs) >= cap:
            complete = False
            break
    loop.close()
    # Order check: group by the answers used; an outcome = (completed occurrences, cancelled, end).
    # The final value (CF-9: output of the last completion) depends on the linearisation by the documented rule, so
    # it is compared separately from the order-erased outcome (occurrences completed, cancelled, end kind).
    # The word compared: the causal rounds (event -> its round, order inside kept, and the same with the order
    # erased), the answers, the cancelled occurrences and the end kind; the linearisation itself is the instance.
    groups, vgroups, ogroups = {}, {}, {}
    # Runs cut at the visit bound are left out: where the cut falls depends on the linearisation by construction.
    for r in recs:
        if r["end"] == "bound":
            continue
        key = json.dumps(r["answers"], sort_keys=True)
        erased = {c: sorted(rr) for c, rr in r["causal_rounds"].items()}
        groups.setdefault(key, set()).add(json.dumps([erased, r["cancelled"], r["end"].split(":")[0]], sort_keys=True))
        ogroups.setdefault(key, set()).add(json.dumps([r["causal_rounds"], r["cancelled"], r["end"].split(":")[0]],
                                                      sort_keys=True))
        vgroups.setdefault(key, set()).add(r["end"])
    dep = {k: sorted(v) for k, v in groups.items() if len(v) > 1}
    vdep = sum(1 for v in vgroups.values() if len(v) > 1)
    odep = sum(1 for v in ogroups.values() if len(v) > 1)
    return {"runs": len(recs), "complete": complete, "answer_groups": len(groups), "dependent_groups": len(dep),
            "final_value_dependent_groups": vdep, "round_order_dependent_groups": odep, "xcheck": xc, "bound_runs": sum(r["end"] == "bound" for r in recs), "dependent_examples": dict(list(dep.items())[:3]),
            "ends": sorted({r["end"] for r in recs}), "first_run": recs[0]}


S, L, R = "start", "listen", "router"
SPECS = {
    # documentation examples (FL, v1.15.47), stubs async
    "fl_or": {"start_method": (S, None, None), "second_method": (L, "start_method", None),
              "logger": (L, ("or", ["start_method", "second_method"]), None)},
    "fl_and": {"start_method": (S, None, None), "second_method": (L, "start_method", None),
               "logger": (L, ("and", ["start_method", "second_method"]), None)},
    "fl_router": {"start_method": (S, None, None), "second_method": (R, "start_method", ["success", "failed"]),
                  "third_method": (L, "success", None), "fourth_method": (L, "failed", None)},
    "fl_output": {"first_method": (S, None, None), "second_method": (L, "first_method", None)},
    # small flows
    "two_starts_or": {"a": (S, None, None), "b": (S, None, None), "c": (L, ("or", ["a", "b"]), None)},
    "two_starts_and": {"a": (S, None, None), "b": (S, None, None), "c": (L, ("and", ["a", "b"]), None)},
    "fanout_or": {"s": (S, None, None), "a": (L, "s", None), "b": (L, "s", None),
                  "c": (L, ("or", ["a", "b"]), None)},
    "fanout_or_shared": {"s": (S, None, None), "a": (L, "s", None), "b": (L, "s", None),
                         "c": (L, ("or", ["a", "b"]), None), "d": (L, "a", None)},
    "fanout_and": {"s": (S, None, None), "a": (L, "s", None), "b": (L, "s", None),
                   "c": (L, ("and", ["a", "b"]), None)},
    "router_sibling": {"s": (S, None, None), "r": (R, "s", ["go", "stop"]), "p": (L, "s", None),
                       "q": (L, "p", None), "g": (L, "go", None), "h": (L, "stop", None)},
    "and_label": {"s": (S, None, None), "r": (R, "s", ["go", "stop"]), "m": (L, "s", None),
                  "j": (L, ("and", ["go", "m"]), None), "h": (L, "stop", None)},
    "router_loop": {"s": (S, None, None), "r": (R, ("or", ["s", "x"]), ["again", "done"]),
                    "x": (L, "again", None), "e": (L, "done", None)},
    "router_loop_and": {"s": (S, None, None), "r": (R, ("or", ["s", "x"]), ["again", "done"]),
                        "x": (L, "again", None), "y": (L, "again", None),
                        "j": (L, ("and", ["x", "y"]), None), "e": (L, "done", None)},
}

if __name__ == "__main__":
    V, cap, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    names = sys.argv[4:] or list(SPECS)
    with open(out, "w") as f:
        for n in names:
            t = time.time()
            r = explore(SPECS[n], V, cap)
            r["name"], r["V"], r["secs"] = n, V, round(time.time() - t, 2)
            f.write(json.dumps(r) + "\n"); f.flush()
            print(n, r["runs"], "complete" if r["complete"] else "TRUNCATED", "groups", r["answer_groups"],
                  "dependent", r["dependent_groups"], "value-dependent", r["final_value_dependent_groups"], "order-incl-dependent",
                  r["round_order_dependent_groups"], "xcheck", r["xcheck"], "bound-runs", r["bound_runs"],
                  r["ends"][:4], json.dumps(r["dependent_examples"])[:600], flush=True)
