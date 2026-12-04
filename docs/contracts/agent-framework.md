# Contract: Agent Framework workflows

Framework: the workflow engine of Microsoft Agent Framework (`agent_framework._workflows`). Pinned:
agent-framework-core 1.26.0, the latest release on PyPI on the date read; Python 3.13.5. The package has no separate
documentation page for the workflow engine, so the documentation is its docstrings. The specification rules
(Section 4) cite docstrings only, except AF-7, the tool bound, which mirrors the adapter. The adapter contract
(Sections 1-3, 5, 7) also uses the engine code (`_runner.py`: `run_until_convergence`, `_run_iteration`;
`_edge_runner.py`: `SingleEdgeRunner`, `FanInEdgeRunner`; `_workflow.py`: `_run_workflow_with_tracing`) and runs of
the engine with stub executors; statements from there are marked **(code)** or **(run)**. Paths below are relative
to `agent_framework/_workflows/` in the 1.26.0 wheel.

**How to read this contract.** Section 0 lists the sources; Sections 1-3 define the supported fragment, the answer
alphabet and how the engine's activity is projected to words; Section 4 states the documented rules with citations
and status and the family R of readings; Sections 5-6 give the bounds and the pruning; Section 7 records the smoke
runs, the campaign and the engine shapes; Section 8 is the emitter template. Terms are those of [docs/model.md](../model.md).

## 0. Sources

| Id | Document | Version | Read |
|---|---|---|---|
| WB | `_workflow_builder.py`: `WorkflowBuilder.__init__`, `add_edge`, `add_fan_in_edges` docstrings | 1.26.0 | 2026-12-04 |
| WF | `_workflow.py`: `Workflow` class docstring | 1.26.0 | 2026-12-04 |
| ED | `_edge.py`: `Edge`, `FanInEdgeGroup`, `SwitchCaseEdgeGroup` docstrings | 1.26.0 | 2026-12-04 |
| RN | `_runner.py`: `RunnerImpl._run_iteration` docstring (a private method) | 1.26.0 | 2026-12-04 |

## 1. Supported fragment

Accepted:
- Every node is an executor: a `FunctionExecutor` over an `async` stub supplied by the adapter (Section 3), declared
  with input and output type `object`, so no message is dropped for its type.
- Exactly one entry node, the start executor of `WorkflowBuilder(start_executor=...)`.
- An edge without an explicit group is one `add_edge(src, dst, condition)`. Its condition is `None`
  (unconditional) or a label of the router `src`, evaluated on the label carried by the message.
- An explicit group with rule "all" and at least two edges, all unconditional and from distinct sources, is one
  `add_fan_in_edges([srcs], dst)`.
- A node may have any number of single edges and fan-in groups. Several single edges into one node are independent
  ("any"); W writes them with node activation "any".
- Self loops and cycles (the engine only warns, `_validation.py:404-411` **(code)**).

Rejected before running (outcome *rejected*):

| Rule | Reason |
|---|---|
| AF1 | not exactly one entry node |
| AF2 | a condition that is not a label of its source; an unconditional single edge from a router |
| AF3 | two edges with the same source and target (the engine rejects them, `_validation.py:195` **(code)**) |
| AF4 | an explicit group that is not "all", has fewer than two edges, or has a conditional edge (the engine's fan-in takes no condition) |
| AF5 | several single edges into a node whose node activation is "all" (that is a fan-in in this fragment) |
| AF6 | the engine's builder rejects the workflow (for example a node not reachable from the start) |

Declared restrictions, reported with every count: **W: one entry executor**; **W: fan-in edges unconditional**;
**W: one run per Workflow instance** (every engine run builds a fresh instance; WF states that state persists across
`run()` calls, see S1 in Section 7); **W: one message per occurrence** (every executor sends exactly one message;
an executor that completes without sending is outside W, see S3 in Section 7).

## 2. Condition language and answer alphabet

The answer of a router occurrence is one of its labels, chosen by the chooser. A plain node has the single answer
`None`. A message is the token `(node, visit, answer, superstep)`; a single edge with condition `label(l)` routes it
iff `answer == l`.

## 3. Events, rounds, words and forced order

Supersteps **(code)**: the start executor runs in the first superstep on the run's input (`_workflow.py`, the entry
message, and WB `max_iterations`). In each later superstep the runner drains the messages sent in the previous one
and delivers them source by source, in the order in which the sources first sent (`_runner.py:212-235`); a target
runs inside the delivery. A fan-in buffers each message under its source and runs its target once every source has
a buffered message, with all buffered messages as one list, then clears the buffer (`_edge_runner.py:472-488`,
`552-554`). The run ends when a superstep leaves no message (`_runner.py:179`).

