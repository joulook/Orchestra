# The workflow and word model W

This file states the model once. The README (Section 2) summarises it; the contracts map each framework onto it.

**How to read this file.** Sections 1-3 define the objects: a workflow, an instance, a word and its end state.
Sections 3a and 3b state how instances are enumerated and bounded and how runs are isolated. Section 4 defines the
outcomes and how a divergence is attributed to documented rules; Section 4a the diagnostics reported next to them;
Section 5 the restrictions declared with every count. Section 6 lists each change made to the model after its
first design, with the observation that caused it.

## 1. Workflow

A workflow is: a finite set of nodes; directed edges, each with a condition from the framework's finite condition
language over the source node's answer alphabet; per node, activation groups over its incoming edges, each with a
rule *all* or *any*, the node being activated when one of its groups is satisfied (groups combine by OR; groups do
not nest); one or more entry nodes; the framework's termination rule.

Mapping: GraphFlow: nodes, edges, `activation_group`/`activation_condition`, node `activation` as the default
group's rule. CrewAI Flow: `@start` methods are entry nodes; `@listen(m)` is a one-edge group; `@listen(or_(...))` one
*any* group; `@listen(and_(...))` one *all* group; a router's labels are its answer alphabet and `@listen("label")`
edges are conditional on that label. Nested `or_`/`and_` are rejected (rule C10), because `and_(or_(a, b), c)` is not
an OR of flat groups. LangGraph: nodes, normal and conditional edges, list-form joins as *all* groups.

## 2. Instance

(framework version, workflow in canonical form, answer assignment keyed by (node, visit), order choice). The order
choice is part of the instance: for GraphFlow one arrival permutation per round; for CrewAI one linearisation of the
completions of all started occurrences. Each order choice is its own instance.

## 3. Word and end state

