"""The specification interface S_F: a finite, nonempty family R of readings with cited rules and rule traces.

A family declares its rules (id, status, citation, and for silent rules or resolutions the dimension of R they
belong to), its dimensions (the choices where the documentation is silent; each value is one reading's choice) and
an interpreter. A reading is one combination of dimension values. Running a reading on an instance gives a SpecRun:
the word, and per event index k a Decision for every node: how often the node occurs in round k and which rule
instances fixed that count. Resolutions of contradictory documentation are fixed (not dimensions).
"""
from __future__ import annotations

import itertools
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from .model import Bounds, Instance, Word

DOCUMENTED, SILENT, RESOLUTION = "documented", "silent", "resolution"
STATUSES = (DOCUMENTED, SILENT, RESOLUTION)


@dataclass(frozen=True)
class Rule:
    """A rule of a specification: id, status (documented, silent or resolution), citation, and for a silent
    rule the dimension of R whose choice it is."""
    id: str
    status: str
    citation: str
    dimension: str | None = None  # the dimension of R a silent rule decides

    def __post_init__(self):
        if self.status not in STATUSES:
            raise ValueError(f"rule {self.id}: status {self.status}")
        if self.status == SILENT and not self.dimension:
            raise ValueError(f"silent rule {self.id} needs a dimension")


@dataclass(frozen=True)
class Reading:
    """One reading of a family: a choice of value for every dimension of R."""
    choices: tuple                # ((dimension, value), ...) sorted

    @property
    def name(self) -> str:
        """The reading's name, R(value, ...), with the values in the order of the sorted dimensions."""
        return "R(" + ", ".join(v for _, v in self.choices) + ")"

    def get(self, dim: str) -> str:
        """The reading's value for dimension `dim`."""
        return dict(self.choices)[dim]

    def with_choice(self, dim: str, value: str) -> "Reading":
        """The reading that differs from this one only in dimension `dim`, which takes `value`."""
        d = dict(self.choices)
        d[dim] = value
        return Reading(tuple(sorted(d.items())))

    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True)
class Decision:
    """How often a node occurs in one round under a reading, and the rule ids that fixed that count. At END the
    count records whether the run was cut by the bound."""
    count: int
    rules: tuple                  # rule ids that fixed the count
    basis: tuple = ()             # END only: the rules that fixed the readiness behind the end state (attribution;
                                  # not counted as rule firings in coverage)


@dataclass
class SpecRun:
    """The run of one reading on one instance: its word, its rule trace, and whether it failed or reached an
    occurrence the instance does not define."""
    word: Word
    trace: list                   # per event index: {node: Decision}; plus one entry for the end: {"END": Decision}
    error: str | None = None      # set when the interpreter failed (outcome: spec defect)
    undefined_answer: bool = False  # the reading reached an occurrence the instance does not define
    states: list = field(default_factory=list)  # optional: hashable reading state after each event (pruning keys)

    def state_at(self, k: int):
        """The reading's state after event k, for pruning keys over the engine/specification product (README Section 2.5);
        None if the interpreter does not record states."""
        return self.states[k] if 0 <= k < len(self.states) else None

    def coverage(self) -> dict:
        """Rule firings: how often each rule decided a node that occurs (count > 0), and each END decision."""
        out: dict = {}
        for dec in self.trace:
            for node, d in dec.items():
                if d.count > 0 or node == "END":
                    for rid in d.rules:
                        out[rid] = out.get(rid, 0) + 1
        return out


class SpecFamily(ABC):
    """The specification S_F of a framework: a finite, nonempty family R of readings (module docstring).
    Subclasses declare rules, dimensions and excluded candidate readings, and implement `interpret`."""
    framework: str = ""
    rules: Mapping[str, Rule] = {}
    dimensions: Mapping[str, tuple] = {}  # dimension -> admissible values (all obligation-consistent)
    excluded: Mapping[str, str] = {}      # candidate readings excluded, with the reason (contradicts documentation)

    def readings(self) -> list[Reading]:
        """All readings: the product of the dimensions' values (one reading without dimensions)."""
        dims = sorted(self.dimensions)
        if not dims:
            return [Reading(())]
        return [Reading(tuple(zip(dims, vals))) for vals in itertools.product(*(self.dimensions[d] for d in dims))]

    def neighbours(self, r: Reading, rule_id: str) -> list[Reading]:
        """Readings that differ from r only in the choice of the dimension that `rule_id` decides."""
        dim = self.rules[rule_id].dimension
        if dim is None or dim not in self.dimensions:
            return []
        return [r.with_choice(dim, v) for v in self.dimensions[dim] if v != r.get(dim)]

    @abstractmethod
    def interpret(self, reading: Reading, instance: Instance, bounds: Bounds) -> SpecRun:
        """Runs one reading on an instance within the bounds and returns its word and rule trace. Answers are taken
        from the instance by (node, visit) and the order inside rounds from the instance's order choice."""
        ...

    def run(self, reading: Reading, instance: Instance, bounds: Bounds) -> SpecRun:
        """Runs one reading, turning an undefined answer or an interpreter failure into a SpecRun that says so."""
        try:
            r = self.interpret(reading, instance, bounds)
            if r.word.end.kind == "undefined":
                r.undefined_answer = True
            return r
        except UndefinedAnswer:
            return SpecRun(Word((), _undefined_end()), [], undefined_answer=True)
        except Exception as e:  # noqa: BLE001
            return SpecRun(Word((), _undefined_end()), [], error=f"{type(e).__name__}: {e}")

    def run_all(self, instance: Instance, bounds: Bounds) -> dict:
        """Runs every reading of R on the instance: {reading: SpecRun}."""
        return {r: self.run(r, instance, bounds) for r in self.readings()}

    def check(self) -> None:
        """Static checks: R nonempty; every dimension decided by at least one silent rule; ids consistent."""
        if not self.readings():
            raise ValueError("R is empty")
        for d in self.dimensions:
            if not any(r.dimension == d for r in self.rules.values()):
                raise ValueError(f"dimension {d} is decided by no rule")
        for k, r in self.rules.items():
            if k != r.id:
                raise ValueError(f"rule key {k} != id {r.id}")


class UndefinedAnswer(Exception):
    """Raised by an interpreter that reaches an occurrence the instance assigns no answer to."""


def _undefined_end():
    """The end state of a reading that reached an undefined answer; it equals no engine end state."""
    from .model import End
    return End("undefined")


UNDEFINED = "<undefined>"


class Answers:
    """Answer lookup for interpreters. An occurrence the instance does not define gets the answer UNDEFINED and sets
    `undefined`; the interpreter then ends its word after the current round with End("undefined"), so the reading
    does not allow the engine's word (README 2.4) but keeps a trace up to that round for attribution."""

    def __init__(self, instance_answers: Mapping):
        self.map = dict(instance_answers)
        self.undefined = False

    def get(self, node: str, visit: int) -> Any:
        """The answer of (node, visit), or UNDEFINED (and the flag set) if the instance does not define it."""
        if (node, visit) in self.map:
            return self.map[(node, visit)]
        self.undefined = True
        return UNDEFINED


def answer_of(instance_answers: Mapping, node: str, visit: int) -> Any:
    """The answer of (node, visit); raises UndefinedAnswer if the instance does not define it."""
    try:
        return instance_answers[(node, visit)]
    except KeyError:
        raise UndefinedAnswer(f"{node}#{visit}") from None
