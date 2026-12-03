"""Classifier: the outcome of one instance (docs/model.md §4, README §2.4).

Outcomes: conforms, interpretation-sensitive, diverges, diverges (resolution), unresolved; rejected, bound exhausted,
tool error, spec defect. Divergence classes: early stop, extra run, missing run, order of rounds, crash.

Attribution. For a reading r that does not allow the engine's word w: its first difference d_r and violated
predicate (compare.violated). Its deciding rules D_r are the rules of r's trace for the violated node at round k
(or the END decision, with the rules that fixed the readiness behind it: every node's activation rules when the
reading completes, the ready nodes' when it is cut by the bound). Counterfactual test for the silent rules of D_r (dimensions S): a silent rule s counts unless
every reading r' that differs from r only in dimensions of S, and in s's dimension, agrees with r on every round
before k and computes the same value of the predicate (the count of the node in round k, or the end state and the
cancelled set at END). Variation is joint over S, so two silent rules that matter only together both count; a
neighbour that already differs before round k cannot show that s is idle, so s counts (conservative); a silent rule
whose dimension has a single value in R has no neighbour and counts as well. Status of r:
documented if every counted rule is documented; resolution if a resolution counts and no silent rule does; silent
otherwise. Over R* (the readings whose first difference is latest): diverges if all documented; diverges
(resolution) if all documented or resolution and at least one resolution; otherwise unresolved.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .compare import END, allows, first_difference, position_key, violated
from .model import Word
from .spec import DOCUMENTED, RESOLUTION, SILENT, Reading, SpecFamily, SpecRun

CONFORMS = "conforms"
SENSITIVE = "interpretation-sensitive"
DIVERGES = "diverges"
DIVERGES_RES = "diverges (resolution)"
UNRESOLVED = "unresolved"
REJECTED = "rejected"
BOUND = "bound exhausted"
TOOL_ERROR = "tool error"
SPEC_DEFECT = "spec defect"
OUTCOMES = (CONFORMS, SENSITIVE, DIVERGES, DIVERGES_RES, UNRESOLVED, REJECTED, BOUND, TOOL_ERROR, SPEC_DEFECT)

EARLY_STOP, EXTRA_RUN, MISSING_RUN, ORDER, CRASH = "early stop", "extra run", "missing run", "order of rounds", "crash"


@dataclass
class Attribution:
    """The attribution of a divergence under one reading of R*: the violated predicate, the deciding rules that
    count (with their status), the silent rules shown idle by the counterfactual test, and the reading's status."""
    reading: str
    violation: str
    status: str
    rules: tuple                  # (rule id, status) counted in D_r
    dropped: tuple = ()           # silent rules of the trace shown idle by the counterfactual test
    violation_kind: str = ""
    node: str | None = None


@dataclass
class Outcome:
    """The outcome of one instance: its kind, the readings that allow the word, the divergence class and the
    attributions over R*."""
    kind: str
    allowed: tuple = ()           # reading names that allow the word
    cls: str | None = None        # divergence class (for diverges, diverges (resolution), unresolved)
    attributions: tuple = ()      # for R*
    detail: str = ""

    def short(self) -> str:
        """The kind, followed by the class when there is one."""
        return self.kind + (f" / {self.cls}" if self.cls else "")


def _joint_neighbours(family: SpecFamily, r: Reading, dims: set, dim: str) -> list:
    """Readings differing from r only in dimensions of `dims`, and in `dim`."""
    import itertools
    ds = sorted(dims)
    out = []
    for vals in itertools.product(*(family.dimensions[d] for d in ds)):
        r2 = r
        for d, v in zip(ds, vals):
            r2 = r2.with_choice(d, v)
        if r2.get(dim) != r.get(dim):
            out.append(r2)
    return out


def _agrees_before(a, b, k) -> bool:
    """Whether words a and b have equal events before index k (at END: on all events)."""
    if k == "END":
        k = max(len(a.events), len(b.events))
    return all(i < len(a.events) and i < len(b.events) and a.events[i] == b.events[i] for i in range(k)) or k == 0


def _deciding(family: SpecFamily, r: Reading, run: SpecRun, v, runs: dict):
    """The deciding rules D_r of reading r for violation v (module docstring): returns (counted rules with their
    status, silent rules shown idle, status of r)."""
    if v.kind == "end":
        dec = run.trace[-1].get("END") if run.trace else None
    elif v.kind == "count":
        dec = run.trace[v.k].get(v.node) if v.k < len(run.trace) else None
    else:
        dec = None
    # at END the rules that fixed readiness (basis) are deciding rules too; dict.fromkeys keeps the order, drops repeats
    rules = tuple(dict.fromkeys((dec.rules + dec.basis) if dec else ()))
    counted, dropped = [], []
    silent_dims = {family.rules[x].dimension for x in rules if family.rules[x].status == SILENT}
    for rid in rules:
        rule = family.rules[rid]
        if rule.status != SILENT:
            counted.append((rid, rule.status))
            continue
        # counterfactual test: the silent rule counts unless every joint neighbour agrees before round k and computes
        # the same value of the violated predicate; a choice that R does not vary (no neighbour) cannot be shown idle
        neighbours = _joint_neighbours(family, r, silent_dims, rule.dimension)
        active = not neighbours
        for r2 in neighbours:
            other = runs.get(r2)
            if other is None or other.error or not _agrees_before(other.word, run.word, v.k):
                active = True  # cannot show that the rule is idle
                break
            if v.kind == "count":
                if other.word.count(v.node, v.k) != run.word.count(v.node, v.k):
                    active = True
                    break
            else:
                if other.word.end != run.word.end or other.word.cancelled != run.word.cancelled:
                    active = True
                    break
        (counted if active else dropped).append((rid, SILENT) if active else rid)
    if not counted and not dropped:
        status = SILENT  # no rule recorded: the trace does not support an obligation
    elif any(s == SILENT for _, s in counted):
        status = SILENT
    elif any(s == RESOLUTION for _, s in counted):
        status = RESOLUTION
    else:
        status = DOCUMENTED
    if not counted:
        status = SILENT
    return tuple(counted), tuple(dropped), status


