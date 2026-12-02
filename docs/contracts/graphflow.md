# Contract: AutoGen GraphFlow

Framework: AutoGen AgentChat `GraphFlow` (package `autogen-agentchat`). Pinned: 0.7.5, the version the documentation
site calls "stable" on the date read.

**How to read this contract.** It fixes, for one framework, everything the tool needs and where it comes from.
Section 0 lists the sources; Sections 1-3 define the supported fragment, the answer alphabet and how the engine's
behaviour is projected to words (the adapter's side, `orchestra/frameworks/graphflow.py`); Section 4 states the
documented rules with their citations and status and the family R of readings (the specification's side,
`orchestra/frameworks/graphflow_spec.py`); Sections 5-7 give the bounds, the pruning and the order-erasure check;
Sections 8-10 record the smoke runs and the emitter template. Terms are those of [docs/model.md](../model.md).

## 0. Sources and how each part was written

| Id | Document | URL | Version | Read |
|---|---|---|---|---|
| UG | User guide, "GraphFlow (Workflows)" | https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/graph-flow.html | 0.7.5 ("stable" maps to 0.7.5 in https://raw.githubusercontent.com/microsoft/autogen/refs/heads/main/docs/switcher.json); same text as `python/docs/src/user-guide/agentchat-user-guide/graph-flow.ipynb` at tag `python-v0.7.5` | 2026-12-01 |
| API | API reference, `autogen_agentchat.teams`: sections `GraphFlow`, `DiGraphBuilder`, `DiGraph`, `DiGraphNode`, `DiGraphEdge` | https://microsoft.github.io/autogen/stable/reference/python/autogen_agentchat.teams.html | 0.7.5 | 2026-12-01 |
| I6643 | GitHub issue microsoft/autogen#6643, maintainer comment of 2025-06-09. **Not documentation**; supporting evidence for one resolution (GF-8) | https://github.com/microsoft/autogen/issues/6643 | — | 2026-12-01 |

UG cells are numbered as in the notebook (0-based); the rendered page shows the same text in the same order.

- **Specification rules (Section 4)** cite UG and API only; the engine source is not a source for them.
- **Adapter contract (Sections 1, 3, 5, 6)** also uses the engine source of 0.7.5:
  `autogen_agentchat/teams/_group_chat/_base_group_chat_manager.py` (`handle_start`, `handle_agent_response`,
  `_transition_to_next_speakers`, `_apply_termination_condition`) and `.../_graph/_digraph_group_chat.py`
  (`DiGraphEdge.check_condition`, `DiGraph.get_parents`, `get_start_nodes`, `GraphFlowManager.__init__`,
  `update_message_thread`, `select_speaker`, `_apply_termination_condition`). Statements from there are marked
  **(code)**.
- **Observations (Sections 8, 9)** come from running the engine with stub agents; code under `smoke/graphflow/`.

## 1. Supported fragment

Accepted constructs:
- `DiGraphBuilder`: `add_node(agent, activation)` with `activation` in {"all", "any"}; `add_edge(source, target,
  condition, activation_group, activation_condition)`; `add_conditional_edges(source, {keyword: target})` (sugar for
  keyword edges); `set_entry_point(node)`; `build()`.
- Conditions: none, a string keyword, or a predicate from the condition language of Section 2.
- Activation groups: default (unset) or explicit names; `activation_condition` in {"all", "any"}.
- Self loops; one or several start nodes (source nodes, or an entry point).
- `GraphFlow(participants, graph)` run once with one task message; the default termination (no node ready).
- Agents: the adapter's stub agents only (one chat message per turn, no inner messages).

Rejected before running (outcome *rejected*, reason recorded):

| Rule | Reason |
|---|---|
| R1 `MessageFilterAgent` or any message filtering | separate message graph; out of scope |
| R2 a user `termination_condition`, `max_turns`, stop agents, user-defined stop messages | out of scope; the adapter sets `max_turns` itself as its round bound (Section 5) |
| R3 a callable condition outside the condition language | arbitrary code cannot be enumerated |
| R4 edges of one activation group with different `activation_condition` | UG cell 18, item 4: "Keep activation conditions consistent within the same group"; nothing is said about inconsistent ones |
| R5 an explicit `activation_condition` on an edge whose `activation_group` is unset | makes GF-8's resolution ambiguous |
| R6 node names equal to the task message's source (`user`) or to the team's name | (code) messages whose source is not a node are ignored by the manager |
| R7 keywords with characters other than `[A-Za-z0-9_]` | the alphabet construction joins keywords with a space |
| R8 nested teams, `save_state`/`load_state`, a second `run` on the same team, `runtime=` | out of scope |

The engine's own validity checks run as well (`build()` and the `GraphFlow` constructor); a workflow the engine
rejects is *rejected* with the engine's error text. Rejections are reported in two columns: by a documented rule
(GF-13, GF-14) and by a rule the documentation does not state (Section 8.2).

## 2. Condition language and answer alphabet

Vocabulary: each workflow has a finite keyword set K, keywords over `[A-Za-z0-9_]+`. Keywords may contain one
another (for example `go` and `go_on`).

Conditions on an edge:
- none (always true);
- a string keyword k: true iff k occurs as a substring of the message text (API, `DiGraphEdge.condition`;
  `add_edge`, parameter `condition`);
- a predicate given as a truth table over K: a set T of subsets of K; the adapter passes the callable
  `m -> {k in K : k occurs in m.to_model_text()} in T`. The documentation's callables `"x" in text` and
  `"x" not in text` are special cases.

Answer alphabet of a node n. Let K_n be the keywords on n's outgoing edges e_1..e_j. The truth vector of a message m
is (e_1 holds on m, ..., e_j holds on m), evaluated by the engine's own `DiGraphEdge.check_condition` (API) on the
actual message. Construction:
1. For every subset S of K_n, the candidate text is the keywords of S joined by one space, or `.` if S is empty.
2. Evaluate each candidate's truth vector; keep, per distinct vector, the first candidate (smallest S, then
   lexicographic) as its representative.
3. The alphabet is the set of vectors obtained; each answer choice is one representative.

Completeness for the language: the presence set P(t) = {k in K_n : k occurs in t} of any text t is closed under "is
a substring of". For a candidate built from S, P is the closure of S, because a keyword without spaces can only occur
inside one token. Every closed set is its own closure, so every presence set any text can realize is realized by a
candidate; conditions depend on the text only through P. The all-false vector is in the alphabet only if a
candidate realizes it (it is absent when n has the edges `"x" in text` and `"x" not in text`).

Computed examples (Section 9):
- UG cell 10, node reviewer, edges `APPROVE in` -> summary, `APPROVE not in` -> generator: `.` gives (F, T),
  `APPROVE` gives (T, F); alphabet {(F,T): ".", (T,F): "APPROVE"}; all-false not realizable.
- API `DiGraphBuilder` "Conditional Branching", node A with `keyword1`, `keyword2`: four vectors, representatives `.`,
  `keyword1`, `keyword2`, `keyword1 keyword2`.
- UG Example 2, node B with `PROCESS` (two edges) and `DONE in`: vectors from `.`, `DONE`, `PROCESS`, `DONE PROCESS`.

One answer is chosen per occurrence (node, visit). The vocabulary per node is bounded by the enumeration; the
construction is exponential in |K_n|.

## 3. Rounds, words, end states (scheduler and projection contract)

**Round.** One speaker-selection step of the GraphFlow manager: (code) `select_speaker` returns a list of node names;
the manager sends a request to each and waits until every one has answered (`handle_agent_response` returns early
while `_active_speakers` is nonempty); only then it checks termination and selects again. The documentation does
not define this step (GF-11).

**Instrumentation points.**
1. `GraphFlowManager.select_speaker`, wrapped after it returns: the round's occurrences, in the engine's list order.
2. `GraphFlowManager.update_message_thread`, wrapped after it returns: one call per response, in arrival order; the
   last message's source names the occurrence; this call also releases the next gate.
3. The stub agent's `on_messages`: awaits its gate, returns the chosen representative message.
4. `GraphFlow.__init__` and `DiGraphBuilder.build`: validity (exceptions become *rejected*).
5. `TaskResult.stop_reason` and exceptions of `run`: the end state.
6. `select_speaker` again for the visit bound V (Section 5): the run is cut there.
The wrappers do not change any return value.

**Word.** The list of rounds; a round is the multiset of (node, visit number, answer). A node returned twice in one
step gives two occurrences. Visit numbers count a node's occurrences over the run; occurrences of one node inside one
round are numbered in their arrival order. The arrival order of each round is part of the instance (it is forced)
and is kept in the word (Section 7). The engine's list order is kept as a diagnostic.

**Order inside a round.** (code) The list order is the order of the ready queue, which is the order in which the
previous round's responses were processed; in the first round it is the iteration order of a Python set of start
nodes, which depends on the string hash seed. The adapter fixes `PYTHONHASHSEED` and forces the arrival order in
every round: every stub awaits its own gate; the driver opens the gate of the first occurrence of the chosen order
and opens the next one only after `update_message_thread` for the previous response has returned. Two occurrences
of one node in a round keep their visit order ((code) one agent container handles its requests one after another).
After each run the driver checks that the observed arrival order equals the chosen one; a mismatch is a tool error
("forcing failed").

**End states.**

| engine result | end state |
|---|---|
| stop reason contains `Digraph execution is complete` | *complete* |
| stop reason contains `Maximum number of turns` (the adapter's `max_turns`, Section 5) | *bound exhausted* |
| run cut by the adapter at the visit bound V | *bound exhausted* |
| releases before 0.7: a final stop-agent turn with `Stop message received` | *complete*; the stop-agent turn is dropped from the word |
| any other stop reason (a termination condition or stop message; none exists in the fragment, R2) | *stopped*, with the text |
| an exception from `run`, or the adapter's timeout | *crash* |

## 4. Specification S_GraphFlow (from the documentation only)

Statuses: **documented**, **silent**, **contradictory documentation** (with the resolution chosen; a resolution is a
choice, cited, not a documented semantics).

**GF-1 Nodes and edges.** Each node is an agent; edges define the allowed execution paths and may carry a condition
on the source agent's message. Cite: API `DiGraphBuilder` ("Each node in the graph represents an agent. Edges define
execution paths between agents, and can optionally be conditioned on message content"); UG cell 1. Documented.

**GF-2 Start.** If no entry point is set, the first step runs all source nodes (nodes without incoming edges). Cite:
UG cell 2 ("the execution starts at all the source nodes in the graph"); API `DiGraph.get_start_nodes` ("Return the
nodes that have no incoming edges (entry points)"). Documented. If an entry point is set, it runs in the first step.
Cite: API `DiGraphBuilder.set_entry_point` ("Set the default start node of the graph"); UG cell 10 comment ("Set
entry point to generator. Required if there are no source nodes."). Documented. **Silent** whether the other source
nodes also run in the first step when an entry point is set ("the default start node" is singular but does not say
"only"). Readings **E-entry** and **E-all**.

**GF-3 Conditions.** An edge without a condition is always taken; with a string, it is taken iff the string occurs in
the message; with a callable, iff the callable returns true on the message. Cite: API `DiGraphEdge.condition` ("If
None, the edge is unconditional. If a string, the edge is conditional on the presence of that string in the last
agent chat message. If a callable, the edge is conditional on the callable returning True when given the last
message."); API `add_edge`, `condition`; API `DiGraphEdge.check_condition`. Documented. Which message: in a step
with one speaker, its own message (UG cell 9: "A loop between generator and reviewer (which exits when reviewer says
"APPROVE")"; UG cell 13: B's instruction "Say 'CONTINUE' ... or 'STOP'" decides B's edges). Documented by example.
In a step with several speakers, **silent**: "the last agent chat message" can mean the source's own message or the
last message of the step. Readings **G-own** and **G-step-end** (every edge of every speaker of the step is
evaluated on the message that arrived last in that step).

**GF-4 Taking an edge.** When a node completes a run, each of its outgoing edges whose condition holds on the message
designated by GF-3 is taken. Cite: API `GraphFlow` ("Conditional branching is supported using edge conditions,
where the next agent(s) are selected based on content in the chat history"); UG cell 1. Documented for steps with
one speaker; in steps with several speakers it inherits GF-3's silence.

**GF-5 Activation groups.** Every edge into a node t belongs to exactly one activation group of t; an edge whose group
is not set belongs to the group named t (the default group). Cite: API `DiGraphEdge.activation_group` ("Group
identifier for forward dependencies. When multiple edges point to the same target node, they are grouped by this
field. ... Defaults to the target node name if not specified."); UG cell 18 item 1. Documented.

**GF-5a Default self loops.** Status: **contradictory documentation**. A self edge t -> t has target t; by GF-5 it
belongs to t's default group, and by GF-6 an "all" group needs all its edges. So t, if it has another default
incoming edge, can run again only after its own self edge was taken since its last run, which needs t to run: a
default self loop on such a node never fires. GF-13 (API `GraphFlow`: "Loops are permitted as long as there is a
condition that eventually exits the loop") presents loops as usable. Resolution: **literal** (the self edge is a
member of the default group), because the field description is the specific rule and GF-13 permits loops without
promising that each one fires. The field's qualification "for forward dependencies" is not defined in the
documentation; the same description's example places the back edge C -> B of the cycle A -> B -> C -> B in a
group, so the qualification does not exclude back edges, and a self edge is a back edge of length one. Rejected
reading: a default self edge forms a group of its own (contradicts GF-5 as resolved). The dead loop is listed as a
documentation defect (Section 9.3).

**GF-6 Group conditions.** A group with condition "all" is satisfied when all its edges are satisfied; with "any",
when at least one is; the default condition is "all". Cite: API `DiGraphEdge.activation_condition` ("'all': All
edges in this activation group must be satisfied before the target node can execute"; "'any': Any single edge in
this activation group being satisfied allows the target node to execute"); UG cell 18 item 2. Documented. What
"satisfied" means across runs: GF-9.

**GF-7 Groups combine by OR.** Status: **contradictory documentation**. For a node with several groups: UG cell 17's
printed text ("D will execute when: - BOTH A AND B complete (critical group with 'all' activation), OR - C completes
(optional group with 'any' activation)"), UG cell 13's printed text ("B will exit when it receives a message from
C") and UG cell 18 item 3 ("Cycles with multiple entry points: Different activation groups prevent conflicts") give
OR. UG cell 12 says of Example 1, where A -> B and C -> B are in different groups: "By default, B requires all its
dependencies to be satisfied before executing", which gives AND; it adds "both the initial input (A) and the
feedback (C) must be processed before B can execute again", a weaker sentence about repeated runs that is compatible
with either rule only if A's earlier output still counts. Resolution chosen: OR (the example's own printed text and
two other statements against one). The AND reading is recorded as contradicting the resolution.

**GF-8 Node-level activation.** `activation="all"`: the node runs when all its parents have completed;
`activation="any"`: when any parent completes; default "all". Cite: API `GraphFlow` ("Nodes can be configured to
activate when: All parent nodes have completed (activation="all") → default; Any parent node completes
(activation="any")"); API `DiGraphNode.activation`; API `add_node`. Status: **contradictory documentation** for a node
with `activation="any"` whose incoming edges leave the group unset: by GF-5 and GF-6 those edges form the default group
with condition "all"; by the `GraphFlow` docstring the node runs when any parent completes. Resolution chosen: the
node's activation is the condition of its default group; explicit groups keep their own condition. Supporting
evidence, not documentation: I6643 (`builder.add_node(echo_agent, activation="any")` given as the way to let either
of two parents activate a node). Rejected readings: "node activation has no effect" (contradicts the `GraphFlow`
docstring); "node activation overrides explicit groups" (contradicts `activation_condition` where it is set).

**GF-9 Credit.** **Silent**: the documentation does not say whether an edge taken before the target's last run still
counts. Readings:
- **C-node**: an edge counts for its target t iff taken since t's last run; every run of t clears all of t's credit.
- **C-group**: an edge counts iff taken since the last run of t that consumed its group; a run of t consumes only the
  groups satisfied when t was selected.
- **C-sticky**: credit is never cleared, but t is considered only in the step after an edge into t was taken; t is
  then ready iff one of its groups is satisfied by all credit so far.
Excluded: **C-firings** (an "all" group of size n satisfied by n takings counted with repetition; contradicts GF-6's
"All edges ... must be satisfied" and GF-8's "All parent nodes have completed"); **C-never** (credit never cleared
and t ready in every step in which a group is satisfied; then the sequential example of UG cell 2, which "terminates
after the reviewer comments on the writer", would not terminate; contradicts GF-12 on that example).

**GF-10 Multiplicity in one step.** **Silent**: when several groups of a node are satisfied in one step, GF-7's "OR"
does not say whether the node runs once or once per satisfied group. Readings **M-once** and **M-per-group**. One
"any" group with several edges taken in one step contributes one run under both (GF-6: a group is satisfied or not).

**GF-11 Steps (a restriction of the word model, not a documented rule).** The word is a sequence of rounds, so every
reading runs in synchronous steps: the next step's nodes are chosen when every node of the current step has
completed. UG cell 15 says B "executes as soon as either C1 or C2 completes", with the printed text "(whichever
finishes first)", which promises activation on the fastest completion; the words cannot express a node starting
while another node of its step still runs. Every count is reported with this restriction: **W: synchronous steps**.
Fan-outs run in one step (UG cell 5: "fans out to editor1 and editor2 simultaneously"; API `GraphFlow`: "parallel
fan-out, ... join patterns").

**GF-12 Termination.** The run completes when no node is ready after a step. Cite: UG cell 2 ("completes execution
when no nodes are left to execute"). Documented.

**GF-13 Validity: cycles.** Every cycle must contain a conditional edge, otherwise `ValueError`. Cite: API
`DiGraph.has_cycles_with_exit` ("validate that each cycle has at least one conditional edge ... Raises: ValueError –
If there is a cycle without any conditional edge"); API `GraphFlow` ("Raises: ValueError – ... if graph validation
fails (e.g., cycles without exit)"; "Loops are permitted as long as there is a condition that eventually exits the
loop"). Documented. A self loop is a cycle of length one.

**GF-14 Validity: a start node exists.** A graph without source nodes needs an entry point. Cite: UG cell 10 comment.
Documented.

**GF-15 Bound.** The interpreter runs at most B steps (and V occurrences per node if set); if a node is still ready,
the end state is *bound exhausted*. A tool rule mirroring the adapter (Section 5).

### 4.1 The family R

R = {C-node, C-group, C-sticky} x {M-once, M-per-group} x {E-entry, E-all} x {G-own, G-step-end}, with the
resolutions of GF-5a, GF-7, GF-8 and the restriction GF-11: 24 readings, named by their choices, for example
R(C-node, M-once, E-entry, G-own). Dimensions that cannot matter for a workflow collapse: E only when an entry point
is set and another source node exists; M only when a node has two or more groups; G only in steps with two or more
occurrences and conditional edges; C only when a node runs twice.

Candidates not in R: C-firings, C-never (GF-9); AND of groups (GF-7); node activation ignored, or overriding
explicit groups (GF-8); a default self edge as its own group (GF-5a); asynchronous activation (GF-11, outside W).

### 4.2 Does every reading satisfy every documented obligation?

| obligation | readings involved | holds for every value? |
|---|---|---|
| GF-1 | none | yes, structural |
| GF-2, documented part (sources run first; the entry point runs first) | E | yes: both E-entry and E-all run the entry point, and with no entry point both run all sources |
| GF-3/GF-4, documented part (one speaker: its own message) | G | yes: in a step with one occurrence the last message of the step is the speaker's own |
| GF-5, GF-5a as resolved | C, M | yes: all readings use the same groups, the self edge included |
| GF-6 ("all edges ... satisfied", "any single edge") | C | yes: every C reading counts distinct edges, never repetitions |
| GF-7 as resolved (OR) | M | yes: M-once and M-per-group both run the node when some group holds |
| GF-8 as resolved | none | yes, same table of group conditions |
| GF-12 (termination when nothing is ready; the sequential example terminates) | C | yes: C-node and C-group clear credit; C-sticky reconsiders a node only after a new edge into it, so a leaf of a chain is not reconsidered |
| GF-13, GF-14 (validity) | none | yes, applied before running |
| UG cell 15 "as soon as ... whichever finishes first" | — | not satisfied by any reading: this is the W restriction GF-11, reported with every count |

### 4.3 Interpreter state and rule trace

State per node t and group g: the credit set c[t][g] of edges of g taken and not consumed; per node, its visit
counter; under C-sticky, the set of nodes with a new incoming edge in the last step. Step k selects, for every node t
with a satisfied group, one occurrence (M-once) or one per satisfied group (M-per-group); C-node clears c[t][*] and
C-group clears c[t][g] for the satisfied g at selection. The occurrences receive their answers; under G-own each
speaker's edges are evaluated on its own message, under G-step-end on the message that arrived last in the step;
every taken edge e into t adds e to c[t][group(e)]. Start nodes are selected in step 1 by GF-2. The run completes
when a step selects nothing (GF-12) and is cut by GF-15.

Rule trace: for every round each interpreter records, per node t, the rule instances that decided whether t occurs
and how often: GF-2 (start), GF-5/GF-5a (group membership), GF-6 + GF-9 (which group is satisfied), GF-7 (OR),
GF-8 (default group condition), GF-10 (multiplicity), GF-3/GF-4 (which edges were taken, with the message used), and
for the end GF-12 or GF-15.

Worked example: S -> P, P -> Q, Q -> P if "c", Q -> E if not "c" (P's default group {S->P, Q->P}, "all"), entry S.
Step 1 S; S->P taken, c[P] = {S->P}; P's group also needs Q->P, so nothing is ready; complete after one step, under
every reading. With `activation="any"` on P (GF-8): step 2 P, step 3 Q; if Q answers "c", step 4 P (C-node: P is
satisfied by the new Q->P alone).

### 4.4 Outcomes for one instance

Instance: (engine version, workflow W in canonical form up to isomorphism, answer assignment A: (node, visit) ->
representative, order choice O: one arrival permutation per round). The engine run gives the word w and end state e.

- **allows**: reading r allows (w, e) iff the interpreter r, run on W with answers looked up in A by (node, visit) and
  with the arrival orders O, produces exactly w and e. If r reaches an occurrence that A does not define, r does not
  allow w (it visits something the engine did not). Visit numbers of one node inside one round follow the round's
  arrival order on both sides, so under M-per-group the k-th arriving occurrence of D in a round is visit v+k in the
  engine and in r.
- **first difference** d_r: the first round index k at which w and r's word differ, comparing rounds as sequences
  (GraphFlow keeps the order inside rounds); END if all rounds agree and the end states differ. Readings are ordered
  by d_r, END last.
- **violated predicate** at d_r = k. For a node n the predicate P_r(n, k) is "n occurs in round k exactly m times",
  with m computed by r. First the two rounds are compared as multisets:
  - if they differ, the violated occurrence is that of the node whose multiplicity differs, the smallest node name
    first (then the lowest visit number among its occurrences that differ); the violated predicate is P_r(n, k) for
    that node, which r computes and the engine's count contradicts (n ran where or as often as r says it must not, or
    n is missing). Its deciding rules are attributed (below). Example: rounds [A, B, C] in w and [B, A, D] in r
    differ first at place 1, but A and B have the same multiplicity on both sides; the violated predicate is P_r(C, k)
    (C before D by name), not one about A or B;
  - if they agree and only the order differs: in GraphFlow the order inside a round is the forced arrival order O on
    both sides, so the forcing failed and the instance is a *tool error*, not a divergence.
  At END the predicate is "some node is ready after the last step" (GF-12 versus GF-15). Its deciding rules are GF-12
  or GF-15 together with the rules that fixed the readiness: when the reading completes, the activation rules of every
  node in its last step (no node is ready); when the reading is cut by the bound, those of its ready nodes. The
  counterfactual test applies to the silent ones as for a count. Class: the engine cut by the bound where the
  reading completes is *extra run* (the engine had a node ready); the engine complete where the reading is cut is
  *early stop*. Effect on the study (labelled "any" space, B=6, identity orders): count-attributed GF-8: 3,363 -> 0
  workflows from 0.7.5 to fix commit C1, while GF-8 stays among the readiness rules behind an end-state difference in
  736 C1 workflows (566 diverges (resolution), 506 unresolved at the end state, 40 unresolved by a count; overlapping).
- **deciding rules** D_r(n, k): the rule instances of r's trace that fix P_r(n, k): GF-2 for a start; otherwise
  GF-3/GF-4 for every edge into n taken or not taken since n's credit was last cleared, GF-5/GF-5a, GF-6, GF-7, GF-8,
  GF-9 and GF-10. A silent rule s is in D_r(n, k) only if the reading r' that differs from r only in s's choice (for
  GF-9 the credit choice C-node / C-group / C-sticky, for GF-10 M-once / M-per-group, for GF-2 E-entry / E-all, for
  GF-3/GF-4 G-own / G-step-end), run on the same instance, computes a different count for P_r(n, k) (counterfactual
  test). The collapse conditions of Section 4.1 are necessary for this (GF-9 can matter only if n ran before, GF-10
  only if two or more groups of n are satisfied in step k, and so on) but are not used as the test.
- **status of a reading's difference**: *documented* if every rule in D_r(n, k) has status documented; *resolution* if
  D_r(n, k) contains a resolution of contradictory documentation and no silent rule; *silent* if D_r(n, k) contains a
  silent rule (whatever else it contains). A documented rule taking part is not enough: a predicate fixed jointly by
  a documented rule and a silent one is not a documented obligation.
- **outcome when no reading allows w**: let d* be the latest first difference over R and R* the readings attaining
  it. *diverges* if every r in R* has status documented, attributed to the documented rules of the D_r(n, k); *diverges
  (resolution)* if every r in R* has status documented or resolution and at least one has resolution, reported in
  its own column with the resolutions named; otherwise *unresolved* (some r in R* has status silent: R does not
  contain the reading that would allow w, so R is incomplete; or the readings of R* disagree). The report names, for
  every r in R*, o, the violated predicate and D_r(n, k) with statuses. Mixed status inside one D_r(n, k) is never
  *diverges*: documented + silent is *silent*, so the instance is *unresolved*; if some reading of R allows w, the
  instance is *interpretation-sensitive* before attribution is reached.
- The other outcomes are as in the README: *conforms* (every r allows), *interpretation-sensitive* (some do; the set
  is recorded).

Silence rate: interpretation-sensitive instances over accepted instances, instances as defined above, each arrival
order its own instance (under G-step-end the order changes which messages decide the edges, so instances that differ
only in the order can have different outcomes); second column per workflow W (W counts if any of its instances is
interpretation-sensitive). Reported per version and bound, with
"W: synchronous steps".

## 5. Bounds and how they are enforced

- Rounds: (code) the manager's turn counter increments once per completed step. From 0.7 the engine checks its ready
  queue before `max_turns`; before 0.7 it checks `max_turns` first and completes only by selecting its stop agent, so
  with `max_turns=B` a run whose queue is empty after exactly B steps would end as "Maximum number of turns" there and
  as complete from 0.7. The adapter therefore sets `max_turns=B+1` (user `max_turns` is rejected, R2) and cuts the run
  in `select_speaker` when the engine selects a speaker for step B+1 (end state bound exhausted); a run in which the
  engine selects no speaker, or only its stop agent, completes. B is the number of rounds in the word and the end
  state after B steps is decided by readiness in every version.
  (code) The constructor rejects a cyclic graph that has neither a termination condition nor `max_turns`; setting
  `max_turns` also satisfies that.
- Visits: optional bound V per node, enforced by the adapter in `select_speaker` (instrumentation point 6).
- Default: B = 6, V unset.

## 6. Pruning

No pruning. A candidate key for later use, valid only for memoising outcome counts (every instance a pruned subtree
stands for must still be counted): (engine: per node and group the remaining counters, the "any" enqueued flags, the
triggered groups, the ready queue as a multiset; per reading in R: its credit sets, its pending ready multiset and
its new-arrival set; per node the remaining visits if V is set; the remaining rounds).
Why visit numbers can be left out (argument): engine and interpreters use visit numbers only to look up answers by
(node, visit); the enumeration chooses answers freely for every new occurrence from a fixed alphabet; so the map that
shifts each node's visit numbers by the difference of the two states' counters is a bijection between the
continuations of two states with equal keys, and it preserves rounds up to that renaming, end states and outcomes.
The key must be validated against unpruned runs before use.

## 7. Order-erasure check

Question: does the continuation after a round depend on the arrival order inside it?

Method (`smoke/graphflow/order_check.py`, `gfsmoke.py`). For each workflow, enumerate depth first every answer per
occurrence (alphabet of Section 2) and every arrival order of every round (permutations that keep same-node
occurrences in visit order), with the gates of Section 3; no pruning; run cap 20,000 per workflow. For each run, look
up the run with the same answer per occurrence and the identity order in every round; if order does not matter that
run is in the enumeration and has the same order-erased word and end state. A missing lookup, a different
order-erased word or a different end state witnesses dependence. Separately counted: workflows in which the engine's
list order of a later round follows the arrival order. A workflow whose exploration hit the cap has not been checked
under every order: its depth-first enumeration fixes the early rounds' orders first and drops later alternatives.

Controls:
- `ctl_two_chains`, `ctl_branch_pair`: the next round's list order must follow the arrival order; the check reports
  list-order differences and no dependence.
- Stub mutant (`ORDER_MUTANT=A`): one stub answers differently when it arrives first; 3 dependent runs reported. This
  plants the dependence in an answer, not in the engine.
- Engine mutant (`ENGINE_MUTANT=firstmsg`): answers fixed, the manager evaluates every response of a multi-occurrence
  round on the content of the response that arrived first. Reported: on the documentation examples, dependence in
  `ug_ex2_groups_any` (388 of 862 runs) and `ctl_branch_pair` (3 of 12 runs); on the 4-node default space, 28
  dependent workflows (32 runs). Same counts on 0.7.5 and 0.6.2. Without the mutant, the same spaces report 0.

Spaces (start S, P, Q, leaf E; out-edges of S, P, Q to a subset of {P, Q, E}, all conditional with keyword `c<target>`
or all unconditional; entry S; E reachable from S; "any": `activation="any"` on a nonempty subset of the nodes with
two or more incoming edges; groups: one node with two or more incoming edges gets its incoming edges split into two
named groups, conditions in {all, any}^2).

| version | space | B | accepted | runs | runs with a round of ≥ 2 occurrences | truncated | dependent | list order follows arrival |
|---|---|---|---|---|---|---|---|---|
| 0.7.5 | documentation examples (16, 3 rejected) | 6 | 13 | 2,631 | 2,602 (98.9%) | 0 | 0 | 0 |
| 0.7.5 | 4-node default | 6 | 1,446 of 2,760 | 4,454 | 380 (8.5%) | 0 | 0 | 0 |
| 0.7.5 | 4-node "any" | 6 | 3,718 of 8,176 | 11,807 | 314 (2.7%) | 0 | 0 | 0 |
| 0.7.5 | 4-node groups | 4 | 14,232 of 30,656 | 3,784,964 | 3,613,752 (95.5%) | 48 | 0 | 1,296 |
| 0.6.2 | documentation examples (16, 3 rejected) | 6 | 13 | 2,631 | 2,602 (98.9%) | 0 | 0 | 0 |
| 0.6.2 | 4-node default | 6 | 1,594 of 2,760 | 4,814 | 380 (7.9%) | 0 | 0 | 0 |
| 0.6.2 | 4-node "any" | 6 | 4,382 of 8,176 | 13,545 | 314 (2.3%) | 0 | 0 | 0 |
| 0.6.2 | 4-node groups | 4 | 16,680 of 30,656 | 3,868,910 | 3,674,884 (95.0%) | 48 | 0 | 1,440 |

Counts exclude the two controls. The documentation-example counts and the dependence counts agree on both versions;
the accepted counts differ because 0.6.2 rejects fewer workflows. Truncated: 48 workflows of the groups space per
version hit the cap; they were checked only on the orders their first 20,000 runs reached, so for them the result is
"no dependence found among the runs made", not "no dependence". Few runs of the 4-node spaces have a round with two or more occurrences (one entry node; joins often never fire), so
the documentation examples and the groups space carry most of the evidence.

Result: no dependence on the arrival order in any completed exploration (and none among the runs of the 48 truncated
ones), on the versions in the table. The engine's
list order of later rounds does follow the arrival order (controls). Argument from the code (not a proof):
`update_message_thread` processes one response at a time; its effects are counter decrements, flag settings and
appends to the ready queue; decrements and flags commute, the appends only order the next list; conditions are
evaluated on the response's own message.

Decision. Engine side: the arrival order inside a round does not influence the order-erased continuation on 0.7.5
and 0.6.2 within the bounds above; on any other version the order is kept and the check is run first. Specification
side: under G-step-end (in R) the continuation depends on the order by definition. Therefore the tool keeps the
arrival order as part of the instance and of the word for GraphFlow, and enumerates all orders; erasure would become
possible for versions in the table only if G-step-end left R.

## 8. Smoke run: the documentation examples on the real engine

`smoke/graphflow/docs_examples.py`, engine 0.7.5, `AssistantAgent` with one `ReplayChatCompletionClient` per agent
(no model, sockets blocked). Each example is built as the documentation builds it.

### 8.1 Observed rounds

| example | replayed answers | rounds | end |
|---|---|---|---|
| UG Sequential Flow (cell 3) | | [writer] [reviewer] | complete |
| UG Parallel Flow with Join (cell 6) | | [writer] [editor1, editor2] [final_reviewer] | complete |
| UG Message Filtering (cell 8; outside the fragment, R1) | | [researcher] [analyst] [presenter] | complete |
| UG Conditional Loop + Filtered Summary (cell 10) | reviewer: "needs work", "APPROVE" | [generator] [reviewer] [generator] [reviewer] [summary] | complete |
| UG Example 1 (cell 13) | B: "CONTINUE", "STOP" | [A] [B] [C] [B] [E] | complete |
| UG Example 2 (cell 15) as written | | — | `ValueError: A termination condition is required for cyclic graphs without a maximum turn limit.` |
| UG Example 2 with `MaxMessageTermination(20)` added | B: "PROCESS", "DONE" | [A] [B] [C1, C2] [B] [E] | complete |
| UG Example 3 (cell 17) | | [A, C, B] [D, D] | complete |
| API GraphFlow "Sequential Flow" | | [A] [B] [C] | complete |
| API GraphFlow "Parallel Fan-out" | | [A] [B, C] | complete |
| API GraphFlow "Conditional Branching" as written | | — | `TypeError: AssistantAgent.__init__() missing 1 required positional argument: 'name'` |
| same, agents named A, B, C | A: "yes" / "no" | [A] [B] / [A] [C] | complete |
| API GraphFlow "Loop with exit condition", agents named | B: "revise", "APPROVE" | [A] [B] [A] [B] [C] | complete |
| API DiGraphBuilder "Conditional Branching" | A: "keyword1" | [A] [B] | complete |
| API DiGraphBuilder "Loop: A → B → A or B → C" | | — | `ValueError: Graph must have at least one start node` |
| API DiGraphBuilder "Loop with multiple paths ... A → B → C → B" | | — | `ValueError: Graph must have at least one leaf node` |
| API DiGraphBuilder "... any activation condition: A → B → (C1, C2) → B → E(exit)" | | — | `ValueError: Node 'B' has a mix of conditional and unconditional edges.` |

The API DiGraphBuilder examples use the names `GraphBuilder` and `Graph`, which `autogen_agentchat.teams` does not
export at 0.7.5; the smoke run uses `DiGraphBuilder` and `GraphFlow`.

Hand check against R (the interpreter is not written yet): every completed example is allowed by every reading,
except UG Example 3, where D occurs twice in one round: allowed by M-per-group, not by M-once (interpretation-
sensitive). UG Example 1's second run of B follows GF-7's resolution.

### 8.2 Engine validity rules seen

| engine rule (error text) | documented? |
|---|---|
| every cycle has a conditional edge (`Cycle detected without exit condition`) | yes, GF-13 |
| a start node exists (`Graph must have at least one start node`) | yes, GF-14 |
| a leaf node exists (`Graph must have at least one leaf node`) | not in UG or API as read; an API example violates it |
| no node mixes conditional and unconditional out-edges | not in UG or API as read; an API example violates it |
| a cyclic graph needs a termination condition or `max_turns` | not in UG or API as read; UG Example 2 violates it |

### 8.3 Documentation defects

1. UG cell 12 states AND for groups, against the OR of cells 13, 17 and 18 (GF-7).
2. UG Example 2 raises `ValueError` as written (cyclic graph without a termination condition).
3. API GraphFlow examples "Conditional Branching" and "Loop with exit condition" construct `AssistantAgent` without
   the required `name`.
4. API DiGraphBuilder examples use `GraphBuilder`/`Graph`, and three of them are rejected by the engine (8.1).
5. API `DiGraphEdge.activation_group` is shown with default `''` while its description says the default is the
   target node name.
6. A default self loop on an "all" node with another default incoming edge can never fire (GF-5a), although loops are
   presented as permitted (GF-13).

## 9. Smoke artefacts

`smoke/graphflow/gfsmoke.py` (stubs, gates, projection, controls), `order_check.py`, `doc_specs.py` (documentation
examples as workflow specs, plus the two controls), `docs_examples.py` (replay-client run), `run_space.sh`,
`run_checks.sh`. Python 3.13.5; runs pinned to 16 cores; `PYTHONHASHSEED=0`.

## 10. Emitter template (pytest, in the style of AutoGen's own GraphFlow tests)

```python
@pytest.mark.asyncio
async def test_graphflow_<instance_id>() -> None:
    """<outcome> under <reading>: <deciding rule id> (<document>, <section>, read <date>): "<quoted text>"."""
    # one replay client per agent; replies in visit order, from the instance's answer assignment
    agents = {
        "<node>": AssistantAgent("<node>", model_client=ReplayChatCompletionClient([<answers of node by visit>])),
        ...
    }
    builder = DiGraphBuilder()
    for agent in agents.values():
        builder.add_node(agent)                     # activation="<any>" where W says so
    builder.add_edge(agents["<src>"], agents["<tgt>"], condition=<condition>, ...)  # one line per edge
    flow = GraphFlow(participants=builder.get_participants(), graph=builder.build(), max_turns=<B>)
    result = await flow.run(task="task")
    speakers = [m.source for m in result.messages if m.source != "user"]
    assert <expected_check>
```

`<expected_check>` is the expected word under the cited rule: the exact speaker sequence when every round has one
occurrence; otherwise `Counter` comparisons of consecutive segments whose lengths are the round sizes (arrival order
inside a round is not forced in the emitted test, so a multi-occurrence round is compared as a multiset). Disposition
of order-sensitive instances: an instance is emitted only if its expected word, with the order inside rounds
erased, is the same for every arrival order of its rounds (on the versions of Section 7 the engine side is
order-insensitive, so this depends on the reading); an instance whose expected word depends on the order (under
G-step-end) is not emitted as a test and is listed in the report with the command that replays it under the
adapter's forced order. The end state is asserted on `result.stop_reason`.
