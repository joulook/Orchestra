"""The workflow and word model W (docs/model.md).

A workflow has nodes, directed edges with a condition from a finite condition language, activation groups per node
(flat, combined by OR, each with rule "all" or "any"), entry nodes and, for routers, a finite label alphabet.
A word is a sequence of events, each with the round it causes, plus the cancelled occurrences and the end state.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

ALL, ANY = "all", "any"
DEFAULT = ""  # in rules: (node, DEFAULT, rule) is the node-level activation, the rule of the node's default group

# ---------------------------------------------------------------------------------------------------------------
# Conditions. An answer is abstract: for keyword languages the set of keywords present in the message, for routers
# the label. A condition is a hashable tuple:
#   None                          always true
#   ("kw", k)                     true iff keyword k is present
#   ("tt", K, T)                  truth table over the keyword tuple K: true iff (present & K) is in T (frozensets)
#   ("label", l)                  true iff the answer is label l


def kw(k: str):
    """The condition `k in text`: true iff keyword k is present in the answer."""
    return ("kw", k)


def not_kw(k: str):
    """`k not in text` as a truth table over {k}."""
    return ("tt", (k,), frozenset([frozenset()]))


def label(l: str):
    """The condition of a router edge: true iff the answer is label l."""
    return ("label", l)


def holds(cond, answer) -> bool:
    """Evaluates a condition (encoded as above) on an abstract answer: a frozenset of present keywords for
    keyword languages, a label for routers."""
    if cond is None:
        return True
    tag = cond[0]
    if tag == "kw":
        return isinstance(answer, frozenset) and cond[1] in answer
    if tag == "tt":
        present = answer if isinstance(answer, frozenset) else frozenset()
        return frozenset(present & frozenset(cond[1])) in cond[2]
    if tag == "label":
        return answer == cond[1]
    raise ValueError(f"unknown condition {cond!r}")


def cond_keywords(cond) -> frozenset:
    """The keywords a condition reads (empty for None and for label conditions)."""
    if cond is None or cond[0] == "label":
        return frozenset()
    if cond[0] == "kw":
        return frozenset([cond[1]])
    return frozenset(cond[1])


# ---------------------------------------------------------------------------------------------------------------
# Workflow


@dataclass(frozen=True, order=True)
class Edge:
    """A directed edge src -> dst with a condition and an optional explicit activation group."""
    src: str
    dst: str
    cond: Any = None
    group: str | None = None      # None: unset; the edge is in the group named after dst (GF-5). A string: set
                                  # explicitly. An explicit group named after dst is the same group as the unset
                                  # edges, but the set/unset bit is kept: GF-8 lets readings treat them differently


@dataclass(frozen=True)
class Workflow:
    """A workflow of W: nodes, edges, activation rules, entry nodes and router labels (docs/model.md Section 1).
    Immutable and hashable; build it with `Workflow.make`, which normalises the order of every field."""
    nodes: tuple
    edges: tuple                  # tuple[Edge], sorted
    rules: tuple = ()             # ((node, group, rule)): (n, DEFAULT, r) is n's node-level activation;
                                  # (n, name, r) the activation_condition of n's explicit group `name`
    entry: tuple = ()             # explicit entry nodes; () = the sources
    labels: tuple = ()            # ((router, (label, ...))) for frameworks with routers

    @staticmethod
    def make(nodes: Iterable[str], edges: Iterable[Edge | tuple], rules: Mapping | Iterable = (),
             entry: Iterable[str] | str = (), labels: Mapping | Iterable = ()) -> "Workflow":
        """Builds and validates a workflow. Edges may be Edge objects or tuples; rules a mapping
        {(node, group or None): rule} or triples, where group None (or DEFAULT) is the node-level activation."""
        es = tuple(sorted(e if isinstance(e, Edge) else Edge(*e) for e in edges))
        if isinstance(entry, str):
            entry = (entry,)
        if isinstance(rules, Mapping):
            rules = [(n, g, r) for (n, g), r in rules.items()]
        rules = [(n, DEFAULT if g is None else g, r) for n, g, r in rules]
        if isinstance(labels, Mapping):
            labels = labels.items()
        w = Workflow(tuple(nodes), es, tuple(sorted(rules)), tuple(sorted(entry)),
                     tuple(sorted((r, tuple(ls)) for r, ls in labels)))
        w.check()
        return w

    def check(self) -> None:
        """Raises ValueError unless the workflow is well formed: distinct nodes, edges and rules on known nodes,
        nonempty explicit group names, entry nodes among the nodes, and no two edges with the same source, target and
        condition."""
        ns = set(self.nodes)
        if len(ns) != len(self.nodes):
            raise ValueError("duplicate node")
        for e in self.edges:
            if e.src not in ns or e.dst not in ns:
                raise ValueError(f"edge {e} outside the nodes")
        for n, g, r in self.rules:
            if r not in (ALL, ANY) or n not in ns:
                raise ValueError(f"bad rule {(n, g, r)}")
        for e in self.edges:
            if e.group is not None and (not isinstance(e.group, str) or e.group == DEFAULT):
                raise ValueError(f"explicit group name must be a nonempty string: {e}")
        for n in self.entry:
            if n not in ns:
                raise ValueError(f"entry {n} not a node")
        keys = [(e.src, e.dst, repr(e.cond)) for e in self.edges]
        if len(keys) != len(set(keys)):
            raise ValueError("two edges with the same source, target and condition")

    # groups ------------------------------------------------------------------------------------------------
    def group_of(self, e: Edge) -> str:
        """The group name (GF-5): the explicit name, or the target's name when unset."""
        return e.group if e.group is not None else e.dst

    def incoming(self, n: str) -> tuple:
        """The edges into node n."""
        return tuple(e for e in self.edges if e.dst == n)

    def outgoing(self, n: str) -> tuple:
        """The edges out of node n."""
        return tuple(e for e in self.edges if e.src == n)

    def rule(self, n: str, g: str) -> str:
        """The rule ("all" or "any") of node n's group g, where g = DEFAULT is the node-level activation; "all"
        when no rule is given."""
        for m, h, r in self.rules:
            if m == n and h == g:
                return r
        return ALL

    def group_parts(self, n: str) -> dict:
        """group name -> (edges, has an explicitly set edge, explicit rule or None, node activation). The raw
        material for readings that resolve GF-8 differently."""
        out: dict = {}
        for e in self.incoming(n):
            out.setdefault(self.group_of(e), []).append(e)
        act = self.rule(n, DEFAULT)
        res = {}
        for g, es in sorted(out.items()):
            explicit = any(e.group is not None for e in es)
            res[g] = (tuple(es), explicit, self.rule(n, g) if explicit else None, act)
        return res

    def groups(self, n: str) -> dict:
        """group name -> (rule, edges) under GF-8's resolution: a group with an explicitly set edge has its
        explicit rule (default "all"), also when it is named after the node; a group of unset edges only has the
        node-level activation."""
        return {g: (xr if ex else act, es) for g, (es, ex, xr, act) in self.group_parts(n).items()}

    def sources(self) -> tuple:
        """The nodes without incoming edges."""
        return tuple(n for n in self.nodes if not self.incoming(n))

    def starts(self) -> tuple:
        """The nodes a run starts with: the explicit entry nodes, or the sources when there are none."""
        return self.entry if self.entry else self.sources()

    def labels_of(self, n: str) -> tuple:
        """The router label alphabet of node n (empty if n is not a router)."""
        for r, ls in self.labels:
            if r == n:
                return ls
        return ()

    def keywords(self, n: str) -> frozenset:
        """The keywords read by the conditions of n's outgoing edges."""
        out = frozenset()
        for e in self.outgoing(n):
            out |= cond_keywords(e.cond)
        return out

    # renaming ----------------------------------------------------------------------------------------------
    def rename(self, m: Mapping[str, str]) -> "Workflow":
        """Renames nodes without merging or splitting groups: an explicit group named after its target is renamed
        with the target; another explicit group whose name would equal the target's new name gets a fresh name."""
        gmap = {}
        for n in self.nodes:
            names = {e.group for e in self.incoming(n) if e.group is not None}
            taken = {m[n]} | {g for g in names if g != n}
            for g in sorted(names):
                if g == n:
                    gmap[(n, g)] = m[n]
                elif g == m[n]:
                    k = 1
                    while f"{g}~{k}" in taken:
                        k += 1
                    gmap[(n, g)] = f"{g}~{k}"
                    taken.add(gmap[(n, g)])
                else:
                    gmap[(n, g)] = g
        es = [Edge(m[e.src], m[e.dst], e.cond, None if e.group is None else gmap[(e.dst, e.group)])
              for e in self.edges]
        rules = [(m[n], g if g == DEFAULT else gmap.get((n, g), m[n] if g == n else g), r)
                 for n, g, r in self.rules]
        return Workflow.make([m[n] for n in self.nodes], es, rules, [m[n] for n in self.entry],
                             [(m[r], ls) for r, ls in self.labels])


