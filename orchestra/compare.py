"""Comparator: equality of words, first difference, and selection of the violated predicate.

Per-framework switch `erase_order`: rounds compared as sequences (False, GraphFlow) or as multisets (True, CrewAI).

First difference of a reading's word r from the engine's word w: the first event index k at which the events
differ (cause, or round under the switch); END if all events agree and the end states (kind, value) or the
cancelled sets differ. Violated predicate at k (docs/model.md §4): the two rounds are compared as multisets of
(node, visit) first. If they differ, the predicate is P(n, k) = "n occurs in round k so many times" for the node n
whose multiplicity differs, the smallest node name first, then the lowest visit among n's differing occurrences.
Multiplicities are compared on nodes, not on (node, visit): if every node occurs equally often and only the order or
the visit numbering differs, that is an order difference ("order-only"; a tool error where the order is forced, no
difference under erase_order, which erases visit numbers inside a round too), never a violated count. If the
(node, visit) multisets agree but the answers differ: "answer mismatch" (a tool error, since answers are forced by
the instance). If the rounds agree but the causes differ: the event order differs.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .model import Word, round_key

END = "END"


def events_equal(a, b, erase_order: bool) -> bool:
    """Whether two events have the same cause and the same round under the order switch."""
    return a.cause == b.cause and round_key(a.round, erase_order) == round_key(b.round, erase_order)


def allows(spec: Word, engine: Word, erase_order: bool) -> bool:
    """Whether a reading's word equals the engine's word: same events (under the switch), end state and
    cancelled set."""
    return (len(spec.events) == len(engine.events)
            and all(events_equal(a, b, erase_order) for a, b in zip(spec.events, engine.events))
            and spec.end == engine.end and spec.cancelled == engine.cancelled)


def first_difference(engine: Word, spec: Word, erase_order: bool):
    """Event index of the first difference, END, or None if the words are equal."""
    for k in range(max(len(engine.events), len(spec.events))):
        if k >= len(engine.events) or k >= len(spec.events):
            return k
        if not events_equal(engine.events[k], spec.events[k], erase_order):
            return k
    if engine.end != spec.end or engine.cancelled != spec.cancelled:
        return END
    return None


def position_key(d):
    """Orders first differences: event indices ascending, END last."""
    return (1, 0) if d == END else (0, d)


@dataclass(frozen=True)
class Violation:
    """The violated predicate at the first difference: its kind, the event index (or END), and for a count the
    node, the first differing visit and the two multiplicities; for END the two end states."""
    kind: str                     # count | order-only | event-order | end
    k: object                     # event index or END
    node: str | None = None
    visit: int | None = None
    engine_count: int | None = None
    spec_count: int | None = None
    engine_end: object = None
    spec_end: object = None

    def describe(self) -> str:
        """The predicate as text for reports."""
        if self.kind == "count":
            return (f"P({self.node}, {self.k}): {self.node} occurs {self.spec_count} times in round {self.k} by the "
                    f"reading, {self.engine_count} times in the engine (first differing visit {self.visit})")
        if self.kind == "end":
            return f"end state: reading {self.spec_end}, engine {self.engine_end}"
        return f"{self.kind} at round {self.k}"


def _keys(r):
    """The multiset of (node, visit) keys of a round."""
    return Counter((o.node, o.visit) for o in r)


def violated(engine: Word, spec: Word, k, erase_order: bool) -> Violation:
    """The violated predicate at first difference k between the engine's word and a reading's word (module
    docstring)."""
    if k == END:
        return Violation("end", END, engine_end=(engine.end.kind, engine.end.value, sorted(engine.cancelled)),
                         spec_end=(spec.end.kind, spec.end.value, sorted(spec.cancelled)))
    er = engine.events[k].round if k < len(engine.events) else ()
    sr = spec.events[k].round if k < len(spec.events) else ()
    ec, sc = _keys(er), _keys(sr)
    en = Counter(o.node for o in er)
    sn = Counter(o.node for o in sr)
    diff_nodes = sorted(n for n in set(en) | set(sn) if en[n] != sn[n])
    if diff_nodes:
        n = diff_nodes[0]
        visits = sorted(v for (m, v) in (ec - sc) + (sc - ec) if m == n)
        return Violation("count", k, n, visits[0] if visits else None, en[n], sn[n])
    if ec == sc and Counter((o.node, o.visit, repr(o.answer)) for o in er) != \
            Counter((o.node, o.visit, repr(o.answer)) for o in sr):
        return Violation("answer mismatch", k)
    if k < len(engine.events) and k < len(spec.events) and engine.events[k].cause != spec.events[k].cause:
        return Violation("event-order", k)
    return Violation("order-only", k)