A word is a sequence of events, each with the round it causes. An event is the kickoff or a completion of an
occurrence (node, visit, answer). The round of an event is the sequence, in arrival order, of the occurrences it
causes; an occurrence belongs to the round of its cause, not to the event that happened to precede its arrival.
- GraphFlow: an event is a completed step and its round is the next step's speakers; the word is the sequence of
  steps (rounds of the manager's speaker selection), order inside a round = forced arrival order.
- CrewAI: an event is the completion of one occurrence; its round is the occurrences it triggers; an `and_` listener
  is caused by the set of inputs that satisfied it. The word is the linearisation of completions with each event's
  round, plus the set of occurrences the engine started and cancelled.

Order inside a round, per framework (the comparator has a per-framework switch):
- GraphFlow: kept; rounds are compared as sequences. A reading in R (G-step-end) evaluates conditions on the step's
  last message, so the order can decide the continuation.
- CrewAI: erased; rounds are compared as multisets. The documentation gives no rule for the order inside a round
  (it is the engine's own, undocumented sequencing, crewai-flow.md fact (c)), and the measured dependence on the
  order is the same with that order kept and erased (crewai-flow.md Section 7). The linearisation of completions
  across rounds stays the instance's choice and the events stay in their order.

For CrewAI, an `and_` (an "all" activation over several inputs) is caused by the set of the latest completion of each
input; the specification side uses the same convention. What an "all" group consumes is per framework: an Agent
Framework fan-in is caused by every message buffered for it, several from one source included
([contracts/agent-framework.md](contracts/agent-framework.md) Section 3).

The end state is a kind (complete, stopped, bound exhausted, crash) and a value: for CrewAI the value `kickoff`
returns (the output of the last completion) and the occurrence that produced it; for GraphFlow none.

## 3a. Bounds and enumeration

Bounds B (rounds, or events for CrewAI) and V (occurrences per node). An adapter and every reading cut a run with
the end state *bound exhausted* before an occurrence that would be visit V+1 of its node, or before round (event)
B+1; a word that exceeds V is a *tool error* (the adapter did not enforce the bound). Enumerated spaces include the
workflows without edges. Rejected workflows are recorded by identity (canonical form) and reason.

Isomorphism reduction: one workflow per class under renaming of nodes (conditions, keywords, labels and group
structure kept). Every edge keeps whether its activation group was set: an unset edge is in the group named after
its target (GF-5), an explicit group of that name is the same group, and the set/unset bit stays in W, in the
canonical form and in emitted tests, so that readings can resolve GF-8 (node activation versus explicit groups) as
they choose; the test fixtures use explicit precedence (a group with an explicitly set edge keeps its own rule). Sound only if the engine
and every reading treat node names as opaque within the fragment (*name opacity*); the adapter's validity rules
reject names the engine interprets, and `renaming_check` compares the engine's words up to renaming on renamed
copies (run per framework on the real engine). The violated-predicate tie-break (smallest node name) depends on names
only in which of several violated predicates is reported, not in the outcome.

## 3b. Isolation

Engine runs, replays and the specification interpreters run in worker processes (forkserver) with a timeout; the
comparator and classifier run in the parent on their results. In the worker the package blocks, at the Python
level, network access for internet sockets and name lookups, and the start of other programs (subprocess, os.system,
os.popen, os.posix_spawn*, os.exec*); os.fork is not blocked, and forked children stay in the worker's process group,
which is killed on timeout (orchestra/runner.py lists what exactly). Workers run with a fixed PYTHONHASHSEED, recorded
in every report. It does not isolate C extensions that call the operating system directly; that needs a network namespace
around the run (`unshare -rn`), which the package does not set up.

## 4. Outcomes

conforms, interpretation-sensitive, diverges, diverges (resolution), unresolved; rejected, bound exhausted, tool
error, spec defect. Definitions and attribution: README Section 2.4 and contracts (graphflow.md 4.4).

Selection of the violated predicate: the first difference is the first round where the engine's word and a reading's
word differ (as sequences or multisets, by the framework's switch), or the end state. In that round the multisets
are compared first. If they differ, the violated occurrence is that of the node whose multiplicity differs (smallest
node name first, then lowest visit), and the predicate "n occurs in this round m times" is the one attributed to its
deciding rules. If they agree and only the order differs: GraphFlow, *tool error* (the forced order was not
honoured); CrewAI, no difference (rounds are multisets). A first differing place inside a round is not used: rounds
[A, B, C] and [B, A, D] differ first at A/B, whose multiplicities agree; the violated predicate is about C.
Multiplicities are compared per node: equal multiplicities with different visit numbers are an order difference
(renumbering), never a violated count; equal (node, visit) multisets with different answers are an *answer mismatch*
(tool error: answers are forced by the instance).

Counterfactual test for silent deciding rules: with S the dimensions of the silent rules among the deciding rules, a
silent rule s counts unless every reading that differs from this one only in dimensions of S, and in s's, agrees
with it on all earlier rounds and computes the same value of the predicate (at END: end state and cancelled set).
Variation is joint over S (two silent rules that matter only together both count); a neighbour that differs before
the round cannot show s idle, so s counts. Limitation: the test only explores readings of R; a silent choice that no
reading of R varies is invisible to it.

## 4a. Diagnostics (not outcomes)

O-drop: an edge taken by an occurrence (its condition holds on that occurrence's own answer) whose target never runs
before the run ends complete. It is counted per taken edge and per run (a run drops if a target is still pending at
a natural stop), and a workflow counts if one of its runs drops. It is kept to compare versions and fixes on the same
space; it is not an outcome and needs no reading.

## 5. Declared restrictions, reported with every count

- GraphFlow: **W: synchronous steps**. A round cannot express a node that starts while another node of its step still
  runs (graphflow.md GF-11).

## 6. Changes since the first design, with causes

| change | cause |
|---|---|
| order inside a round kept for GraphFlow, erased for CrewAI (rounds as multisets; per-framework switch) | a GraphFlow reading in R evaluates conditions on the last message of a step; CrewAI documents no order inside a round, and its measured dependence is the same with that order kept or erased |
| word = events with the rounds they cause, attributed by cause | CrewAI starts listeners of one completion at different times (a router's label listeners after its sibling listeners' cascades); attribution by arrival time put them in the wrong round |
| CrewAI order choice = linearisation of completions across rounds | occurrences of several rounds are pending at once |
| cancelled occurrences in the word | the CrewAI engine can cancel occurrences it started |
| end state carries a value | CrewAI's documented final output (CF-9) |
| outcome *diverges (resolution)*; attribution only to documented rules, mixed status unresolved | resolutions of contradictory documentation are choices, not documented semantics; a silent rule taking part makes a mismatch a gap in R |
| restriction "W: synchronous steps" | GraphFlow's user guide promises activation as soon as one parent finishes |
| nested `or_`/`and_` rejected | not expressible as flat groups combined by OR |
| each order choice is its own instance in the silence rate, with a per-workflow column | the order is part of the word and outcomes can differ between orders |
| plain (non-routing) answers are tokens naming their occurrence | the word must show which output reached which listener and which output the run returns |
| END attribution: the deciding rules of a difference in the end state include the rules that fixed readiness (every node's activation rules when the reading completes, the ready nodes' when it is cut by the bound); END classes: engine cut where the reading completes = extra run, engine complete where the reading is cut = early stop | with GF-12/GF-15 alone, a difference decided by a silent or resolved activation rule was reported as a documented divergence, and a bounded extra readiness as a missing run; in the GraphFlow study GF-8 is therefore reported apart by kind: count-attributed GF-8: 3,363 -> 0 workflows from 0.7.5 to C1, end-state GF-8 in 736 C1 workflows |
| GraphFlow bound: max_turns = B+1 with a cut at the selection of step B+1 | before 0.7 the engine checks max_turns before readiness and completes only by selecting its stop agent, so max_turns = B reported a completed run of exactly B steps as bound exhausted |
| a silent rule whose dimension has a single value in R counts in the attribution | it has no neighbouring reading that could show it idle; dropping it reported differences it decides as documented |
| an instance whose longest-agreeing readings were all cut by their bound before the event at which they differ is bound exhausted | what the engine does there lies beyond the bound for them |
| adapters may declare late starts (a missing start at a bound cut is no evidence) and report a run as not projectable (tool error) | CrewAI starts some listeners after the cascades of routers, and can start one method's occurrences out of the order of their causes |
| the semantics of an "all" group (what it consumes, when it fires) and of several single edges into one node are per framework, in the adapter and the specification; for Agent Framework an event is a superstep whose cause lists the senders of what each occurrence received, and a complete run's value is the messages left in fan-in buffers | an Agent Framework fan-in delivers every buffered message, not the latest of each source, can fire twice in one superstep or leave a message buffered at the end, and one executor runs once per delivered message |
