"""A_GraphFlow: the adapter for AutoGen AgentChat's GraphFlow (docs/contracts/graphflow.md Sections 1-3, 5, 6).

Builds W with DiGraphBuilder, runs the installed GraphFlow with stub agents whose answers and arrival order come from
a Chooser (no model, no network), projects the manager's speaker-selection steps to rounds, and reports the end
state. Imports autogen only inside the worker (autogen is not a dependency of the package).

Instrumentation points (contract Section 3): (1) GraphFlowManager.select_speaker, wrapped after it returns: the
round's occurrences in the engine's list order, the visit bound; (2) GraphFlowManager.update_message_thread,
wrapped: one call per response in arrival order; releases the next gate; (3) the stub's on_messages: awaits its gate
and returns the chosen representative message; (4) DiGraphBuilder.build and GraphFlow(...): validity; (5)
TaskResult.stop_reason and exceptions of run: the end state. The wrappers do not change return values.

Bounds: the engine runs with max_turns = B + 1 and the adapter cuts the run in select_speaker when the engine selects
a speaker for step B + 1 (end state bound); a run whose engine selects no speaker, or only its stop agent, completes.
So the end state after B steps is decided by readiness in every version: before 0.7 the engine checked max_turns
before readiness (completion needed the selection of its stop agent), from 0.7 readiness first. V per node, cut in
select_speaker as well.
Pruning: none (the product key of docs/model.md is not implemented).
"""
from __future__ import annotations

import asyncio
import itertools

from orchestra.adapter import Adapter, Chooser, EngineRun
from orchestra.model import ALL, ANY, DEFAULT, Bounds, End, Occ, Word, Workflow, holds

STOP_TEXT = "Digraph execution is complete"
OLD_STOP_TEXT = "Stop message received"   # releases before 0.7: the stop agent's message
MAXTURN_TEXT = "Maximum number of turns"
STOP_AGENT = "DiGraphStopAgent"
RESERVED = {"user", STOP_AGENT}


def text_of(answer) -> str:
    """The representative message of an abstract answer (a presence set of keywords)."""
    return " ".join(sorted(answer)) if answer else "."


def alphabet(w: Workflow, node: str) -> list:
    """Realizable truth vectors of the node's outgoing conditions, one representative presence set each (smallest
    set first, then lexicographic): contract Section 2. Presence is computed on the representative text, so
    keywords that contain one another are handled as the engine handles them."""
    ks = sorted(w.keywords(node))
    out, seen = [], set()
    for r in range(len(ks) + 1):
        for S in itertools.combinations(ks, r):
            txt = text_of(frozenset(S))
            present = frozenset(k for k in ks if k in txt)
            vec = tuple(holds(e.cond, present) for e in w.outgoing(node))
            if vec not in seen:
                seen.add(vec)
                out.append(present)
    return out


class CutRun(Exception):
    """Raised in select_speaker to cut a run at the round or visit bound (end state "bound")."""
    pass


