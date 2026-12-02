# Orchestra

Orchestra tests orchestration engines of multi-agent LLM frameworks against their own documentation. It runs the
real engine on small workflows with stub agents whose answers are chosen by the tool (no model is ever called),
runs an executable reading of the documented rules on the same inputs, and compares what the two do.

Version 0.1.0. This repository holds the contracts (what is tested, against which documented rules, and how), the
framework-independent core of the tool (`orchestra/`, Section 4), the GraphFlow adapter and specification
(`orchestra/frameworks/`), the scripts and results of the GraphFlow study (`studies/graphflow/`, Section 6), and the
smoke code with which the contracts' order checks were run (`smoke/`). CrewAI Flow and LangGraph have contracts but
no adapter yet.

## Installation

Orchestra needs Python 3.13 (it is tested with 3.13.5; the CrewAI loop-quiescence check reads private asyncio
attributes of CPython 3.13) and has no dependencies of its own.

    git clone https://github.com/joulook/Orchestra.git
    cd Orchestra
    python3.13 -m venv .venv
    . .venv/bin/activate
    pip install .

To test AutoGen GraphFlow, install the engine version under test into the same environment. The study used:

    pip install autogen-agentchat==0.7.5 autogen-ext==0.7.5 pytest pytest-asyncio

`autogen-ext` provides the replay model client of the emitted regression tests, and `pytest` with `pytest-asyncio`
runs them; the tool itself only imports `autogen_agentchat`.

## Quick start

All commands are run from the repository root unless stated otherwise. Engine runs can be started inside a network
namespace without network (`unshare -rn <command>`); the tool also blocks network access and the start of other
programs in its worker processes (Section 5).

**Unit tests.**

    python -m unittest discover -s tests -t .

88 tests. Without `autogen-agentchat`, the test of the adapter on the installed engine is skipped; the two tests of
`tests/test_study_results.py` are skipped unless `ORCHESTRA_GRAPHFLOW_OUTPUTS` names the directory of the stored
study outputs (Section 6).

**One documentation example, end to end.** The user guide's conditional loop (`generator` -> `reviewer`, back to
`generator` unless the reviewer's message contains `APPROVE`, on to `summary` if it does), explored over every
answer within B = 6 steps on the installed GraphFlow and checked against the 24 readings of the GraphFlow
specification:

    cd studies/graphflow
    printf 'ug_loop_summary\n' > /tmp/ids.txt
    PYTHONHASHSEED=0 python run.py 075 docs 6 20000 /tmp/docs.jsonl 4 --ids=/tmp/ids.txt
    python -c "import json; r = json.loads(open('/tmp/docs.jsonl').readlines()[1]); [print(i['word'], '->', i['k']) for i in r['instances']]"

The output file holds a header line with the scope and one record for the workflow. On autogen-agentchat 0.7.5 the
exploration has 4 runs: the two in which the reviewer approves at its first or second visit complete and conform;
the two in which it approves at its third visit or never are cut by the bound and are reported as bound exhausted.

**One documented divergence.** The minimal instances of the study's divergence classes found on 0.7.5, each
minimised, replayed in a fresh worker and emitted as a regression test (about 15 seconds):

    cd studies/graphflow
    mkdir -p /tmp/minimal
    PYTHONHASHSEED=0 python minimal_cases.py find 075 /tmp/minimal
    PYTHONHASHSEED=0 python replay_one.py /tmp/minimal/gf6_explicit_groups.pkl 075
    python -m pytest -q -p no:cacheprovider results/emitted/test_emitted_gf6_explicit_groups.py