# ---------------------------------------------------------------------------------------------------------------
# Words

KICKOFF = "kickoff"


@dataclass(frozen=True, order=True)
class Occ:
    """An execution occurrence: the visit-th run of a node, with the answer it gave."""
    node: str
    visit: int
    answer: Any = None

    @property
    def key(self) -> tuple:
        """The (node, visit) key by which answers and orders are indexed."""
        return (self.node, self.visit)

    def __str__(self) -> str:
        return f"{self.node}#{self.visit}"


@dataclass(frozen=True)
class End:
    """The end state of a run: its kind and, where the framework documents one, the returned value.
    Only kind and value take part in equality; `detail` is diagnostic text."""
    kind: str                     # complete | stopped | bound | crash
    value: Any = None             # the documented return value, if any (CrewAI CF-9)
    detail: str = ""              # not compared

    def __eq__(self, other) -> bool:
        return isinstance(other, End) and (self.kind, self.value) == (other.kind, other.value)

    def __hash__(self) -> int:
        return hash((self.kind, repr(self.value)))


@dataclass(frozen=True)
class Event:
    """An event of a word: its cause (the kickoff, a step, or completed occurrences) and the round it causes."""
    cause: Any                    # KICKOFF, ("step", i), an occurrence key, or a frozenset of keys (and_)
    round: tuple                  # tuple[Occ] in arrival order