class GraphFlowAdapter(Adapter):
    """The GraphFlow adapter: validity rules R1-R8 of the contract, the keyword alphabet, the forced arrival
    order, the projection of speaker-selection steps to rounds, and the end state."""
    framework = "AutoGen GraphFlow"
    erase_order = False
    restrictions = ("W: synchronous steps",)
    instrumentation = ("select_speaker (after)", "update_message_thread (around)", "stub on_messages",
                       "DiGraphBuilder.build / GraphFlow(): validity", "stop_reason / exceptions: end state")
    template = "graphflow"

    def __init__(self, version: str, timeout: float = 30.0, orders: str = "all"):
        """orders: "all" (the chooser picks every release, so all arrival orders are enumerated) or "identity"
        (responses are released in the engine's list order; a scope restriction, reported with the counts)."""
        self.version = version
        self.timeout = timeout
        self.orders = orders

    # ---- validity -------------------------------------------------------------------------------------------
    def validity(self, w: Workflow) -> str | None:
        """None if the workflow is in the fragment and the installed DiGraphBuilder and GraphFlow accept it; else
        the rule it breaks (adapter rules R3, R6, R7, one entry point) or the engine's error text."""
        if w.labels:
            return "R3: router labels are not GraphFlow conditions"
        if len(w.entry) > 1:
            return "one entry point at most (set_entry_point)"
        for n in w.nodes:
            if n in RESERVED:
                return f"R6: reserved node name {n}"
        for e in w.edges:
            if e.cond is not None and e.cond[0] == "label":
                return "R3: label condition"
            if e.cond is not None and e.cond[0] == "kw" and not e.cond[1].replace("_", "").isalnum():
                return "R7: keyword characters"
        try:
            self._build(w, None, Bounds())
        except Exception as e:  # noqa: BLE001
            return f"engine: {type(e).__name__}: {e}"[:300]
        return None

    def alphabet(self, w, node):
        """The node's answer alphabet (module function `alphabet`)."""
        return alphabet(w, node)

    def diagnose(self, w, word):
        """The O-drop diagnostics of a word: taken edges dropped (o_drop) and whether the run drops (o_drop_run)."""
        from orchestra.diagnostics import o_drop
        return {"o_drop": o_drop(w, word), "o_drop_run": int(o_drop_pending(w, word) is not None)}

    # ---- build ----------------------------------------------------------------------------------------------
    def _build(self, w: Workflow, ctl, bounds: Bounds):
        import logging
        logging.disable(logging.CRITICAL)
        from autogen_agentchat.agents import BaseChatAgent
        from autogen_agentchat.base import Response
        from autogen_agentchat.messages import TextMessage
        from autogen_agentchat.teams import DiGraphBuilder, GraphFlow

        class Stub(BaseChatAgent):
            def __init__(self, name, ctl):
                super().__init__(name, "stub")
                self._ctl = ctl

            @property
            def produced_message_types(self):
                return (TextMessage,)

            async def on_messages(self, messages, cancellation_token):
                content = await self._ctl.turn(self.name)
                return Response(chat_message=TextMessage(content=content, source=self.name))

            async def on_reset(self, cancellation_token):
                pass

        class Flow(GraphFlow):
            def _create_group_chat_manager_factory(self, *a, **kw):
                f = super()._create_group_chat_manager_factory(*a, **kw)
                c = self._ctl

                def factory():
                    mgr = f()
                    osel, oupd = mgr.select_speaker, mgr.update_message_thread

                    async def select_speaker(thread):
                        r = await osel(thread)
                        r = [r] if isinstance(r, str) else list(r)
                        if c is not None:
                            c.on_select(r)
                        return r

                    async def update_message_thread(msgs):
                        await oupd(msgs)
                        if c is not None and msgs:
                            c.on_processed(msgs[-1].source)

                    mgr.select_speaker = select_speaker
                    mgr.update_message_thread = update_message_thread
                    return mgr
                return factory

        agents = {n: Stub(n, ctl) for n in w.nodes}
        b = DiGraphBuilder()
        for n in w.nodes:
            act = w.rule(n, DEFAULT)
            b.add_node(agents[n], activation=act) if act != ALL else b.add_node(agents[n])
        for e in w.edges:
            kw = {}
            if e.group is not None:
                kw["activation_group"] = e.group
                kw["activation_condition"] = w.rule(e.dst, e.group)
            b.add_edge(agents[e.src], agents[e.dst], condition=_cond(e.cond), **kw)
        for n in w.entry:
            b.set_entry_point(agents[n])
        g = b.build()
        fl = Flow.__new__(Flow)
        fl._ctl = ctl
        Flow.__init__(fl, participants=b.get_participants(), graph=g,
                      max_turns=None if bounds.rounds is None else bounds.rounds + 1)
        return fl, TextMessage

    # ---- run ------------------------------------------------------------------------------------------------
    def run(self, w: Workflow, chooser: Chooser, bounds: Bounds) -> EngineRun:
        """Runs the installed GraphFlow once on a fresh event loop with stub agents and projects it to a word
        (Adapter.run). The end state is complete on the engine's completion message (or a selection without speakers),
        bound on the max_turns message or a cut, stopped on another stop reason, crash on an exception."""
        ctl = _Ctl(self, w, chooser, bounds)
        try:
            fl, TextMessage = self._build(w, ctl, bounds)
        except Exception as e:  # noqa: BLE001
            return EngineRun(Word((), End("crash", detail=f"build: {e}")), {}, [], detail="build failed")
        ctl.TextMessage = TextMessage
        loop = asyncio.new_event_loop()
        try:
            res = loop.run_until_complete(asyncio.wait_for(fl.run(task="task"), self.timeout))
            sr = res.stop_reason or ""
            if STOP_TEXT in sr or OLD_STOP_TEXT in sr or ctl.no_speaker:
                end = End("complete")
            elif MAXTURN_TEXT in sr:
                end = End("bound")
            else:
                end = End("stopped", detail=sr[:200])
        except BaseException as e:  # noqa: BLE001
            from orchestra.adapter import MissingChoice
            if isinstance(e, MissingChoice):
                raise
            end = End("bound") if ctl.cut else End("crash", detail=f"{type(e).__name__}: {e}"[:300])
        finally:
            loop.close()
        # forcing holds when every round arrived in the chosen release order and the engine's conditions agreed with
        # the alphabet; the word is built from the observed arrival order, not from the chosen one
        ok = all(r["arrived"] == r["release"] for r in ctl.rounds) and not ctl.check_mismatch
        rounds = [tuple(Occ(n, v, r["answers"][(n, v)]) for (n, v) in r["arrived"]) for r in ctl.rounds]
        word = Word.of_rounds(rounds, end)
        info = "list orders: " + ";".join(",".join(r["speakers"]) for r in ctl.rounds)
        if ctl.check_mismatch:
            info += "; engine condition check disagrees with the alphabet: " + ctl.check_mismatch
        return EngineRun(word, ctl.used, ctl.order, forcing_ok=ok, detail=info)


