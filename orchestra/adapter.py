"""The adapter interface A_F, and the choosers that drive an engine run.

An adapter builds a workflow in the framework's API, runs the real engine with stub agents whose answers and
completion order come from a Chooser, projects the engine's events to a Word, and reports the end state. It declares
the per-framework parts: validity rules, the answer alphabet, the order switch, declared restrictions, bounds as the
framework counts them, instrumentation points and the emitter template.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from .model import Bounds, Instance, Word, Workflow


class Chooser(ABC):
    """Supplies the free choices of one run: the answer of each new occurrence and which pending occurrence
    completes next."""

    @abstractmethod
    def answer(self, node: str, visit: int, alphabet: list) -> Any:
        """The answer of occurrence (node, visit), one of `alphabet`."""
        ...

    @abstractmethod
    def release(self, pending: list) -> tuple:
        """`pending`: (node, visit) keys waiting at their gates, in arrival order; returns the one to release."""


class PrefixChooser(Chooser):
    """Depth-first enumeration: decision i takes index prefix[i] (0 beyond the prefix); arities are recorded."""

    def __init__(self, prefix: list[int]):
        self.prefix, self.pos, self.arities = list(prefix), 0, []

    def _next(self, arity: int) -> int:
        i = self.prefix[self.pos] if self.pos < len(self.prefix) else 0
        self.pos += 1
        self.arities.append(arity)
        if i >= arity:
            raise ValueError("prefix out of range")
        return i

    def answer(self, node, visit, alphabet):
        """Takes the alphabet entry chosen by the next decision of the prefix."""
        return alphabet[self._next(len(alphabet))]

    def release(self, pending):
        """Releases the pending occurrence chosen by the next decision of the prefix."""
        return pending[self._next(len(pending))]


class MissingChoice(BaseException):
    """A strict replay reached a choice the instance does not define. A BaseException, so that engines (and adapters)
    that catch Exception around agent code cannot swallow it."""


class InstanceChooser(Chooser):
    """Replays an instance: answers by (node, visit), releases in the instance's order. Strict (the default): a
    choice the instance does not define, or an answer outside the alphabet, raises MissingChoice (the replay is a
    tool error). Not strict (the minimiser's candidates only): such choices take the first option and are counted
    in `defaulted`; the candidate's instance is then the one actually used."""

    def __init__(self, instance: Instance, strict: bool = True):
        self.answers = instance.answer_map()
        self.rank = {k: i for i, k in enumerate(instance.order)}
        self.strict = strict
        self.defaulted = 0

    def _default(self, what):
        if self.strict:
            raise MissingChoice(what)
        self.defaulted += 1

    def answer(self, node, visit, alphabet):
        """The instance's answer of (node, visit); a missing or invalid answer is a MissingChoice when strict."""
        a = self.answers.get((node, visit), MissingChoice)
        if a is MissingChoice or a not in alphabet:
            self._default(f"answer of {node}#{visit}")
            return alphabet[0]
        return a

    def release(self, pending):
        """Releases the pending occurrence that comes first in the instance's order."""
        ranked = [p for p in pending if p in self.rank]
        if not ranked:
            self._default(f"release among {pending}")
            return pending[0]
        return min(ranked, key=self.rank.__getitem__)


@dataclass
class EngineRun:
    """The result of one engine run as the adapter reports it: the projected word, the choices actually used,
    and whether the engine honoured the forced order."""
    word: Word
    answers: dict                 # (node, visit) -> answer, as used
    order: list                   # (node, visit) in completion order
    forcing_ok: bool = True       # the observed order equals the chosen one
    detail: str = ""
    arities: list = field(default_factory=list)
    spec_runs: dict | None = None  # filled when the worker also ran the family R on this run's instance
    inconclusive: str = ""        # set when the adapter cannot project this run faithfully (the instance is then a
                                  # tool error, with this reason)

    def instance(self, version: str, workflow: Workflow) -> Instance:
        """The instance this run realised: the answers and the completion order it actually used."""
        return Instance.make(version, workflow, self.answers, self.order)


class Adapter(ABC):
    """The per-framework adapter A_F (README Section 2.2). A subclass sets the class attributes below and
    implements validity, alphabet and run; diagnose is optional."""
    framework: str = ""
    version: str = ""
    erase_order: bool = False     # rounds compared as multisets (True) or sequences (False)
    restrictions: tuple = ()      # declared restrictions of W, reported with every count
    instrumentation: tuple = ()   # the instrumentation points, as text
    template: str = "graphflow"   # emitter template
    late_starts: bool = False     # the engine may start a triggered occurrence after later events: at a cut by the
                                  # bound, an occurrence the engine has not started yet is no evidence of a divergence

    @abstractmethod
    def validity(self, w: Workflow) -> str | None:
        """None if the workflow is in the fragment and accepted by the engine, else the reason."""

    @abstractmethod
    def alphabet(self, w: Workflow, node: str) -> list:
        """The answers a node can give: representatives of its realizable truth vectors, or its labels."""

    @abstractmethod
    def run(self, w: Workflow, chooser: Chooser, bounds: Bounds) -> EngineRun:
        """Runs the engine once. Called inside a worker process (runner.run_isolated).
        Contract: an exception raised by the engine is caught by the adapter and comes back as the end state
        End("crash", detail=...) with the word observed so far; only failures of the adapter or of the worker
        itself (and MissingChoice from a strict replay) propagate. The adapter cuts the run with End("bound")
        before an occurrence that would exceed the visit bound (over_visit_bound) or the round/event bound."""

    def diagnose(self, w: Workflow, word: Word) -> dict:
        """Diagnostics reported next to the outcome (e.g. diagnostics.o_drop for step-structured engines)."""
        return {}

    @staticmethod
    def over_visit_bound(visit: int, bounds: Bounds) -> bool:
        """Adapters cut a run (end state "bound") before an occurrence that would be visit V+1 of its node."""
        return bounds.visits is not None and visit > bounds.visits

    def scope(self) -> str:
        """The adapter's part of a scope line: framework, version and declared restrictions."""
        return f"{self.framework} {self.version}; restrictions: {', '.join(self.restrictions) or 'none'}"
