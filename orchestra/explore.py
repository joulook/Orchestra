"""Exploration of one workflow (every answer per occurrence and every completion order, depth first, no pruning),
the check of one engine run against the family R, and the replay of one instance.

Isolation: engine runs, replays and the specification interpreters each run in a worker process with a timeout
(runner.run_isolated); the classifier, a pure function of their results, runs in the parent. `isolate=False` runs
everything inline (tests and debugging only).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

from .adapter import Adapter, EngineRun, InstanceChooser, MissingChoice, PrefixChooser
from .classify import SPEC_DEFECT, TOOL_ERROR, Outcome, classify
from .model import Bounds, Instance, Workflow
from .runner import OK, run_inline, run_isolated
from .spec import SpecFamily


def _run_prefix(adapter: Adapter, w: Workflow, prefix: list, bounds: Bounds) -> EngineRun:
    """One engine run driven by a PrefixChooser; records the arity of every choice for the depth-first search."""
    ch = PrefixChooser(prefix)
    r = adapter.run(w, ch, bounds)
    r.arities = ch.arities
    return r


def _run_instance(adapter: Adapter, w: Workflow, instance: Instance, bounds: Bounds, strict: bool):
    """One engine run replaying an instance; returns (run, defaulted choices) or (None, reason)."""
    ch = InstanceChooser(instance, strict=strict)
    try:
        r = adapter.run(w, ch, bounds)
    except MissingChoice as e:
        return None, f"missing choice: {e}"
    return r, ch.defaulted


def _spec_runs(family: SpecFamily, inst: Instance, bounds: Bounds):
    """Every reading of the family on the instance (a module-level function, so that workers can pickle it)."""
    return family.run_all(inst, bounds)


def _run_prefix_with_spec(adapter: Adapter, w: Workflow, prefix: list, bounds: Bounds, family: SpecFamily):
    """Engine run and, in the same worker after it, the family R on the run's instance."""
    r = _run_prefix(adapter, w, prefix, bounds)
    r.spec_runs = family.run_all(r.instance(adapter.version, w), bounds)
    return r


@dataclass
class Checked:
    """An instance with its engine word, its outcome, and what the check recorded on the way: defaulted
    choices, adapter diagnostics and the readings' runs."""
    instance: Instance | None
    word: object
    outcome: Outcome
    defaulted: int = 0            # choices a non-strict replay had to default
    diagnostics: dict = None      # adapter diagnostics (e.g. O-drop)
    spec_runs: dict = None        # reading -> SpecRun (coverage, reading states)


def explore(adapter: Adapter, w: Workflow, bounds: Bounds, cap: int = 20000, isolate: bool = True,
            timeout: float = 60.0, family: SpecFamily | None = None) -> Iterator[tuple[EngineRun | None, str]]:
    """Yields (engine run, status) for every path of choices; status is ok, timeout, crash or 'truncated' (a final
    marker when the cap is reached). With `family`, the worker also runs R on each run's instance (EngineRun.spec_runs),
    so that engine and specification share one worker process and its timeout."""
    prefix, n, expected = [], 0, []
    fn = _run_prefix if family is None else _run_prefix_with_spec
    extra = () if family is None else (family,)
    runner = (lambda *a: run_isolated(fn, *a, *extra, timeout=timeout)) if isolate else \
        (lambda *a: run_inline(fn, *a, *extra))
    while True:
        res = runner(adapter, w, prefix, bounds)
        n += 1
        if res.status != OK:
            yield None, res.status + ": " + res.error[-300:]
            return  # the choices of a failed run are unknown: stop this workflow
        run = res.value
        ar = run.arities
        # replaying a prefix must offer the same choices as the run it was taken from
        if ar[: len(expected)] != expected:
            yield None, (f"tool error: nondeterministic engine (choice arities {ar[:len(expected)]} after prefix "
                         f"{prefix}, expected {expected})")
            return
        yield run, OK
        # next path in depth-first order: extend the prefix to every decision of this run, drop trailing decisions
        # that took their last option, and advance the last remaining one
        pr = (prefix + [0] * len(ar))[: len(ar)]
        while pr and pr[-1] + 1 >= ar[len(pr) - 1]:
            pr.pop()
        if not pr:
            return
        expected = ar[: len(pr)]
        pr[-1] += 1
        prefix = pr
        if n >= cap:
            yield None, "truncated"
            return


