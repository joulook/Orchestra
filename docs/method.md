# Method

The framework-independent method of Orchestra: what is tested, how, and what the outcomes mean. The model W itself, with the reason for each part, is in [model.md](model.md).

## Problem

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

## Method

Conformance testing: a specification, an implementation, a comparison of their behaviours on the same inputs.
Bounded enumeration, no partial-order reduction.

### The framework-independent tool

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
  What an event and a round are depends on the framework (below); where occurrences of several rounds are
  pending at once, the order choice is a linearisation of completions across rounds, and occurrences the engine
  starts and cancels are recorded with the word. The order inside a round is part of the word unless a check shows,
  within stated bounds, that it cannot influence the continuation and no reading depends on it (below). The
  full model, with the reason for each part: [model.md](model.md).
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

### What is written per framework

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
  of named readings (below).
- **Adapter A_F.** Builds the workflow with the framework's API; runs the real engine with stub agents returning
  the chosen answers; projects the engine's events to rounds; reports the end state; applies the validity rules;
  counts the bounds as the framework counts them; declares its instrumentation points; optionally declares a
  pruning key (below).
- **Test template** for the emitter.

The size of S_F and A_F, measured against the size of the tool, is how generality is measured.

### Order inside a round

The order inside a round stays in the word by default. Per framework, a scheduler and projection contract states
what a round is, which engine events are projected and how the adapter forces or shows the order. The order is
erased only after a check on the documentation examples and on an enumerated space, under all enumerated orders,
finds that the continuation after a round does not depend on the order inside it; the check, its bounds and its
result are recorded with the contract.

### Outcomes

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

### Pruning

Pruning is optional and per adapter. A pruning key ranges over the product of the engine's scheduling state, the
state of every reading in R, the visit counters and the remaining bounds, so that two instances with equal keys
have the same continuations on both sides. A key is validated against unpruned runs on a sample, and pruning is
disabled where no such key can be stated. A key over the engine's state alone is not sound for conformance.

## The package

`orchestra/` (Python 3.13, no dependencies): `model` (W, words, instances, bounds), `enumerate` (bounded spaces,
canonical form, isomorphism reduction), `spec` (reading families, rules with status, rule traces), `compare`
(equality, first difference, violated predicate, the per-framework order switch), `classify` (outcomes and
attribution), `adapter` (the adapter interface and the choosers), `stub` (answers and gates), `runner` (a worker
process per run, timeout, sockets blocked), `explore` (all answers and orders of one workflow; replay of one
instance), `minimise`, `report` (outcome tables with scope lines), `emit` (regression tests for GraphFlow and CrewAI).
Framework adapters and specifications are separate modules, added per framework. Tests: `python -m unittest
discover -s tests -t .`; `python -m orchestra.enumerate` measures the isomorphism reduction on a few spaces.

## Rules the tool follows

- No model is ever called; agents are stubs or replay clients.
- Engine and specification runs happen in worker processes with a timeout, with network access and the start of
  other programs blocked at the Python level (os.fork is not blocked; forked children stay in the worker's process
  group and are killed with it); runs are meant to be started inside a network namespace without network.
- Every count is stated with its scope: framework version, bounds, answer alphabet and readings.
- A divergence is attributed to a cited documented rule before it is called one.