def _cond(c):
    """A condition of W as a GraphFlow edge condition: None, a keyword string, or a callable over the message."""
    if c is None:
        return None
    if c[0] == "kw":
        return c[1]
    if c[0] == "tt":
        ks, table = tuple(c[1]), c[2]
        return lambda m, ks=ks, table=table: frozenset(k for k in ks if k in m.to_model_text()) in table
    raise ValueError(c)


class _Ctl:
    """The run controller shared by the wrapped manager and the stub agents: chooses answers, forces the arrival
    order inside each step, enforces the bounds, and records the projection (one round per speaker selection)."""

    def __init__(self, adapter, w, chooser, bounds):
        self.adapter, self.w, self.chooser, self.bounds = adapter, w, chooser, bounds
        self.rounds, self.visits, self.used, self.order = [], {}, {}, []
        self.cut, self.check_mismatch, self.no_speaker = False, "", False
        self.TextMessage = None

    def on_select(self, speakers):
        """Called after the manager selects the speakers of a step: cuts the run at the bounds, chooses the answers
        of the new occurrences, fixes their release order and opens a new round. A selection without speakers, or of
        the stop agent only, marks the run as complete."""
        if speakers == [STOP_AGENT] or not speakers:
            self.no_speaker = True
            return
        b = self.bounds
        # the engine runs with max_turns = B + 1, so a selection for step B + 1 happens here and is cut: the end
        # state after B steps is "bound" exactly when a node is still ready
        if b.rounds is not None and len(self.rounds) >= b.rounds:
            self.cut = True
            raise CutRun("round bound")
        counts = {}
        for s in speakers:
            counts[s] = counts.get(s, 0) + 1
        if b.visits is not None and any(self.visits.get(s, 0) + m > b.visits for s, m in counts.items()):
            self.cut = True
            raise CutRun("visit bound")
        keys = []
        for s in speakers:
            v = self.visits.get(s, 0) + 1
            self.visits[s] = v
            a = self.chooser.answer(s, v, alphabet(self.w, s))
            self.used[(s, v)] = a
            keys.append((s, v))
        pending, release = list(keys), []
        while pending:
            # occurrences of one node keep their visit order (one agent container handles requests in turn)
            firsts = [k for k in pending if not any(p[0] == k[0] and p[1] < k[1] for p in pending)]
            k = self.chooser.release(firsts) if self.adapter.orders == "all" else firsts[0]
            pending.remove(k)
            release.append(k)
        self.order += release
        self.rounds.append({"speakers": list(speakers), "answers": {k: self.used[k] for k in keys},
                            "release": release, "arrived": []})
        # one gate per occurrence; only the first occurrence of the release order is open, on_processed opens the
        # next one after the manager has processed the previous response, so arrivals follow the chosen order
        self.queue = {s: [k for k in keys if k[0] == s] for s in set(speakers)}
        self.events = {k: asyncio.Event() for k in keys}
        self.n = 0
        self.events[release[0]].set()

    async def turn(self, name):
        """The stub agent's turn: waits until its occurrence is released, then returns the representative message.
        Also checks that the engine's own condition evaluation agrees with the alphabet on that message."""
        k = self.queue[name].pop(0)
        await self.events[k].wait()
        a = self.rounds[-1]["answers"][k]
        txt = text_of(a)
        if self.TextMessage is not None:
            m = self.TextMessage(content=txt, source=name)
            for e in self.w.outgoing(name):
                if holds(e.cond, a) != _engine_check(e, m):
                    self.check_mismatch = f"{name}->{e.dst} on {txt!r}"
        return txt

    def on_processed(self, source):
        """Called after the manager has processed a response: appends the occurrence to the round's arrival order
        and releases the next occurrence of the step."""
        if not self.rounds:
            return
        r = self.rounds[-1]
        cand = [k for k in r["release"] if k[0] == source and k not in r["arrived"]]
        if not cand:
            return
        r["arrived"].append(cand[0])
        self.n += 1
        if self.n < len(r["release"]):
            self.events[r["release"][self.n]].set()


