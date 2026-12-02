# Smoke code, not part of the package; orchestra/frameworks/graphflow.py supersedes it. Kept because the
# order-erasure check of docs/contracts/graphflow.md was run with it.
# Purpose: drive the installed AutoGen GraphFlow with stub agents (no model, no network), force the arrival order
# of the responses inside a round, and record the word (rounds of execution occurrences) and the end state.
import asyncio, itertools, socket, logging

def _blocked(*a, **k):
    raise RuntimeError("network blocked by the smoke code")

socket.socket.connect = _blocked
socket.socket.connect_ex = _blocked
socket.create_connection = _blocked
logging.disable(logging.CRITICAL)

from autogen_agentchat.agents import BaseChatAgent
from autogen_agentchat.base import Response
from autogen_agentchat.messages import TextMessage
from autogen_agentchat.teams import DiGraphBuilder, GraphFlow

import os
MUTANT = os.environ.get("ORDER_MUTANT")
STOP_TEXT = "Digraph execution is complete"
MAXTURN_TEXT = "Maximum number of turns"
STOP_AGENT = "DiGraphStopAgent"  # releases before 0.7
OLD_STOP_TEXT = "Stop message received"
# Engine-side scheduling mutant (control only): ENGINE_MUTANT=firstmsg makes the manager evaluate every response of a
# round with two or more occurrences on the content of the response that arrived first in that round.
ENGINE_MUTANT = os.environ.get("ENGINE_MUTANT")

# A workflow spec: {"nodes": [...], "entry": name|None, "act": {node: "any"},
#                   "edges": [(src, tgt, cond, group, actcond), ...]}
# cond: None | ("str", kw) | ("in", kw) | ("notin", kw)   (the last two are callables, as in the documentation)


def cond_arg(c):
    """A condition spec as a GraphFlow edge condition (string or callable)."""
    if c is None:
        return None
    k, s = c
    if k == "str":
        return s
    if k == "in":
        return lambda m, s=s: s in m.to_model_text()
    if k == "notin":
        return lambda m, s=s: s not in m.to_model_text()
    raise ValueError(c)


class Stub(BaseChatAgent):
    """A stub agent whose reply comes from the controller."""
    def __init__(self, name, ctl):
        super().__init__(name, "stub")
        self._ctl = ctl

    @property
    def produced_message_types(self):
        """The stub produces text messages only."""
        return (TextMessage,)

    async def on_messages(self, messages, cancellation_token):
        """Waits for the gate of this occurrence and replies with the chosen answer."""
        content = await self._ctl.turn(self.name)
        return Response(chat_message=TextMessage(content=content, source=self.name))

    async def on_reset(self, cancellation_token):
        """Nothing to reset."""
        pass


class Flow(GraphFlow):
    """Instrumentation only: select_speaker and update_message_thread are wrapped after/around the originals;
    their results are not changed."""

    def _create_group_chat_manager_factory(self, *a, **kw):
        f = super()._create_group_chat_manager_factory(*a, **kw)
        ctl = self._ctl

        def factory():
            mgr = f()
            osel, oupd = mgr.select_speaker, mgr.update_message_thread

            async def select_speaker(thread):
                r = await osel(thread)
                r = [r] if isinstance(r, str) else list(r)
                if ctl is not None:
                    ctl.on_select(r)
                return r

            async def update_message_thread(msgs):
                if ENGINE_MUTANT == "firstmsg" and ctl is not None and msgs and ctl.rounds:
                    r = ctl.rounds[-1]
                    m = msgs[-1]
                    if len(r["occs"]) >= 2 and any(o[0] == m.source for o in r["occs"]):
                        if not r["arrived"]:
                            ctl.first_content = m.content
                        else:
                            msgs = list(msgs[:-1]) + [TextMessage(content=ctl.first_content, source=m.source)]
                await oupd(msgs)
                if ctl is not None and msgs:
                    ctl.on_processed(msgs[-1].source)

            mgr.select_speaker = select_speaker
            mgr.update_message_thread = update_message_thread
            return mgr

        return factory


def build(spec, ctl, bound):
    """Builds the GraphFlow of a spec with stub agents; `bound` is max_turns."""
    agents = {n: Stub(n, ctl) for n in spec["nodes"]}
    b = DiGraphBuilder()
    for n in spec["nodes"]:
        a = spec.get("act", {}).get(n)
        b.add_node(agents[n], activation=a) if a else b.add_node(agents[n])
    for (s, t, c, g, ac) in spec["edges"]:
        kw = {}
        if g is not None:
            kw["activation_group"] = g
        if ac is not None:
            kw["activation_condition"] = ac
        b.add_edge(agents[s], agents[t], condition=cond_arg(c), **kw)
    if spec.get("entry"):
        b.set_entry_point(agents[spec["entry"]])
    g = b.build()
    fl = Flow.__new__(Flow)
    fl._ctl = ctl
    # The bound is the engine's own turn counter: one turn = one completed speaker-selection step.
    Flow.__init__(fl, participants=b.get_participants(), graph=g, max_turns=bound)
    return fl, g


