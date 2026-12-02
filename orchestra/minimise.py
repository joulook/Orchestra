"""Minimiser: a smallest instance per outcome class, each replayed independently.

Greedy reduction on (workflow, instance) preserving key_of(outcome) (kind, class, and per reading of R* the violated
predicate's kind and node and the documented rules attributed to it): remove a node (with its
edges), remove an edge, drop a condition, set a group rule to "all", merge an explicit group into the default group,
replace an answer by the node's first alphabet entry. A candidate is replayed with the instance's choices (choices it
no longer has default to the first option) in a fresh worker; it is kept if it is valid and reproduces the class.
The result is a local minimum for these steps, not a global one. It is replayed once more, independently and strictly (every choice from the instance), and is accepted
(replay_ok) only if the replay gives the same outcome, the same class and the same engine word.
"""
from __future__ import annotations

from dataclasses import dataclass

from .adapter import Adapter
from .explore import Checked, replay
from .model import ALL, Bounds, Edge, Instance, Workflow
from .spec import SpecFamily


def size(w: Workflow, inst: Instance) -> tuple:
    """The size that shrinking decreases: nodes, edges, conditions, rules, then occurrences."""
    return (len(w.nodes), len(w.edges), sum(e.cond is not None for e in w.edges), len(w.rules), len(inst.order))


def _candidates(w: Workflow, adapter: Adapter):
    """The one-step reductions of a workflow, each with a description."""
    for n in w.nodes:
        if len(w.nodes) <= 1:
            break
        nodes = [m for m in w.nodes if m != n]
        edges = [e for e in w.edges if n not in (e.src, e.dst)]
        if not edges:
            continue
        rules = [r for r in w.rules if r[0] != n]
        entry = [m for m in w.entry if m != n]
        yield f"remove node {n}", Workflow.make(nodes, edges, rules, entry, [x for x in w.labels if x[0] != n])
    for e in w.edges:
        if len(w.edges) > 1:
            rest = [x for x in w.edges if x != e]
            yield f"remove edge {e.src}->{e.dst}", Workflow.make(w.nodes, rest, w.rules, w.entry, w.labels)
    for e in w.edges:
        if e.cond is not None:
            rest = [x if x != e else Edge(e.src, e.dst, None, e.group) for x in w.edges]
            yield f"drop condition {e.src}->{e.dst}", Workflow.make(w.nodes, rest, w.rules, w.entry, w.labels)
    for r in w.rules:
        if r[2] != ALL:
            rules = [x if x != r else (r[0], r[1], ALL) for x in w.rules]
            yield f"rule {r[0]}/{r[1]} -> all", Workflow.make(w.nodes, w.edges, rules, w.entry, w.labels)
    for e in w.edges:
        if e.group is not None:
            rest = [x if x.group != e.group or x.dst != e.dst else Edge(x.src, x.dst, x.cond, None) for x in w.edges]
            rules = [x for x in w.rules if not (x[0] == e.dst and x[1] == e.group)]
            yield f"merge group {e.dst}/{e.group}", Workflow.make(w.nodes, rest, rules, w.entry, w.labels)


@dataclass
class Minimal:
    """A minimised instance with the steps that produced it and the result of its independent strict replay."""
    instance: Instance
    checked: Checked
    steps: list
    replay_outcome: str
    replay_ok: bool


def key_of(outcome) -> tuple:
    """What shrinking must preserve: outcome kind, class, and for every reading of R* the violated predicate's kind
    and node and the documented (or resolution) rules attributed to it."""
    atts = tuple(sorted((a.violation_kind, a.node, tuple(sorted(r for r, s in a.rules if s != "silent")))
                        for a in outcome.attributions))
    return (outcome.kind, outcome.cls, atts)


def minimise(adapter: Adapter, family: SpecFamily, checked: Checked, bounds: Bounds, isolate: bool = True,
             max_rounds: int = 200) -> Minimal:
    """Shrinks the instance of `checked` greedily (module docstring) and replays the result independently."""
    target = key_of(checked.outcome)
    cur, steps = checked, []
    for _ in range(max_rounds):
        improved = False
        w, inst = cur.instance.workflow, cur.instance
        options = list(_candidates(w, adapter))
        # answer simplifications
        for (key, a) in inst.answers:
            alpha = adapter.alphabet(w, key[0]) if key[0] in w.nodes else []
            if alpha and a != alpha[0]:
                ans = dict(inst.answers)
                ans[key] = alpha[0]
                options.append((f"answer {key} -> first", Instance.make(inst.version, w, ans, inst.order)))
        for what, cand in options:
            if isinstance(cand, Workflow):
                if adapter.validity(cand):
                    continue
                keep = {n for n in cand.nodes}
                ci = Instance.make(inst.version, cand, {k: v for k, v in inst.answers if k[0] in keep},
                                   [k for k in inst.order if k[0] in keep])
            else:
                ci = cand
            c = replay(adapter, family, ci, bounds, isolate=isolate, strict=False)
            if key_of(c.outcome) == target and size(c.instance.workflow, c.instance) <= size(w, inst):
                if size(c.instance.workflow, c.instance) == size(w, inst) and not what.startswith("answer"):
                    continue  # a structural step must make the instance smaller; an answer step may keep its size
                cur, improved = c, True
                steps.append(what)
                break
        if not improved:
            break
    # independent replay: strict (no choice may be missing), same outcome and class, and the same engine word
    again = replay(adapter, family, cur.instance, bounds, isolate=isolate, strict=True)
    ok = key_of(again.outcome) == target and again.word is not None and again.word == cur.word
    return Minimal(cur.instance, cur, steps, again.outcome.short(), ok)