def _engine_check(e, m) -> bool:
    """The condition of edge e evaluated the way the engine evaluates it, on message m."""
    c = _cond(e.cond)
    if c is None:
        return True
    if isinstance(c, str):
        return c in m.to_model_text()
    return bool(c(m))


def o_drop_pending(w: Workflow, word: Word):
    """The per-run O-drop diagnostic: per round, remove the round's speakers from the
    pending set, then add the target of every edge taken by a message of the round; a run that ends complete with a
    nonempty pending set drops. Returns the pending set, or None if the run does not drop or did not end complete."""
    if word.end.kind != "complete":
        return None
    pending = set()
    for r in word.rounds():
        pending -= {o.node for o in r}
        for o in r:
            for e in w.outgoing(o.node):
                if holds(e.cond, o.answer):
                    pending.add(e.dst)
    return frozenset(pending) or None


# ---- a labelled 4-node space: start S, inner P, Q, leaf E ---------------------------------------------------

def labelled_space(any_variants: bool = False):
    """Yields (id, workflow, reach) over all 3,375 graphs: start S (entry), inner P, Q, leaf E; each of S, P, Q has
    out-edges to a subset of {P, Q, E}, all conditional (keyword c<T>) or all unconditional. With any_variants, also
    every variant with activation="any" on a nonempty subset of P, Q, E with two or more incoming edges (self edges
    counted)."""
    targets = ["P", "Q", "E"]
    per_node = []
    for k in range(0, 4):
        for sub in itertools.combinations(targets, k):
            per_node.append(tuple((t, None) for t in sub))
            if sub:
                per_node.append(tuple((t, "c" + t) for t in sub))
    for combo in itertools.product(per_node, repeat=3):
        g = dict(zip(["S", "P", "Q"], combo))
        gid = ";".join(f"{n}>" + ",".join(f"{t}{'?' if c else ''}" for (t, c) in g[n]) for n in ["S", "P", "Q"])
        edges = [(n, t, None if c is None else ("kw", c)) for n in ["S", "P", "Q"] for (t, c) in g[n]]
        w = Workflow.make(["S", "P", "Q", "E"], edges, entry="S")
        reach = _reach(g)
        yield gid, w, reach
        if any_variants:
            indeg = {n: 0 for n in ["S", "P", "Q", "E"]}
            for n in ["S", "P", "Q"]:
                for (t, _) in g[n]:
                    indeg[t] += 1
            cand = [n for n in ["P", "Q", "E"] if indeg[n] >= 2]
            for k in range(1, len(cand) + 1):
                for sub in itertools.combinations(cand, k):
                    wv = Workflow.make(w.nodes, w.edges, [(n, DEFAULT, ANY) for n in sub], w.entry)
                    yield gid + "|any:" + ",".join(sub), wv, reach


def _reach(g):
    """Whether the leaf E is reachable from S in the out-edge map g of `labelled_space`."""
    seen, st = set(), ["S"]
    while st:
        x = st.pop()
        if x == "E":
            return True
        if x in seen or x == "E":
            continue
        seen.add(x)
        st.extend(y for (y, _) in g.get(x, ()))
    return False