Stubs and forcing: every stub, on entry, derives its superstep from the tokens it received (one more than the
latest sender's superstep) and its cause from their senders, counts its visit, asks the chooser for its answer and
waits at its gate. The driver waits for loop quiescence (`orchestra.stub.quiescent`) and releases one pending
occurrence, the one the chooser picks; the released stub sends its token and returns. The order of releases is the
instance's completion order. Within a superstep, the engine serialises deliveries to one executor
(`_executor.py:207-210`), so visit v+1 of a node arrives only after visit v completed.

Word: one event per superstep. Event 0 is the kickoff with the start executor's occurrence. Event k (k >= 1) has
the cause `("step", k-1, deliveries)`, where deliveries is the sorted list of (node, sorted source nodes) of its
occurrences, and the round of its occurrences. Rounds are compared as multisets (`erase_order`): the arrival order
inside a superstep is the engine's scheduling, which RN leaves open ("in any order"). The cause records which source
nodes each occurrence received; for a fan-in target that is the multiset of the buffered messages' senders.

End states: **complete** when `Workflow.run()` returns, with the value: the messages left in fan-in buffers, as the
sorted list of (target, sorted source nodes), or none; **bound** when a cut by Section 5 happens; **crash** when the
engine raises, the run times out or the loop does not become quiescent. The buffers are read from the engine's runner
after the run (a private attribute, an instrumentation point). A projection whose supersteps are not contiguous is
inconclusive (a tool error).

## 4. Specification S_AgentFramework (from the docstrings)

| Id | Status | Rule | Citation |
|---|---|---|---|
| AF-1 | documented | The start executor runs first, on the run's input. | WB `__init__`, `max_iterations`: "The first iteration is the initial run of the start executor, and each subsequent iteration is a superstep." |
| AF-2 | documented | Supersteps: an executor runs when it receives messages; messages sent in a superstep are delivered at its end. | WF: "a Pregel-like model, running in supersteps until the graph becomes idle"; "Is invoked when it receives messages from connected edge groups"; "Messages between executors are delivered at the end of each superstep". |
| AF-3 | documented | A single edge routes every message of its source whose condition holds; no condition means always. | WB `add_edge`: "Messages sent by the source executor will be routed to the target executor"; condition "determines whether the edge should be traversed". ED `Edge`: "When omitted, the edge is unconditionally active." |
| AF-4 | documented | A fan-in runs its target only once all sources have sent, with the list of their messages; every message of a source is buffered for the target. | WB `add_fan_in_edges`: "the target executor will only be executed once all source executors have completed"; "The target executor will receive a list of messages aggregated from all source executors." ED `FanInEdgeGroup`: "Downstream executor that receives every message emitted by the sources." |
| AF-4s | silent | Whether a fan-in fires at the first delivery that completes it, its later messages starting the next batch (F-eager), or once per superstep with every message delivered in it (F-batch). | not stated in WB or ED |
| AF-5 | documented (internal docstring) | One invocation per delivered message; messages of one source in the order sent; across sources in any order (the instance's order). | RN (`_runner.py:194-197`, the docstring of the private method `_run_iteration`): "Multiple messages from a source to the same target are delivered in the order they were sent." "Multiple messages from different sources to the same target can be delivered to the target one at a time in any order". A code comment, `_executor.py:209`: "this lock guarantees the executor processes them one at a time". |
| AF-6 | documented | The run ends when no message is delivered. | WF: "until the graph becomes idle" |
| AF-7 | documented | Tool bound: B supersteps, V occurrences per executor. | mirrors the adapter (Section 5) |

Statuses. AF-5 rests on an internal docstring (RN, a private method) and a code comment, not on a public docstring.
The step to one invocation per message is an inference: AF-2 says an executor "is invoked when it receives messages",
and RN says messages to one target are delivered "one at a time"; together they give one invocation per delivered
message. The counts that depend on AF-5 are those of a node that receives two or more messages in one superstep:
every instance in which a node has several single edges taken in the same superstep, or a single edge and a fan-in
that fires in the same superstep (among the checks `any_join`, `mixed_join` and the node `a` of `double_source`; in
the generated spaces every such instance, including the double-run node of the four S2 workflows of k5e6p). Without
AF-5, a reading with one invocation per superstep would enter R, and these instances could become
interpretation-sensitive.

AF-4's "will only be executed once all source executors have completed" states a prerequisite, which the engine meets;
it does not promise that the target runs. AF-4's paraphrase is "buffered for the target", not "reaches the target":
ED's "receives every message emitted by the sources" describes the parameter, not when the messages arrive. The
documentation is silent about a source that completes without sending (S3, outside W).

### 4.1 The family R

R = {F-eager, F-batch}. Excluded readings, each contradicting a documented rule: a fan-in satisfied by several
messages of one source (AF-4, "all source executors"); one invocation for several messages delivered in one
superstep (AF-5, "one at a time"); fan-in buffers cleared at the end of a superstep (AF-4, every message buffered
for the target). The end
value of a complete run is the stranded buffers under the reading; its rules are AF-6 and, when there are stranded
messages, AF-4 and AF-4s. Rule traces record, per superstep and node, AF-2 plus AF-3 and AF-5 for a node with single
edges and AF-4 and AF-4s for a node with a fan-in.

## 5. Bounds

B supersteps and V occurrences per executor. An occurrence that would be in superstep B+1, or visit V+1 of its node,
cuts the run with end state bound; the word keeps the supersteps before the one it would be in. The engine's own
limit (`max_iterations`) is set far above B and never reached.

## 6. Pruning

None.

## 7. Smoke, campaign and engine shapes

Smoke (**run**, B=6, V=2, `studies/agent_framework/smoke.py`): three docstring examples (chain, fan-out then fan-in,
switch; the fan-in example is made reachable by a start that fans out, since the builder rejects it as written) and
seven checks; 48 runs, all classified: 37 conforms, 6 interpretation-sensitive, 5 bound exhausted, no tool error, and
no divergence under either accepted reading of R.

Campaign (**run**, B=6, V=2, all answers and completion orders; tables in
`studies/agent_framework/results/TABLES.md`): the generated spaces k3 (974 workflows), k4e4 (2,193) and k5e6p (250
plain executors, up to 6 edges; the smallest space in which one executor runs twice in a superstep and feeds a
fan-in) show no divergence under either accepted reading of R (F-eager, F-batch), no tool error and no spec
defect. The only interpretation-sensitive instances are those of S2 below (4 workflows of k5e6p, 1 of the checks);
in every one the engine's word is allowed by F-eager only. The emitted tests of the S2 cases pass on the engine, and
a test emitted from the same instance with the F-batch expectation fails (`studies/agent_framework/results/NOTES.md`).

Engine shapes found by reading the code:
- **S2** (in W): a source that runs twice in the superstep of the other source. When the other source completes
  first, the fan-in fires with one message of the double source and the second stays in the buffer to the end
  (**run**: interpretation-sensitive, allowed by F-eager only). This is a design choice in an area the documentation
  leaves silent (AF-4s), not a divergence: the stranded message stays buffered for the target, as AF-4 states.
- **S1** (outside W, probe `studies/agent_framework/probes.py`): a fan-in behind a switch. The first `run()` leaves
  one message in the buffer; a second `run()` on the same instance takes the other branch, and the target receives
  the first run's message with the second's (**run**). This is a documented design choice: WF states that "states are
  preserved across calls to `run`" and that independent runs need separate instances (`_workflow.py:286-287`), and
  a code comment says that "state and pending work persist across `run()` calls" on purpose (`_workflow.py:585`).
  The `build()` docstring's "Workflows can be reused multiple times" (`_workflow_builder.py:766`) is loose wording
  next to these.
- **S3** (outside W, same probe): a fan-in source that completes without sending. The target never runs and the run
  ends idle (**run**). AF-4 states a prerequisite for the target to run, which holds here; the documentation is
  silent about a source that never sends. Not a divergence.

**Documentation defect in a documentation example (the one reportable item).** The code example of the
`add_fan_in_edges` docstring (`_workflow_builder.py:553`), run as written, is rejected by the builder:
`GraphConnectivityError`, `prod_2` is unreachable from the start executor `prod_1` (the reachability check,
`_validation.py:317`) (**run**; reproduction: `studies/agent_framework/probes.py`, function `doc_fan_in_example`).
The fix is in the example: a start executor that reaches both producers. It is not an engine defect.

W would need a run count (S1) and an answer that sends nothing (S3) to cover the two shapes outside W
([docs/notes/agent-framework-w-extension.md](../notes/agent-framework-w-extension.md)).

## 8. Emitter template

`orchestra.emit` template `agent_framework`: one test per minimal case. It builds the workflow with
`WorkflowBuilder` from plain `FunctionExecutor`s that record (superstep, executor, senders) and wait at a gate, as the
adapter's stubs do, releases the gates in the instance's completion order, and asserts per superstep the multiset of
(executor, senders), the end (the run returns, or it is still running where the expected word is cut by the bound)
and, for a complete run, the messages left in fan-in buffers (read from the runner, which has no public accessor).
Because the test forces the completion order, every case is emitted, whether or not its expected word depends on the
order.