def visit_bound_violation(word, bounds: Bounds) -> str | None:
    """A description of the first occurrence beyond the visit bound V, or None."""
    if bounds.visits is None:
        return None
    for e in word.events:
        for o in e.round:
            if o.visit > bounds.visits:
                return f"{o} exceeds the visit bound V={bounds.visits}"
    return None


def check_run(adapter: Adapter, family: SpecFamily, w: Workflow, run: EngineRun, bounds: Bounds,
              isolate: bool = True, timeout: float = 60.0) -> Checked:
    """Classifies one engine run: forcing and bounds are checked first (a failure is a tool error), then the
    family R runs on the run's instance (or its runs from the engine's worker are reused), the specification side's
    bounds are checked (a failure is a spec defect), and the classifier decides the outcome."""
    inst = run.instance(adapter.version, w)
    if not run.forcing_ok:
        return Checked(inst, run.word, Outcome(TOOL_ERROR, detail="forcing failed: " + run.detail))
    if getattr(run, "inconclusive", ""):
        return Checked(inst, run.word, Outcome(TOOL_ERROR, detail="projection inconclusive: " + run.inconclusive))
    why = visit_bound_violation(run.word, bounds) or (
        f"{len(run.word.events)} rounds/events exceed B={bounds.rounds}" if len(run.word.events) > bounds.rounds
        else None)
    if why:
        return Checked(inst, run.word, Outcome(TOOL_ERROR, detail="adapter did not enforce the bound: " + why))
    pre = getattr(run, "spec_runs", None)
    if pre is not None:
        from .runner import WorkerResult
        res = WorkerResult(OK, pre)
    else:
        res = run_isolated(_spec_runs, family, inst, bounds, timeout=timeout) if isolate else \
            run_inline(_spec_runs, family, inst, bounds)
    diag = adapter.diagnose(w, run.word)
    if res.status != OK:
        return Checked(inst, run.word, Outcome(SPEC_DEFECT, detail=f"specification {res.status}: {res.error[-300:]}"),
                       diagnostics=diag)
    for r, sr in res.value.items():  # the specification side must respect the bounds as the engine side does
        why = visit_bound_violation(sr.word, bounds) or (
            f"{len(sr.word.events)} rounds/events exceed B={bounds.rounds}" if len(sr.word.events) > bounds.rounds
            else None)
        if why:
            return Checked(inst, run.word, Outcome(SPEC_DEFECT, detail=f"reading {r} did not enforce the bound: "
                                                                       f"{why}"), diagnostics=diag)
    outcome = classify(run.word, family, res.value, adapter.erase_order)
    if (adapter.late_starts and run.word.end.kind == "bound" and outcome.cls == "missing run"
            and outcome.kind in ("diverges", "diverges (resolution)", "unresolved")):
        # the engine was cut before it started an occurrence the readings start earlier: not evidence
        outcome = Outcome("bound exhausted", (), detail="cut before a late start; was " + outcome.short())
    return Checked(inst, run.word, outcome, diagnostics=diag, spec_runs=res.value)


def replay(adapter: Adapter, family: SpecFamily, instance: Instance, bounds: Bounds, isolate: bool = True,
           timeout: float = 60.0, strict: bool = True) -> Checked:
    """Runs one instance afresh (in a new worker) and classifies it. Strict: a choice the instance does not define
    makes the replay a tool error. Not strict (minimiser candidates): defaults are taken and counted."""
    w = instance.workflow
    res = run_isolated(_run_instance, adapter, w, instance, bounds, strict, timeout=timeout) if isolate else \
        run_inline(_run_instance, adapter, w, instance, bounds, strict)
    if res.status != OK:
        return Checked(instance, None, Outcome(TOOL_ERROR, detail=f"{res.status}: {res.error[-300:]}"))
    run, extra = res.value
    if run is None:
        return Checked(instance, None, Outcome(TOOL_ERROR, detail=extra))
    c = check_run(adapter, family, w, run, bounds, isolate=isolate, timeout=timeout)
    c.defaulted = extra
    return c