def validity(spec, bound):
    """None if the engine accepts the spec, else the error text."""
    try:
        build(spec, None, bound)
        return None
    except Exception as e:  # noqa: BLE001
        return f"{type(e).__name__}: {e}"


def alphabet(spec, graph):
    """Answer alphabet per node: realizable truth vectors of its outgoing conditions, each with a validated
    representative message (the conditions are evaluated by the engine's DiGraphEdge.check_condition on the
    actual message). Candidates: the keyword subsets of the node's vocabulary joined by a space; '.' if empty."""
    out = {}
    for n in spec["nodes"]:
        edges = graph.nodes[n].edges
        vocab = sorted({c[1] for (s, t, c, g, ac) in spec["edges"] if s == n and c is not None})
        reps = {}
        for k in range(len(vocab) + 1):
            for sub in itertools.combinations(vocab, k):
                text = " ".join(sub) if sub else "."
                msg = TextMessage(content=text, source=n)
                vec = tuple(e.check_condition(msg) for e in edges)
                reps.setdefault(vec, text)
        out[n] = reps  # vector -> representative text
    return out


def release_orders(occs):
    """Permutations of the round's occurrences that keep occurrences of the same node in visit order
    (a node's container handles its requests one after another). Identity first."""
    idx = list(range(len(occs)))
    res, seen = [], set()
    for p in itertools.permutations(idx):
        seq = [occs[i] for i in p]
        ok = all(seq.index(a) < seq.index(b) for a in occs for b in occs if a[0] == b[0] and a[1] < b[1])
        if ok and tuple(seq) not in seen:
            seen.add(tuple(seq))
            res.append(seq)
    return res


class Ctl:
    """The run controller: chooses answers and the release order of each round and records the rounds."""
    def __init__(self, choose):
        self.choose = choose
        self.rounds = []
        self.visits = {}
        self.stop_agent = False
        self.first_content = None

    def on_select(self, speakers):
        """Called after a speaker selection: opens a round and releases its first occurrence."""
        if speakers == [STOP_AGENT]:
            self.stop_agent = True
            return
        occs = []
        for s in speakers:
            v = self.visits.get(s, 0)
            self.visits[s] = v + 1
            occs.append((s, v))
        answers, release = self.choose(len(self.rounds), occs)
        self.rounds.append({"speakers": list(speakers), "occs": occs, "answers": answers,
                            "release": release, "arrived": []})
        self.queue = {s: [o for o in occs if o[0] == s] for s in set(speakers)}
        self.events = {o: asyncio.Event() for o in occs}
        self.k = 0
        if release:
            self.events[release[0]].set()

    async def turn(self, name):
        """A stub's turn: waits for its gate and returns the chosen answer."""
        occ = self.queue[name].pop(0)
        await asyncio.wait_for(self.events[occ].wait(), 10)
        ans = self.rounds[-1]["answers"][occ]
        if MUTANT and name == MUTANT and self.k == 0:
            ans = "."  # control only: the answer depends on the arrival position, which the detector must flag
        return ans

    def on_processed(self, source):
        """Called after a response is processed: records the arrival and releases the next occurrence."""
        if not self.rounds:
            return
        r = self.rounds[-1]
        cand = [o for o in r["occs"] if o[0] == source and o not in r["arrived"]]
        if not cand:
            return
        r["arrived"].append(cand[0])
        self.k += 1
        if self.k < len(r["release"]):
            self.events[r["release"][self.k]].set()


async def run_once(spec, bound, choose, timeout=30):
    """Runs the spec once with the chooser `choose` and returns (controller, end state)."""
    ctl = Ctl(choose)
    fl, _ = build(spec, ctl, bound)
    try:
        res = await asyncio.wait_for(fl.run(task="task"), timeout)
        sr = res.stop_reason or ""
        end = "complete" if (STOP_TEXT in sr or OLD_STOP_TEXT in sr) else ("bound" if MAXTURN_TEXT in sr else "other:" + sr[:200])
    except Exception as e:  # noqa: BLE001
        end = "crash:" + f"{type(e).__name__}: {e}"[:200]
    for r in ctl.rounds:
        if r["release"] and r["arrived"] and r["arrived"] != r["release"][: len(r["arrived"])]:
            end = "forcing-failed"
    return ctl, end


def erased(ctl):
    """The rounds with the order inside each round erased."""
    return tuple(tuple(sorted((o, r["answers"][o]) for o in r["occs"])) for r in ctl.rounds)


def ordered(ctl):
    """The speakers of each round in the engine's list order."""
    return tuple(tuple(r["speakers"]) for r in ctl.rounds)


def assignment(ctl):
    """The answers of all occurrences of the run."""
    return frozenset((o, r["answers"][o]) for r in ctl.rounds for o in r["occs"])