The case `gf6_explicit_groups` is the workflow S -> P (in an explicit group), P -> P if `cP`, P -> E if `cE`,
Q -> E, with entry S. E's default group {P -> E, Q -> E} has the rule "all", so E may run only after both P and Q
have completed. The engine runs [S#1] [P#1] [P#2] [E#1]: E runs after P fired twice and Q never ran. The outcome is
*diverges* (class extra run), attributed to the documented rules GF-3, GF-4, GF-5 and GF-6 of
[docs/contracts/graphflow.md](docs/contracts/graphflow.md). The files written to `/tmp/minimal` are byte-identical
to the committed ones in `studies/graphflow/results/emitted/`, and the emitted test fails on 0.7.5 with
`assert ['S', 'P', 'P', 'E'] == ['S', 'P', 'P']`. The same instance gives the same engine word and the same outcome on
0.6.2, 0.7.5 and the fix builds c1 and c3 (`studies/graphflow/results/emitted/replay-<tag>.txt`); since c3 contains
all three fixes C1-C3 (Section 6), none of the fix candidates removes this divergence.

## 1. Problem

Multi-agent LLM frameworks ship an orchestration engine: the code that decides which agent runs next, from the
structure of the workflow and from the agents' answers. Examples are AutoGen GraphFlow, CrewAI Flow, LangGraph,
OpenAI Agents handoffs and LlamaIndex Workflows. A wrong decision in this code shows up as a workflow that stops
early, runs an agent twice, skips a branch or never ends, and it looks like a model failure.

The engines document their semantics (when a node is activated, how routing works, when a run ends) in prose and
examples. The documentation has gaps: it is silent on some cases, and sometimes contradicts itself. The code and
the documentation can drift apart unnoticed.

For a bounded workflow, an engine's behaviour depends on two finite sources of choice: the agents' answers, as far
as routing can observe them, and, in some engines, the order in which concurrently started agents finish. Both can
be enumerated. That makes conformance testing against the documentation feasible without calling a model.

## 2. Method

Conformance testing: a specification, an implementation, a comparison of their behaviours on the same inputs.
Bounded enumeration, no partial-order reduction.

### 2.1 The framework-independent tool

- **Workflow model W.** Nodes; directed edges; an edge condition as a predicate over the source node's answer
  alphabet; an activation rule per node (all, any, or named groups with their own rule; groups combine by OR and do
  not nest); one or more entry nodes; a termination rule. Where an activation waits for several inputs (an "all"
  group, CrewAI's `and_`), its cause is the set of the latest completion of each input, on the engine side and in
  the specification alike.
- **Enumeration.** All workflows within bounds (number of nodes, edges, rules, conditions), isomorphic workflows
  once. The framework's validity rules are applied before running; a workflow the framework does not accept gets
  the outcome *rejected*.
- **Replay driver.** For each instance (workflow, answer assignment, order choice), the engine and the specification
  each run in a worker process with a timeout; in the worker, network access and the start of other programs are
  blocked at the Python level (os.fork is not; what exactly: `orchestra/runner.py`); full isolation from the network needs a network namespace
  around the run, which the package does not set up. Each run records a word and an end state.
- **Word.** A sequence of events, each with the round it causes. An event is the kickoff or the completion of an
  execution occurrence (node, visit number, answer); its round is the sequence, in arrival order, of the occurrences
  it causes, so a node that runs twice in a round appears twice, and an occurrence belongs to the round of its cause.
  What an event and a round are depends on the framework (Section 2.2); where occurrences of several rounds are
  pending at once, the order choice is a linearisation of completions across rounds, and occurrences the engine
  starts and cancels are recorded with the word. The order inside a round is part of the word unless a check shows,
  within stated bounds, that it cannot influence the continuation and no reading depends on it (Section 2.3). The
  full model, with the reason for each part: [docs/model.md](docs/model.md).
- **Forced orders.** Where the order in which concurrent agents finish matters, the tool chooses it: the stub
  agents are gated on events that the driver releases in the chosen order. Where the engine's own order is
  deterministic, the driver shows that it is.
- **End state.** A kind (complete, stopped, bound exhausted, crash) and, where the framework documents one, the
  value the run returns. It is compared together with the word.
- **Comparison.** Equality of the round sequences and end states, with a per-framework switch that compares rounds
  as multisets (order inside rounds erased; CrewAI) or as sequences (GraphFlow); where the specification allows several words,
  inclusion.
- **Classifier and minimiser.** Divergences are classified (early stop, extra run, missing run, order of rounds,
  crash). For each class the smallest instance is kept and replayed independently.
- **Coverage.** Constructs of the supported fragment exercised, rules of the specification fired, and engine
  branches where a coverage tool is available.
- **Test emitter.** Each minimal instance becomes a regression test in the framework's own test style.

### 2.2 What is written per framework

- **Supported fragment.** The constructs of the framework that the tool handles, and rejection rules for
  everything else.
- **Condition language and answer alphabet.** Conditions are drawn from a finite language over a bounded
  vocabulary (for example substring keywords, router labels, or the labels of a conditional edge's path map). The
  answer alphabet of a node is the set of truth vectors of its outgoing conditions that a concrete message can
  realize. For each vector the adapter builds a representative message and checks, by evaluating the framework's
  own conditions on it, that it realizes the vector; vectors without such a message are dropped (the all-false
  vector is included only when realizable). One answer is chosen per visit. Arbitrary callables are rejected.
- **Specification S_F.** The framework's documented rules as a small interpreter, written from the documentation
  only. Every rule cites the document, its URL, the section and the date it was read, and carries a status:
  *documented*, *silent*, or *contradictory documentation*. Where the documentation is silent, S_F is a family R
  of named readings (Section 2.4).
- **Adapter A_F.** Builds the workflow with the framework's API; runs the real engine with stub agents returning
  the chosen answers; projects the engine's events to rounds; reports the end state; applies the validity rules;
  counts the bounds as the framework counts them; declares its instrumentation points; optionally declares a
  pruning key (Section 2.5).
- **Test template** for the emitter.

The size of S_F and A_F, measured against the size of the tool, is how generality is measured.

### 2.3 Order inside a round

The order inside a round stays in the word by default. Per framework, a scheduler and projection contract states
what a round is, which engine events are projected and how the adapter forces or shows the order. The order is
erased only after a check on the documentation examples and on an enumerated space, under all enumerated orders,
finds that the continuation after a round does not depend on the order inside it; the check, its bounds and its
result are recorded with the contract.

### 2.4 Outcomes

The specification of a framework F is a finite, nonempty family R of readings: one interpreter per combination of
choices where the documentation is silent or contradicts itself. Every reading in R must satisfy every documented
obligation; a candidate reading that violates one is excluded and recorded as *contradicts documentation*. Where
the documentation contradicts itself, the resolution chosen is stated and cited. Conformance is always relative
to the declared R.

An instance is (framework version, workflow in canonical form, answer assignment keyed by (node, visit), order
choice). Reading r **allows** the engine's word w and end state e iff r's interpreter, run on the same workflow with
the answers looked up by (node, visit) and with the same order choice, produces exactly w and e; if r reaches an
occurrence the assignment does not define, r does not allow w. Occurrences of one node inside one round are numbered
in the round's order on both sides.

For an engine word w of an accepted instance:

- **conforms**: every reading in R allows w;
- **interpretation-sensitive** (the documentation is silent): some but not all readings in R allow w; the readings
  that do are recorded;
- **diverges**: no reading in R allows w, and a cited documented obligation is violated. Computed as follows. The
  first difference between w and a reading's word is the first round where they differ (rounds compared as
  sequences or as multisets, by the framework's switch), or the end state after all rounds. In that round the two
  rounds are compared as multisets: if they differ, the violated predicate is "node n occurs in this round so many
  times" for the node whose multiplicity differs (smallest node name first, then lowest visit); if they agree and
  only the order differs, the instance is a *tool error* where the order is forced (GraphFlow), and there is no
  difference where rounds are multisets (CrewAI). The rules of the reading's trace that fix the violated predicate
  are its deciding rules. A silent rule counts among them only if a reading that differs from this
  one only in that rule's choice computes a different value of the predicate (counterfactual test). Among the readings whose first difference comes latest, the outcome is *diverges*, attributed to
  the documented rules, if for every such reading all deciding rules are documented; *diverges (resolution)*,
  reported separately, if they are documented or resolutions of contradictory documentation and at least one is a
  resolution; otherwise *unresolved*;
- **unresolved**: no reading in R allows w, and no cited obligation is violated: a deciding rule is silent (also
  when a documented rule decides together with it), or the latest readings disagree. The family R is incomplete;
  this is an item for the specification, never a finding.

Further outcomes: *rejected* (the workflow is outside the framework's validity rules), *bound exhausted* (the bound
was reached; this says nothing about termination), *tool error*, *spec defect*.

Restrictions of the word model itself (for example, rounds cannot express a node that starts while another node of
its round is still running) are declared per framework and reported next to every count.

The documentation-silence rate is the share of interpretation-sensitive instances among accepted instances,
counted per instance (workflow, answers, order; each order choice is its own instance, because the order is part of
the word and outcomes can differ between orders) and, separately, per workflow (a workflow counts if any of its
instances is interpretation-sensitive, which removes the weight of workflows with many orders); it is reported per framework,
version and bound, and the readings in R with their citations define it.

### 2.5 Pruning

Pruning is optional and per adapter. A pruning key ranges over the product of the engine's scheduling state, the
state of every reading in R, the visit counters and the remaining bounds, so that two instances with equal keys
have the same continuations on both sides. A key is validated against unpruned runs on a sample, and pruning is
disabled where no such key can be stated. A key over the engine's state alone is not sound for conformance.

## 3. Frameworks

| Framework | Status | Contract |
|---|---|---|
| AutoGen GraphFlow | adapter and specification (`orchestra/frameworks/graphflow*.py`), study (`studies/graphflow/`) | [docs/contracts/graphflow.md](docs/contracts/graphflow.md) |
| CrewAI Flow | contract drafted, smoke and order check run | [docs/contracts/crewai-flow.md](docs/contracts/crewai-flow.md) |
| LangGraph | rules drafted from documentation; not installed | [docs/contracts/langgraph.md](docs/contracts/langgraph.md) |

Related work: [docs/related-work.md](docs/related-work.md).

## 4. The package

`orchestra/` (Python 3.13, no dependencies): `model` (W, words, instances, bounds), `enumerate` (bounded spaces,
canonical form, isomorphism reduction), `spec` (reading families, rules with status, rule traces), `compare`
(equality, first difference, violated predicate, the per-framework order switch), `classify` (outcomes and
attribution), `adapter` (the adapter interface and the choosers), `stub` (answers and gates), `runner` (a worker
process per run, timeout, sockets blocked), `explore` (all answers and orders of one workflow; replay of one
instance), `minimise`, `report` (outcome tables with scope lines), `emit` (regression tests for GraphFlow and CrewAI).
Framework adapters and specifications are separate modules, added per framework. Tests: `python -m unittest
discover -s tests -t .`; `python -m orchestra.enumerate` measures the isomorphism reduction on a few spaces.

## 5. Rules the tool follows

- No model is ever called; agents are stubs or replay clients.
- Engine and specification runs happen in worker processes with a timeout, with network access and the start of
  other programs blocked at the Python level (os.fork is not blocked; forked children stay in the worker's process
  group and are killed with it); runs are meant to be started inside a network namespace without network.
- Every count is stated with its scope: framework version, bounds, answer alphabet and readings.
- A divergence is attributed to a cited documented rule before it is called one.

## 6. Reproducing the GraphFlow study

The study explores four spaces of workflows on six builds of AutoGen GraphFlow and classifies every instance
against the 24 readings of [docs/contracts/graphflow.md](docs/contracts/graphflow.md), Section 4.1.

**Spaces** (`studies/graphflow/run.py`): `default`, the 3,375 graphs on a start node S, inner nodes P and Q and a
leaf E, where each of S, P, Q has edges to a subset of {P, Q, E}, all conditional (keyword `c<target>`) or all
unconditional; `any`, the same graphs with `activation="any"` on every nonempty subset of the nodes with two or
more incoming edges; `groups`, every split of one node's incoming edges into two explicit activation groups with
rules in {all, any}^2; `docs`, the 16 documentation examples of `studies/graphflow/docs_examples.py`.

**Engine builds**, one virtual environment each, named by the tag the scripts take:

| tag | build |
|---|---|
| 062 | autogen-agentchat 0.6.2 |
| 075 | autogen-agentchat 0.7.5 |
| base | 0.6.2 with `_digraph_group_chat.py` and `_graph_builder.py` of microsoft/autogen commit c5b893d3, the state before pull request #6711 |
| c1 | 0.7.5 with fix C1: a default activation group follows the node's `activation`, so `activation="any"` takes effect |
| c2 | C1 and fix C2: a default self edge forms a group of its own instead of being an "all" parent of its node |
| c3 | C1, C2 and fix C3: a node enters the ready queue at most once per step |

The fixes are in `studies/graphflow/patches/` as plain diffs of `_digraph_group_chat.py` and `_graph_builder.py`
(AutoGen code, MIT License), each with a header naming the AutoGen release and commit it applies to and the issue it
addresses. They are cumulative: a c<k> build is a copy of a 0.7.5 environment with c1.patch to c<k>.patch applied in
order inside its site-packages directory:

    cp -a venv-075 venv-c3
    for p in c1 c2 c3; do patch -p1 -d venv-c3/lib/python3.13/site-packages < studies/graphflow/patches/$p.patch; done

The c1 build ran the `default`, `any` (identity orders), `groups` and `docs` spaces, the c2 build `default` and
`docs`, and the c3 build `default`, `groups` and `docs`; the minimal cases were replayed on c1 and c3. Every output
records the md5 of the installed `_digraph_group_chat.py`; the patched files have the md5s listed in the column
"DiGraph md5" of `studies/graphflow/results/MANIFEST.md` (ba74a6ba, 973b68c0, e47f4a11), so a build can be
matched to the outputs.

**Campaign.** One run per space, build and bound; each writes one JSON line per workflow after a header line:

    cd studies/graphflow
    PYTHONHASHSEED=0 <venv>/bin/python run.py <tag> <space> <B> <cap> <out.jsonl> [threads] [all|identity]

`runs.sh` and `runs2.sh` list the runs of the study (B = 6 for `default`, `any` and `docs`, B = 3 for `groups`;
run cap 20,000 per workflow; 16 workers). A run can be split with `--shard=k/n` and merged with `merge.py`; records
can be re-explored at a later commit with `--ids=<file>` and replaced with `replace.py`, which records the base and
the re-explored commit in the file's header.

**Tables.** `studies/graphflow/results/TABLES.md` and `MANIFEST.md` are generated from the outputs:

    python studies/graphflow/analyze.py <outputs> TABLES.md
    python studies/graphflow/manifest.py <outputs> MANIFEST.md
    ORCHESTRA_GRAPHFLOW_OUTPUTS=<outputs> python -m unittest tests.test_study_results

The last command checks that both committed files are reproduced byte for byte. The campaign outputs (19 files,
about 89 MB) are not in this repository: they are attached to the v0.1.0 release as
`orchestra-0.1.0-graphflow-outputs.tar.gz`; MANIFEST.md lists their md5s. In these files the hosts are named h1 to h4,
as in the tables.

Each scope line in TABLES.md names the development commits that produced its records (for example "11607 records
classified at commit 84899f0 and 764 re-explored and classified at commit d3942cb"). These commits precede the
published history of this repository. The package code at dafcfe5 and d3942cb is the code of this release up to
comments, docstrings and the name of `labelled_space`; records classified at 84899f0 predate the attribution of
end-state differences to the readiness rules behind them (docs/model.md, Section 6), and the file headers name the
records that were re-explored after that change. Hosts are named h1 to h4 in the tables.

**Minimal cases** (`minimal_cases.py find|replay`, `replay_one.py`, `emit_c1.py`): the minimal instance of each
divergence class, with its replay on every build and its emitted regression test, in
`studies/graphflow/results/emitted/` (`replay-<tag>.txt`, `emitted_<case>.txt`, `test_emitted_<case>.py`,
`pytest-emitted.txt`). The emitted tests are run per build with
`cd studies/graphflow/results/emitted && <venv>/bin/python -m pytest -q -p no:cacheprovider test_emitted_*.py`.

## 7. Repository layout

| path | content |
|---|---|
| `orchestra/` | the framework-independent tool (Section 4) |
| `orchestra/frameworks/` | adapters and specifications, one pair per framework (GraphFlow) |
| `docs/model.md` | the workflow and word model W, the outcomes, and the reason for each part |
| `docs/contracts/` | one contract per framework: sources, fragment, alphabet, rounds, cited rules, readings, bounds, order check |
| `docs/related-work.md` | related work: bug studies of agent frameworks, specification-based analyses of agent protocols |
| `studies/graphflow/` | campaign driver, spaces, merge and replacement of records, analysis, minimal cases |
| `studies/graphflow/patches/` | the engine fixes C1-C3 as diffs of AutoGen 0.7.5 |
| `studies/graphflow/results/` | TABLES.md, MANIFEST.md, and the minimal cases with their emitted tests |
| `smoke/` | the code of the contracts' smoke runs and order checks; not part of the package |
| `tests/` | unit tests of the core and of the GraphFlow specification, with fixtures and a toy engine |

## 8. Adding a framework

A framework is added as a contract in `docs/contracts/`, an adapter and a specification in `orchestra/frameworks/`,
and tests; the core is not changed. [CONTRIBUTING.md](CONTRIBUTING.md) gives the steps and the form of a scope
line.

## Citing

Until the paper that describes the method is published (it is in preparation), cite the repository:

    Mohammad Hossein Khoshechin Jorshari. Orchestra: conformance testing of orchestration engines of multi-agent
    LLM frameworks against their documentation. Version v0.1.0. https://github.com/joulook/Orchestra

## Contact

Mohammad Hossein Khoshechin Jorshari, mkhoshechin@mpi-sws.org. Questions and reports: the issue tracker of
https://github.com/joulook/Orchestra.

## Licence

Apache-2.0, see [LICENSE](LICENSE). Changes per version: [CHANGELOG.md](CHANGELOG.md).