@dataclass(frozen=True)
class Word:
    """The observable behaviour of one run: the events with their rounds, the end state, and the occurrences that
    were started and cancelled (docs/model.md Section 3)."""
    events: tuple                 # tuple[Event]
    end: End
    cancelled: frozenset = frozenset()

    @staticmethod
    def of_rounds(rounds: Iterable[Iterable[Occ]], end: End) -> "Word":
        """A step-structured word (GraphFlow): round i is caused by step i-1, the first by the kickoff."""
        evs = tuple(Event(KICKOFF if i == 0 else ("step", i - 1), tuple(r)) for i, r in enumerate(rounds))
        return Word(evs, end)

    def rounds(self) -> list:
        """The rounds of the word, in event order."""
        return [e.round for e in self.events]

    def rename(self, m: Mapping[str, str]) -> "Word":
        """Renames nodes in occurrences, causes, cancelled keys, and occurrence tokens ("n#v") used as values."""
        def key(k):
            if isinstance(k, tuple) and len(k) == 2 and k[0] in m:
                return (m[k[0]], k[1])
            if isinstance(k, frozenset):
                return frozenset(key(x) for x in k)
            return k

        def val(x):
            if isinstance(x, str) and "#" in x and x.split("#")[0] in m:
                n, v = x.split("#", 1)
                return f"{m[n]}#{v}"
            return x
        evs = tuple(Event(key(e.cause), tuple(Occ(m[o.node], o.visit, val(o.answer)) for o in e.round))
                    for e in self.events)
        return Word(evs, End(self.end.kind, val(self.end.value), self.end.detail),
                    frozenset(key(k) for k in self.cancelled))

    def count(self, node: str, k: int) -> int:
        """How often `node` occurs in round k (0 if the word has no round k)."""
        if k >= len(self.events):
            return 0
        return sum(1 for o in self.events[k].round if o.node == node)

    def __str__(self) -> str:
        rs = " ".join("[" + ", ".join(str(o) for o in e.round) + "]" for e in self.events)
        c = f" cancelled {sorted(map(str, self.cancelled))}" if self.cancelled else ""
        return f"{rs} {self.end.kind}{'' if self.end.value is None else ':' + repr(self.end.value)}{c}"


def round_key(r: tuple, erase_order: bool):
    """A round as compared: the sequence of (node, visit, answer); with the order erased, the multiset of
    (node, answer): visit numbers inside a round follow the arrival order, so they are erased with it."""
    if erase_order:
        return tuple(sorted((o.node, repr(o.answer)) for o in r))
    return tuple((o.node, o.visit, repr(o.answer)) for o in r)


# ---------------------------------------------------------------------------------------------------------------
# Instances


@dataclass(frozen=True)
class Instance:
    """(framework version, workflow in canonical form, answers keyed by (node, visit), order choice).
    The order choice is the completion order of all occurrences, as (node, visit) keys; for a step-structured
    framework its restriction to each round is the round's arrival order."""
    version: str
    workflow: Workflow
    answers: tuple                # sorted ((node, visit), answer)
    order: tuple                  # ((node, visit), ...)

    @staticmethod
    def make(version: str, workflow: Workflow, answers: Mapping, order: Iterable) -> "Instance":
        """Builds an instance with the answers sorted by key, so that equal instances compare equal."""
        return Instance(version, workflow, tuple(sorted(answers.items(), key=lambda kv: (kv[0], repr(kv[1])))),
                        tuple(order))

    def answer_map(self) -> dict:
        """The answers as a dict {(node, visit): answer}."""
        return dict(self.answers)


@dataclass(frozen=True)
class Bounds:
    """The exploration bounds: B rounds or events, and optionally V occurrences per node."""
    rounds: int = 6               # B: rounds (GraphFlow steps) or events (CrewAI)
    visits: int | None = None     # V: occurrences per node
