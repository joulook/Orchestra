"""Diagnostics computed from an engine word, reported next to the outcomes, not outcomes themselves.

O-drop (docs/model.md Section 4a): an edge taken by an occurrence (its condition holds on that occurrence's own answer) whose
target never runs in a later round before the run ends as complete. Counted per taken edge. Defined for
step-structured words (rounds caused by steps)."""
from __future__ import annotations

from .model import Word, Workflow, holds


def o_drop(w: Workflow, word: Word) -> int:
    """The number of taken edges whose target never runs in a later round of a run that ends complete (0 for runs
    that do not end complete)."""
    if word.end.kind != "complete":
        return 0
    rounds = word.rounds()
    drops = 0
    for k, r in enumerate(rounds):
        # the nodes that still run after round k; an edge taken in round k to any other node is dropped
        later = {o.node for rr in rounds[k + 1:] for o in rr}
        for o in r:
            for e in w.outgoing(o.node):
                if holds(e.cond, o.answer) and e.dst not in later:
                    drops += 1
    return drops
