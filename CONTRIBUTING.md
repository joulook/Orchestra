# Contributing

This file says how a framework is added to Orchestra and how results are reported. The terms (workflow W, word,
instance, reading, family R, outcome) are defined in [docs/model.md](docs/model.md) and summarised in [docs/method.md](docs/method.md).

## Adding a framework

A framework F is added in four parts. The framework-independent core (`orchestra/*.py`) is not changed; if a part
of F cannot be expressed without changing it, that is a change to the model W, and it is recorded with its cause in
docs/model.md, Section 6.

**1. Contract** (`docs/contracts/<framework>.md`), written before any code, in the shape of
[docs/contracts/graphflow.md](docs/contracts/graphflow.md):

- Sources: every document with its URL, the version it describes and the date it was read. The specification
  rules cite these documents only; statements taken from the engine's source are marked (code), statements
  observed in runs are marked (run).
- Supported fragment, and a numbered rejection rule for every construct outside it.
- Condition language and answer alphabet: the finite condition language, and how a representative message is built
  and validated for each truth vector.
- Events, rounds and forced order: what an event and a round are, which engine events are projected, and how the
  adapter forces the completion order (gates) or shows that the engine's own order is deterministic.
- Specification: each rule with an id, its citation and its status (documented, silent, contradictory
  documentation with the resolution chosen); the family R of readings over the silent choices; the check that
  every reading satisfies every documented obligation, and the candidate readings excluded because they do not.
- Bounds as F counts them, and how the adapter enforces them.
- Pruning: a key over the engine's scheduling state, every reading's state, the visit counters and the remaining
  bounds, or "none".
- Order check: whether the continuation after a round depends on the order inside it, on the documentation
  examples and an enumerated space, with its bounds and result. The order inside a round is erased only if the
  check finds no dependence and no reading depends on it.
- Emitter template: a regression test in F's own test style.

**2. Specification** (`orchestra/frameworks/<framework>_spec.py`): a subclass of `orchestra.spec.SpecFamily` with
`rules` (one `Rule` per contract rule, with its citation and status; a silent rule names its dimension),
`dimensions` (the values of each silent choice), `excluded` (the candidate readings excluded, with the reason) and
`interpret`, which runs one reading on one instance and returns a `SpecRun` with the word and, per event and node,
a `Decision` naming the rules that fixed the count. The END entry of the trace names the rules of the end state
and, in `basis`, the rules that fixed readiness behind it. Answers are looked up by (node, visit) with
`orchestra.spec.Answers`; the order inside a round is the instance's order choice. `SpecFamily.check()` must pass.

**3. Adapter** (`orchestra/frameworks/<framework>.py`): a subclass of `orchestra.adapter.Adapter` with `framework`,
`version`, `erase_order` (rounds compared as multisets or as sequences), `restrictions`, `instrumentation` and
`template`, and the methods `validity` (None, or the rejection rule or engine error), `alphabet` and `run`. `run`
builds the workflow with F's API, runs the installed engine once with stub agents driven by the `Chooser`,
projects the engine's events to a `Word`, and returns an `EngineRun`. An exception of the engine becomes the end
state `crash`; the run is cut with the end state `bound` before an occurrence beyond the bounds; a strict replay's
`MissingChoice` propagates. The framework is imported inside `run` and `validity`, so the package keeps no
dependency on it. `orchestra.stub` provides answer books, gates and the loop-quiescence check for asyncio engines.

**4. Tests** (`tests/`): the specification on the documentation examples and on the issue graphs the contract
cites; the framework-free parts of the adapter; and one test on the installed engine, skipped when F is not
installed (`unittest.skipUnless`). The suite must pass with and without F installed.

The sizes of the specification and the adapter, against the size of the core, are how generality is measured;
report them with the first results of F.

## Reporting a run

Every count is stated with its scope. A scope line names:

- the framework, the engine version, and the build when it is not a release (commit or patch, and the md5 of the
  engine file that decides scheduling);
- the space of workflows and its size, and the workflows rejected, split by rule (documented or not);
- the bounds (B rounds or events, V visits, or "V unset") and the run cap per workflow, with the number of
  explorations that reached it;
- the answers (the validated alphabet) and the orders: all completion orders, or the restriction used (for example
  the engine's list order), stated as a restriction;
- pruning (the key, or "no pruning");
- the readings: the family R with its contract section and the number of readings;
- the declared restrictions of W (for example "W: synchronous steps");
- the worker hash seed (`PYTHONHASHSEED`), the number of workers, worker failures, and the hosts anonymised;
- for files merged from parts or with re-explored records: the parts, and the commits at which the records were
  classified.

An example, from studies/graphflow/results/TABLES.md:

    Scope: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h1, 16 workers;
    DiGraph md5 c56148b2); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated
    alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous
    steps; PYTHONHASHSEED=0.

A difference is called a divergence only when the outcome is *diverges*: no reading allows the engine's word and the
deciding rules are documented and cited. *Diverges (resolution)* and *unresolved* are reported separately and are
not findings about the engine ([docs/method.md](docs/method.md), "Outcomes").

## Code

Python 3.13, standard library only in `orchestra/`. Lines up to 120 characters. Every public module, class and
function has a docstring; comments say what a block does and why, not how it came about. Workers must stay
picklable (module-level functions and classes). No model is ever called, and nothing in the package or the tests
uses the network. Run `python -m unittest discover -s tests -t .` before every commit.

## Repository layout

| path | content |
|---|---|
| `orchestra/` | the framework-independent tool |
| `orchestra/frameworks/` | adapters and specifications, one pair per framework (GraphFlow) |
| `docs/model.md` | the workflow and word model W, the outcomes, and the reason for each part |
| `docs/contracts/` | one contract per framework: sources, fragment, alphabet, rounds, cited rules, readings, bounds, order check |
| `docs/related-work.md` | related work: bug studies of agent frameworks, specification-based analyses of agent protocols |
| `studies/graphflow/` | campaign driver, spaces, merge and replacement of records, analysis, minimal cases |
| `studies/graphflow/patches/` | the engine fixes C1-C3 as diffs of AutoGen 0.7.5 |
| `studies/graphflow/results/` | TABLES.md, MANIFEST.md, and the minimal cases with their emitted tests |
| `smoke/` | the code of the contracts' smoke runs and order checks; not part of the package |
| `tests/` | unit tests of the core and of the GraphFlow specification, with fixtures and a toy engine |

