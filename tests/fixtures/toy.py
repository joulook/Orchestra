"""TEST FIXTURE: a toy step engine with GraphFlow-like semantics (credit per node cleared on a run, one run per
step, conditions on the speaker's own message), driven through the Adapter interface with gates simulated by the
chooser. Planted behaviours for the tests: `ignore_node_any` (node-level "any" ignored), `crash_on` (the engine
raises when a node is selected), `scramble` (the word shows a round in reverse arrival order: a forcing failure),
`stop_after` (the engine ends a run as complete after that many rounds), `extra` (a node selected once more than
the semantics says, in the round after its first run), `swap_rounds` (two consecutive rounds of the word swapped)."""
from __future__ import annotations

import itertools

from orchestra.adapter import Adapter, Chooser, EngineRun
from orchestra.diagnostics import o_drop
from orchestra.model import ALL, ANY, DEFAULT, Bounds, End, Occ, Word, Workflow, holds


def alphabet(w: Workflow, node: str) -> list:
    """The toy engine's alphabet: the router labels, or one keyword set per realizable truth vector."""
    if w.labels_of(node):
        return list(w.labels_of(node))
    ks = sorted(w.keywords(node))
    out, seen = [], set()
    for r in range(len(ks) + 1):
        for S in itertools.combinations(ks, r):
            a = frozenset(S)
            vec = tuple(holds(e.cond, a) for e in w.outgoing(node))
            if vec not in seen:
                seen.add(vec)
                out.append(a)
    return out


class ToyAdapter(Adapter):
    """The toy engine as an Adapter, with the planted behaviours of the module docstring."""
    framework, version = "toy", "1"
    erase_order = False
    restrictions = ("W: synchronous steps",)
    instrumentation = ("selection", "arrival", "end")
    template = "graphflow"

    def __init__(self, ignore_node_any=False, crash_on=None, scramble=False, stop_after=None, extra=None,
                 swap_rounds=None):
        self.ignore_node_any, self.crash_on, self.scramble = ignore_node_any, crash_on, scramble
        self.stop_after, self.extra, self.swap_rounds = stop_after, extra, swap_rounds

    def validity(self, w):
        """Rejects only workflows without a start node."""
        if not w.starts():
            return "no start node"
        return None

    def alphabet(self, w, node):
        """The node's alphabet (module function `alphabet`)."""
        return alphabet(w, node)

    def diagnose(self, w, word):
        """The O-drop count of the word."""
        return {"o_drop": o_drop(w, word)}

    def run(self, w: Workflow, chooser: Chooser, bounds: Bounds) -> EngineRun:
        """Runs the toy engine step by step with the chooser's answers and release orders."""
        st = {"used": {}, "order": [], "rounds": []}
        try:
            end = self._run(w, chooser, bounds, st)
        except Exception as e:  # noqa: BLE001  (engine exceptions come back as the end state "crash")
            end = End("crash", detail=f"{type(e).__name__}: {e}")
        rounds = st["rounds"]
        if self.swap_rounds is not None and len(rounds) > self.swap_rounds + 1:
            i = self.swap_rounds
            rounds[i], rounds[i + 1] = rounds[i + 1], rounds[i]
        return EngineRun(Word.of_rounds(rounds, end), st["used"], st["order"])

    def _run(self, w, chooser, bounds, st):
        used, order, rounds = st["used"], st["order"], st["rounds"]
        credit = {n: set() for n in w.nodes}
        sel = sorted(w.starts())
        visits, extra_done = {}, False
        while True:
            if any(self.over_visit_bound(visits.get(n, 0) + 1, bounds) for n in sel):
                return End("bound")
            keys = []
            for n in sel:
                if n == self.crash_on:
                    raise RuntimeError(f"engine crash at {n}")
                visits[n] = visits.get(n, 0) + 1
                k = (n, visits[n])
                used[k] = chooser.answer(n, visits[n], self.alphabet(w, n))
                keys.append(k)
            pending, arrived = list(keys), []
            while pending:
                k = chooser.release(pending)
                pending.remove(k)
                arrived.append(k)
            order += arrived
            shown = list(reversed(arrived)) if (self.scramble and len(arrived) > 1) else arrived
            rounds.append(tuple(Occ(n, v, used[(n, v)]) for n, v in shown))
            if self.stop_after is not None and len(rounds) >= self.stop_after:
                return End("complete")
            for n, v in arrived:
                for e in w.outgoing(n):
                    if holds(e.cond, used[(n, v)]):
                        credit[e.dst].add(e)
            nxt = []
            for t in w.nodes:
                ok = False
                for g, (es, explicit, xrule, act) in w.group_parts(t).items():
                    rule = xrule if explicit else (ALL if self.ignore_node_any else act)
                    got = [e for e in es if e in credit[t]]
                    if (rule == ALL and len(got) == len(es)) or (rule == ANY and got):
                        ok = True
                if ok:
                    nxt.append(t)
                    credit[t] = set()
            if self.extra and not extra_done and self.extra in [n for n, _ in arrived]:
                nxt.append(self.extra)
                extra_done = True
            if not nxt:
                return End("complete")
            if len(rounds) >= bounds.rounds:
                return End("bound")
            sel = sorted(nxt)
