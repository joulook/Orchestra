"""Outcome tables and reports, each with its scope lines (framework, version, bounds, space, alphabet, readings,
restrictions). Every count is reported with its scope."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from .classify import OUTCOMES, SENSITIVE


@dataclass
class Scope:
    """The scope of a count: framework and version, bounds, space, alphabet, readings, order switch, declared
    restrictions and the workers' hash seed (README Section 5: every count is stated with its scope)."""
    framework: str
    version: str
    bounds: str
    space: str
    alphabet: str
    readings: list
    restrictions: tuple = ()
    erase_order: bool = False
    hash_seed: str = ""

    def __post_init__(self):
        # by default the scope records the seed the workers actually run with
        if not self.hash_seed:
            from . import runner
            self.hash_seed = runner.HASH_SEED

    def lines(self) -> list[str]:
        """The scope as report lines."""
        return [f"framework: {self.framework} {self.version}",
                f"bounds: {self.bounds}",
                f"space: {self.space}",
                f"alphabet: {self.alphabet}",
                f"readings ({len(self.readings)}): {', '.join(self.readings)}",
                f"order inside rounds: {'erased (multisets)' if self.erase_order else 'kept (sequences)'}",
                f"restrictions: {', '.join(self.restrictions) or 'none'}",
                f"worker hash seed: PYTHONHASHSEED={self.hash_seed}"]


@dataclass
class Table:
    """An outcome table for one scope: instances per (outcome, class), workflows, rejections, truncations,
    worker failures, rule coverage per reading and summed diagnostics."""
    scope: Scope
    outcomes: Counter = field(default_factory=Counter)       # (kind, cls) -> instances
    workflows_sensitive: set = field(default_factory=set)
    workflows: set = field(default_factory=set)
    rejected_workflows: Counter = field(default_factory=Counter)
    truncated: int = 0
    worker_failures: int = 0
    coverage: dict = field(default_factory=dict)       # reading -> Counter of rule firings
    diagnostics: Counter = field(default_factory=Counter)  # summed adapter diagnostics (e.g. o_drop)
    rejected_ids: list = field(default_factory=list)   # (workflow identity, reason)

    def add_checked(self, workflow_id, checked) -> None:
        """Adds an instance with its coverage (rule firings per reading) and diagnostics."""
        self.add(workflow_id, checked.outcome)
        for r, run in (checked.spec_runs or {}).items():
            self.coverage.setdefault(str(r), Counter()).update(run.coverage())
        for k, v in (checked.diagnostics or {}).items():
            self.diagnostics[k] += v

    def add(self, workflow_id, outcome) -> None:
        """Adds one instance of a workflow with its outcome."""
        self.workflows.add(workflow_id)
        self.outcomes[(outcome.kind, outcome.cls or "")] += 1
        if outcome.kind == SENSITIVE:
            self.workflows_sensitive.add(workflow_id)

    def reject(self, reason: str, workflow_id=None) -> None:
        """Records a workflow rejected by the validity rules, with the reason."""
        self.rejected_workflows[reason] += 1
        if workflow_id is not None:
            self.rejected_ids.append((workflow_id, reason))

    def accepted_instances(self) -> int:
        """The number of instances of accepted workflows."""
        return sum(v for (k, _), v in self.outcomes.items() if k not in ("rejected",))

    def silence_rate(self) -> tuple:
        """The documentation-silence rate (README Section 2.4): interpretation-sensitive instances among accepted
        instances, and workflows with such an instance among all workflows. Returns (per instance, per workflow)."""
        acc = self.accepted_instances()
        sens = sum(v for (k, _), v in self.outcomes.items() if k == SENSITIVE)
        per_inst = sens / acc if acc else 0.0
        per_wf = len(self.workflows_sensitive) / len(self.workflows) if self.workflows else 0.0
        return per_inst, per_wf

    def markdown(self) -> str:
        """The table as Markdown, preceded by its scope lines and followed by totals, the silence rate,
        diagnostics and the rules fired."""
        out = ["Scope:"] + [f"- {l}" for l in self.scope.lines()] + ["", "| outcome | class | instances |",
                                                                      "|---|---|---|"]
        # rows in the order of OUTCOMES (kinds not listed there last), then by class
        order = {k: i for i, k in enumerate(OUTCOMES)}
        for (k, c), v in sorted(self.outcomes.items(), key=lambda kv: (order.get(kv[0][0], 99), kv[0][1])):
            out.append(f"| {k} | {c} | {v} |")
        for reason, v in sorted(self.rejected_workflows.items()):
            out.append(f"| rejected (workflows) | {reason} | {v} |")
        pi, pw = self.silence_rate()
        out += ["", f"accepted instances: {self.accepted_instances()}; workflows: {len(self.workflows)}; "
                    f"explorations truncated: {self.truncated}; worker failures: {self.worker_failures}",
                f"documentation-silence rate: {pi:.4f} per instance (each order choice its own instance), "
                f"{pw:.4f} per workflow"]
        if self.diagnostics:
            out.append("diagnostics: " + ", ".join(f"{k} {v}" for k, v in sorted(self.diagnostics.items())))
        if self.coverage:
            fired = sorted(set().union(*(set(c) for c in self.coverage.values())))
            out.append(f"rules fired (any reading): {', '.join(fired)}")
        return "\n".join(out)

    def tsv(self) -> str:
        """The outcome counts as tab-separated values, one row per (outcome, class)."""
        head = "framework\tversion\tbounds\toutcome\tclass\tinstances"
        rows = [f"{self.scope.framework}\t{self.scope.version}\t{self.scope.bounds}\t{k}\t{c}\t{v}"
                for (k, c), v in sorted(self.outcomes.items())]
        return "\n".join([head] + rows)


def instance_report(checked, family=None) -> str:
    """A plain-text report of one checked instance: outcome, workflow, engine word, allowing readings and, per
    reading of R*, the violated predicate with its deciding rules (and their citations when `family` is given)."""
    o = checked.outcome
    lines = [f"outcome: {o.short()}", f"workflow: {checked.instance.workflow}" if checked.instance else "",
             f"engine word: {checked.word}"]
    if o.allowed:
        lines.append(f"allowed by: {', '.join(o.allowed)}")
    for a in o.attributions:
        lines.append(f"- {a.reading}: {a.violation}; status {a.status}; deciding rules "
                     f"{', '.join(f'{r} ({s})' for r, s in a.rules) or 'none'}"
                     + (f"; silent rules without effect: {', '.join(a.dropped)}" if a.dropped else ""))
        if family is not None:
            for r, _ in a.rules:
                lines.append(f"  {r}: {family.rules[r].citation}")
    if o.detail:
        lines.append(f"detail: {o.detail}")
    return "\n".join(l for l in lines if l)