def divergence_class(engine: Word, spec: Word, v) -> str:
    """The divergence class of the engine word against one reading's word, from the violated predicate v. An
    engine crash is a crash and an order difference an order of rounds. A difference in the end state is an early
    stop when the engine completes, an extra run when the engine is cut by the bound where the reading completes,
    otherwise a missing run; a count difference is an extra run when the engine runs the node more often, an early
    stop when the engine completes in that round while the reading goes on, otherwise a missing run."""
    if engine.end.kind == "crash":
        return CRASH
    if v.kind in ("order-only", "event-order"):
        return ORDER
    if v.kind == "end":
        if engine.end.kind == "complete":
            return EARLY_STOP
        if engine.end.kind == "bound" and spec.end.kind == "complete":
            return EXTRA_RUN  # the engine still had a node ready where the reading had none
        return MISSING_RUN
    if v.engine_count > v.spec_count:
        return EXTRA_RUN
    if v.k >= len(engine.events) - 1 and engine.end.kind == "complete" and len(spec.events) > len(engine.events):
        return EARLY_STOP
    return MISSING_RUN


def classify(engine: Word, family: SpecFamily, runs: dict, erase_order: bool) -> Outcome:
    """`runs`: reading -> SpecRun for every reading of the family on this instance."""
    bad = [str(r) for r, x in runs.items() if x.error]
    if bad:
        return Outcome(SPEC_DEFECT, detail="interpreter failed: " + "; ".join(
            f"{r}: {runs_r.error}" for r, runs_r in runs.items() if runs_r.error))
    ok = {r: x for r, x in runs.items() if not x.undefined_answer}
    allowed = tuple(sorted(str(r) for r, x in ok.items() if allows(x.word, engine, erase_order)))
    if engine.end.kind == "bound" and len(allowed) == len(runs):
        return Outcome(BOUND, allowed)
    if len(allowed) == len(runs):
        return Outcome(CONFORMS, allowed)
    if allowed:
        return Outcome(SENSITIVE, allowed)
    # no reading allows w: attribute the divergence over R*, the readings whose first difference comes latest
    diffs = {}
    for r, x in runs.items():
        if x.undefined_answer and not x.word.events:
            continue  # no trace at all to attribute
        d = first_difference(engine, x.word, erase_order)
        diffs[r] = d
    if not diffs:
        return Outcome(UNRESOLVED, detail="every reading reached an occurrence the instance does not define")
    latest = max(diffs.values(), key=position_key)
    rstar = sorted((r for r, d in diffs.items() if d == latest), key=str)
    if latest != END and all(runs[r].word.end.kind == "bound" and latest >= len(runs[r].word.events) for r in rstar):
        # the readings that agree longest were cut by their bound where the engine goes on: what the engine does next
        # lies beyond the bound for them, so it is no evidence either way
        return Outcome(BOUND, (), detail="readings cut by the bound where the engine continues")
    atts, statuses, classes, preds = [], [], [], set()
    for r in rstar:
        v = violated(engine, runs[r].word, latest, erase_order)
        # where the order or the answers are forced, a difference in them means the forcing failed: a tool error
        if v.kind == "order-only" and not erase_order:
            return Outcome(TOOL_ERROR, detail=f"order-only difference at round {latest} under {r}: forced order "
                                              f"not honoured")
        if v.kind == "answer mismatch":
            return Outcome(TOOL_ERROR, detail=f"answer mismatch at round {latest} under {r}: forced answers not "
                                              f"honoured")
        preds.add((v.kind, v.node))
        counted, dropped, st = _deciding(family, r, runs[r], v, runs)
        atts.append(Attribution(str(r), v.describe(), st, counted, dropped, v.kind, v.node))
        statuses.append(st)
        classes.append(divergence_class(engine, runs[r].word, v))
    cls = classes[0]
    if all(s == DOCUMENTED for s in statuses):
        kind = DIVERGES
    elif all(s in (DOCUMENTED, RESOLUTION) for s in statuses):
        kind = DIVERGES_RES
    else:
        kind = UNRESOLVED
    if kind != UNRESOLVED and len(preds) > 1:
        kind = UNRESOLVED  # the latest readings disagree on which predicate is violated
    return Outcome(kind, (), cls, tuple(atts))
