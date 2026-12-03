# Contract: CrewAI Flow

Framework: CrewAI `Flow` (`crewai.flow.flow`). Pinned: crewai 1.15.47, the latest release on PyPI on the date read
(uploaded 2026-11-30); Python 3.13.5. The specification rules (Section 4) are written from the documentation only.
The adapter contract (Sections 1-3, 5, 7) also uses the engine source of 1.15.47
(`crewai/flow/runtime/__init__.py`: `kickoff`, `kickoff_async`, `_open_flow_scope`, `_execute_start_method`,
`_execute_method`, `_execute_listeners`, `_find_triggered_methods`, `_condition_met`, `_execute_single_listener`) and runs of the engine with stub methods; statements from
there are marked **(code)** or **(run)**.

**How to read this contract.** It fixes, for one framework, everything an adapter and a specification need and
where each statement comes from. Section 0 lists the sources; Sections 1-3 define the supported fragment, the
answer alphabet and how the engine's events are projected to words; Section 4 states the documented rules with
their citations and status and the family R of readings; Sections 5-6 give the bounds and the pruning; Section 7
records the smoke runs and the order check; Section 8 is the emitter template. The adapter and the specification
of this contract are not implemented yet. Terms are those of [docs/model.md](../model.md).

## 0. Sources

| Id | Document | URL | Version | Read |
|---|---|---|---|---|
| FL | "Flows" (Core Concepts) | https://docs.crewai.com/v1.15.47/en/concepts/flows.md (byte-identical to the unversioned https://docs.crewai.com/en/concepts/flows.md on the date read) | 1.15.47 | 2026-12-01 |
| ST | "Mastering Flow State Management" (Guides) | https://docs.crewai.com/v1.15.47/en/guides/flows/mastering-flow-state.md | 1.15.47 | 2026-12-01 |
| CL | Changelog | https://docs.crewai.com/en/changelog.md (top entry v1.15.47, Nov 30, 2026) | — | 2026-12-01 |

Section names below are FL's headings unless stated.

## 1. Supported fragment

Accepted:
- A `Flow` subclass whose methods are decorated by `@start()` (unconditional, one or several), `@listen(x)` where x is
  a method or a router label, `@router(m)`, and `@listen(or_(...))` / `@listen(and_(...))` over methods and labels,
  **not nested**.
- Router labels declared with `@router(m, emit=[...])` or a `Literal[...]` return annotation (FL "Router": "Declare a
  router's labels so tools can see its branches"). The declared labels are the router's answer alphabet.
- Methods are `async def` stubs supplied by the adapter (Section 3); they return the chosen answer and touch no state.
- One `kickoff_async()` per flow instance (FL "Adding Agents to Flows" uses `flow.kickoff_async(...)`).

Rejected before running (outcome *rejected*):

| Rule | Reason |
|---|---|
| C1 conditional starts `@start("method_or_label")` or `@start(callable)` | out of scope (FL "@start()") |
| C2 routers or listeners that read `self.state` | routing must be determined by the chosen answers |
| C3 `@persist`, resumption, `restore_from_state_id` | out of scope (FL "Flow Persistence") |
| C4 methods that raise | out of scope |
| C5 crews, agents, LLM calls, tools, memory, `@human_feedback`, streaming | out of scope; no model calls |
| C6 a router without declared labels, or returning an undeclared label | the alphabet must be finite and known |
| C7 a label equal to a method name | the documentation does not say which one `@listen("x")` means |
| C8 `@listen(router_method)` (a router by method name rather than by its labels) | silent (CF-8) |
| C9 more than one trigger decorator on one method | not documented |
| C10 nested `or_`/`and_` | silent (CF-6); the workflow model has no nested activation conditions |

## 2. Condition language and answer alphabet

- Router r: the alphabet is r's declared label set; one label per visit; labels compared as strings (FL "Router":
  `@listen("success")`). Validation (run, Section 7): a stub router returning l, in FL's one-router example,
  triggers exactly the listeners on l.
- Plain method: its output is passed to its listeners (FL "@listen()": "The method can access the output of the task
  it is listening to as an argument") but does not route. Its alphabet is one value per occurrence, a token naming the
  occurrence (for example `m#2`), so the word shows which output reached which listener and which output `kickoff`
  returns (CF-9).
- `or_`/`and_` are activation rules (CF-4, CF-5), not conditions on values.

## 3. Events, rounds, words and forced order

**Event.** The completion of one occurrence (method, visit), together with its output; for a router the output is
its label. The kickoff is the initial event.

**Round.** The multiset of occurrences started by one event: for the kickoff, the starts; for the completion of o,
the plain listeners of o's method, the `or_`/`and_` listeners that o's output makes fire, the routers listening to
o's method, and, when o is a router, the listeners of the label o returned. A router's completion and its label are
one event, so the listeners of the label are in the router's round, not in a separate one.

**Word.** The sequence of (event, round), in the order in which the events happen, plus the set of occurrences that
were started and *cancelled* (fact (e) below). Several started occurrences may be pending at once, so the order
choice is a **linearisation of completions across rounds**: at each point the driver chooses which pending occurrence
completes next; it is part of the instance. Rounds are compared as **multisets**: the order inside a round is the
engine's own sequencing (fact (c)), for which the documentation gives no rule, and the order check finds the same
dependence with it kept and erased (Section 7). An `and_` listener's cause is the set of the latest completion of each
input, on the engine side and in the specification alike. The `and_` listeners made ready by one completion form one
event after that completion's own; its cause is the union of their cause sets and its round a multiset. They have no
order among themselves: ordering them, for example by name, made the word depend on method names (renaming check).

Attribution of an occurrence to its event: by its cause, not by the time it arrives. Because of (c), the listeners
of a router's label start only after the router's sibling listeners have finished their cascades, so "arrived after
the last release" can name a later event than the router's completion. Causes are matched to emissions:
1. every completion of a method, and every label a router returns, is an emission of that input; each emission owes
   each plain, `or_` or label listener of that input one start (CF-3, CF-4, CF-12);
2. a listener that starts is matched to an emission of its inputs that no earlier start of it has claimed: the
   emission named by the output token in its argument, if there is one; otherwise the latest such emission (the
   engine runs the listeners of a later emission inside the cascade of an earlier one before the earlier one's own
   listeners, so starts arrive last in, first out); with none left, the latest emission of one of its inputs;
3. an `and_` listener is matched to the first point, in completion order among the emissions of its inputs since its
   last start, at which every input has emitted; its cause is the latest emission of each input up to that point
   (the engine registers an input's completion for an `and_` only after that input's router cascade, so it can start
   the listener later than that point);
4. a method without inputs (a start): the kickoff.
Neither the argument nor the triggering event id is reliable alone (code, `_execute_listeners`; runs): along a router
chain the engine passes the original method's output as the argument, and it can report a sibling router's
completion as the triggering event. Visits are numbered in arrival order; the specification numbers them in the
order of the events that cause them. A run in which the engine starts the occurrences of one method out of that
order is not projected (tool error), since answers keyed by visit would refer to different occurrences on the two
sides. At a cut by the bound, an occurrence the engine has not yet started is no evidence: such a run is counted as
bound exhausted.

**Forcing (one mechanism).** All stub methods are `async def`. Each awaits its own `asyncio.Event` (its gate). The
driver runs `flow.kickoff_async()` as a task of its own event loop and releases one gate at a time. Awaiting an
`asyncio.Event` suspends only the awaiting coroutine, so a closed gate cannot block the loop. Facts, checked:
- (a) `kickoff_async` is a coroutine and runs the flow in the calling loop (code); `kickoff()` wraps it in
  `asyncio.run`, or in a one-worker thread pool when a loop is already running (code), so the adapter never uses
  `kickoff()`.
- (b) `async def` methods are awaited in that loop; plain `def` methods run in a worker thread via
  `asyncio.to_thread` (code, `_execute_method`). Stubs are therefore always `async def`; a `threading.Event` gate is
  not needed.
- (c) Listener scheduling (code, `_execute_listeners`): after a completion of m, the routers triggered by m run one
  after another, each with its own cascade, and a router's label can trigger further routers in the same sequence;
  then the plain listeners of m run concurrently (`asyncio.gather`), each with its whole cascade; then, label by
  label, the listeners of each returned label run concurrently. Unconditional starts run concurrently
  (`asyncio.gather`). The gates therefore only choose among the occurrences the engine has made pending; the engine's
  sequencing is part of what is observed.
- (d) The engine does wait for work in other threads: at flow start it awaits the event-bus handlers of
  `FlowStartedEvent`, and at the end it awaits the collected event futures and two `asyncio.to_thread` calls
  (code, `_open_flow_scope`, `kickoff_async`). Method events during the run are emitted without being awaited.
- (e) The engine can cancel an occurrence it has started (code). A gated stub sees the cancellation at its gate; the
  word records the occurrence as *cancelled* (Word, below).

**Detecting that a cascade reached its gates (one mechanism): loop quiescence.** After releasing a gate the driver
yields (`asyncio.sleep(0)`, or a 0.5 ms sleep while (d) applies) until, on three consecutive checks, the loop's ready
queue is empty, no timer is scheduled, no task waits on a future chained from a thread (directly or inside a
`gather`), and the set of arrivals has not changed. A cap of 10,000 checks turns a non-quiescent loop into a tool
error. Reading the ready queue, the timers and the waiters uses private attributes of the asyncio loop and tasks
(CPython 3.13); the adapter pins the Python version.

**Instrumentation points.**
1. Stub entry: records (method, visit) arriving at its gate and the argument it received (its trigger).
2. Stub return: the chosen answer (label or token); a `CancelledError` at the gate records the occurrence as
   cancelled (fact (e)).
3. Driver: the chosen linearisation (which gate is released when).
4. `kickoff_async()` return value: the final output (CF-9), and which occurrence produced it.
5. Exceptions and the driver's timeout: crash.
6. Flow class construction (decorators, `emit`): validity; rejected flows recorded with the reason.
7. The loop's ready queue, timers and task waiters: quiescence.

**End states.**

| situation | end state |
|---|---|
| `kickoff_async()` returns and no gate is pending | *complete*, with the returned value and its producing occurrence; cancelled occurrences listed |
| the adapter's bound is reached (Section 5) | *bound exhausted* |
| `kickoff_async()` returns a `HumanFeedbackPending` (code) | *stopped*; cannot happen in the fragment (C5) |
| an exception (including the engine's `RecursionError`, Section 5), a non-quiescent loop, the timeout, or quiescence with no pending gate while `kickoff_async()` has not returned | *crash* |

`kickoff_async()` awaits the cascades of all starts before it returns (code), so it cannot return with a gate still
pending except a cancelled one.

## 4. Specification S_CrewAIFlow (from the documentation only)

**CF-1 Methods.** A flow is a class whose decorated methods are its steps; `kickoff()` runs it. Cite: FL "Getting
Started", "Running Flows". Documented.

**CF-2 Starts.** All unconditional `@start()` methods run when the flow begins, "often in parallel". Cite: FL
"@start()" ("All satisfied `@start()` methods will execute (often in parallel) when the Flow begins or resumes").
Documented that all run; **silent** on their order and concurrency (the linearisation covers every order).

**CF-3 Listen.** A method decorated `@listen(m)` runs when m completes and receives m's output. Cite: FL "@listen()"
("will be executed when the specified task emits an output"; "When that method completes, the listener method will
be triggered"; "can access the output of the task it is listening to as an argument"). Documented: one run per
completion of m.

**CF-4 or_.** `@listen(or_(a, b))` runs when any of a, b emits an output, once per emission. Cite: FL "Conditional
Logic: `or`" (prose, and the printed output with two "Logger:" lines). Documented.

**CF-5 and_.** `@listen(and_(a, b))` runs only when all of a, b have emitted an output. Cite: FL "Conditional Logic:
`and`" (prose and printed output, one run). Documented for one emission of each; **silent** on repeated emissions
(loops) and on what an `and_` remembers after it fired. Readings:
- **A-consume**: after it fires, every input must emit again before it fires again;
- **A-sticky**: once every input has emitted at least once, it fires again on each later emission of any input;
- **A-once**: it fires at most once per run.

**CF-6 Nesting.** **Silent**: FL and ST show only flat `or_`/`and_`. Out of the fragment (C10).

**CF-7 Router.** `@router(m)` runs when m completes, receives m's output, and returns a label; the methods listening
to that label run. Cite: FL "Router" ("You can specify different routes based on the output of the method"; "The
`third_method` and `fourth_method` listen to the output of the `second_method` and execute based on the returned
value"); ST "State-Based Conditional Logic" (`def check_approval(self, previous_result)`). Two parts. **CF-7**: the
listeners of the returned label run. Documented: the prose says so and the printed output shows them running.
**CF-7r**: the listeners of a label the router did not return do not run. Status: **contradictory documentation**:
FL's printed output for the Router example shows both "Third method running" and "Fourth method running" after one
run of a router that returns one label. Resolution chosen: they do not run (the prose, twice, against one output
block). The reading "every label's listeners run" is recorded as contradicting the resolution.

**CF-8 Listening to a router by name.** **Silent**. Out of the fragment (C8).

**CF-9 Final output.** `kickoff()` returns the output of the last method that completes. Cite: FL "Retrieving the
Final Output" ("the final output is determined by the last method that completes. The `kickoff()` method returns the
output of this final method"). Documented. The end state therefore carries a value: the output of the last
completion in the linearisation.

**CF-10 Termination.** **Silent**: FL does not state when a flow ends. Reading **T-quiescent**: when no method is
running and no listener is triggered.

**CF-11 Loops.** Loops are supported: FL "Overview" item 4 ("Implement conditional logic, loops, and branching"); ST
"Conditional starts and resumable execution" ("HITL/cyclic scenarios", "cycle/router branches"). How a loop is
written is not shown; the fragment's loops go through router labels listened to by earlier methods. Documented that
loops exist; **silent** on their mechanics. A method may run more than once per run.

**CF-12 Multiplicity.** Two completions of m give two runs of each `@listen(m)` method (CF-3: one run per
completion) and two runs of an `or_` listener on m (CF-4: once per emission). Documented by CF-3 and CF-4. A reading
that merges triggers pending at the same time into one run contradicts CF-3 and CF-4 and is excluded.

**CF-13 Bound.** A tool rule: the interpreter stops after B events or V occurrences of one method, as the adapter does
(Section 5). The engine's own call limit (`max_method_calls`, code) is not documented in FL or ST as read and is not
a rule of the specification.

### 4.1 The family R

R = {A-consume, A-sticky, A-once}, with T-quiescent and CF-7r's resolution; it collapses on workflows without `and_`
in a loop. Candidates not in R: "every label's listeners run" (CF-7r); merged triggers (CF-12).

| obligation | readings involved | holds for every value? |
|---|---|---|
| CF-2, CF-3, CF-4, CF-12 | none | yes, same in all readings |
| CF-5 documented part (fires once both have emitted once) | A | yes: all three fire at the first point where every input has emitted |
| CF-7, CF-7r as resolved | none | yes |
| CF-9 | none | yes, the value is read from the linearisation |
| CF-11 (loops exist) | A | yes for A-consume and A-sticky; A-once makes an `and_` listener inside a loop run once, which no rule forbids |

## 5. Bounds

The documentation read mentions no step counter or iteration limit for flows. The engine has one (code):
`Flow.max_method_calls`, default 100; the (max+1)-th call of one listener or router raises `RecursionError`, which
fails the run; starts are not counted. The adapter keeps its own bounds below it: V visits per method (V < 100) and
B events. When a stub arrives as visit V+1 of its method, or B events have been released, the driver stops
releasing gates and cancels the kickoff task; the end state is *bound exhausted*, and the occurrences cancelled by
this cut are not part of the word (they are not the engine's cancellations of fact (e)). Cancelling is clean in the
runs of Section 7: every run uses a new flow instance, and 527 consecutive runs in one process (395 of them cut)
gave no error. Runs cut by the bound are left out of the order check, because where the cut falls depends on the
linearisation by construction.

## 6. Pruning

No pruning. A key would need the engine's pending-trigger state (which `and_` inputs have emitted), which is not
documented.

## 7. Smoke and order check

Environment: a virtual environment with crewai 1.15.47 and its 118 dependencies, Python 3.13.5. Every run is inside
a network namespace without network (`unshare -rn`), with `socket.connect`, `connect_ex` and `create_connection`
patched to raise, `CREWAI_DISABLE_TELEMETRY`, `CREWAI_TRACING_ENABLED=false` and `OTEL_SDK_DISABLED` set, and `HOME`
pointed to a scratch directory (the engine writes `~/.local/share/crewai/credentials/secret.key` on first use, run).

- `smoke/crewai/flow_docs.py`: FL's `or_`, `and_`, Router (both labels) and Final-Output examples as written, with
  synchronous methods and `kickoff()`. All five run to completion.
- `smoke/crewai/gated.py`: the forcing, quiescence and causal attribution of Section 3 with `async def` stubs and
  `kickoff_async()`. It enumerates, depth first and without pruning, every linearisation of completions and every
  router label per visit, and records the word: the events in release order, each with its causal round (arrival
  order kept), the cancelled occurrences and the end state. Order check: runs are grouped by their answers (labels
  per router visit); a group is *dependent* if its runs' words differ when the linearisation is erased (the map from
  each event to its round, the cancelled occurrences, the end kind), counted once with the order inside rounds
  erased and once with it kept. The final value is compared separately: by CF-9 it is the output of the last
  completion and so depends on the linearisation by the documented rule.
- Cross-check of the attribution: for every occurrence, the causal round is compared with the round the arrival
  time gives (the latest release before the arrival, which is what quiescence alone yields), and, where both exist,
  the cause from the argument with the cause from the engine's triggering event id.

Flows: FL's examples (`fl_*`, stubs `async def`); two starts into `or_`/`and_`; a start fanning out to a and b, into
`and_(a, b)`, and into `or_(a, b)` with a second listener on a; a start with a router (labels go/stop) and a plain
listener p (with its own listener q) on the start; a router loop (`r` on `or_(s, x)`, labels `again`/`done`, x on
`again`, e on `done`); the same loop with x and y on `again` and `and_(x, y)`; a start s with a router (labels
go/stop) and a listener m on s, and `and_("go", m)` (`and_label`, a label input to `and_`).

| flow | V | runs | answer groups | dependent groups, order in rounds erased | dependent groups, order kept | groups with a linearisation-dependent final value | runs cut by V | occurrences whose causal round differs from the arrival-time round | argument vs. triggering id: differ / compared |
|---|---|---|---|---|---|---|---|---|---|
| fl_and | 3 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 / 2 |
| fl_router | 3 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 / 2 |
| fl_output | 3 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 / 1 |
| two_starts_or | 3 | 4 | 1 | 1 | 1 | 1 | 0 | 0 | 0 / 4 |
| two_starts_and | 3 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 / 2 |
| fanout_and | 3 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 / 6 |
| fanout_or_shared | 3 | 9 | 1 | 1 | 1 | 1 | 0 | 0 | 0 / 36 |
| router_sibling | 3 | 2 | 2 | 0 | 0 | 0 | 0 | 4 | 2 / 6 |
| and_label | 3 | 2 | 2 | 0 | 0 | 0 | 0 | 4 | 2 / 4 |
| router_loop | 3 | 4 | 3 | 0 | 0 | 0 | 1 | 0 | 0 / 10 |
| router_loop | 4 | 5 | 4 | 0 | 0 | 0 | 1 | 0 | 0 / 15 |
| router_loop_and | 3 | 527 | 3 | 1 | 1 | 2 | 395 | 446 | 162 / 2,934 |
| router_loop_and | 4 | 5,000 (cap reached) | 3 | 1 | 1 | 2 | 3,792 | 5,426 | 1,932 / 38,054 |

Flows without loops give the same counts at V = 4 as at V = 3 (not repeated). Runs cut by V are left out of the
groups. Files: words of every run's first instance and the dependent examples in the JSON lines output of
`gated.py`.

Result.
- Projection: in `router_sibling` the label listener g (or h) arrives after p's and q's completions but belongs to
  the router's round, and p, whose engine-side triggering id is the router's completion, belongs to the start's
  round; arrival-time attribution gets 4 occurrences wrong and the causal attribution places them as Section 3 says.
  In the loops the same happens at scale (446 and 5,426 occurrences). In `and_label` the `and_` occurrence is caused
  by {the router occurrence that emitted `go`, m's completion}; no `and_` input was left unresolved in any run. No label listener lacked a triggering id.
  No run ended in a quiescence failure (no *crash* end state in any run of the table).
- Order: the words depend on the linearisation beyond the final value: which input fires an `or_` listener
  (`two_starts_or`, `fanout_or_shared`) and, in `router_loop_and`, how often `and_(x, y)` fires when visits of x and
  y from two loop iterations interleave. The linearisation of completions therefore stays in the instance and the
  events stay in order in the word; the order inside a round is erased (rounds compared as multisets, Section 3),
  since the dependence is the same with it kept and erased.
- Coverage: every exploration is complete except `router_loop_and` at V = 4 (cap of 5,000 runs; depth first, so
  later linearisations of early events were not reached); the flows are hand-picked, not an enumerated space.

## 8. Emitter template (pytest; to be aligned with CrewAI's own flow tests on install)

```python
@pytest.mark.asyncio
async def test_flow_<instance_id>() -> None:
    """<outcome> under <reading>: <deciding rule id> (<document>, <section>, read <date>): "<quoted text>"."""
    trace: list[str] = []

    class F(Flow):
        @start()
        async def <s>(self):
            trace.append("<s>")
            return "<token>"

        @router(<m>, emit=[<labels>])
        async def <r>(self, _):
            trace.append("<r>")
            return <labels by visit>[<visit counter of r>]

        @listen(<trigger>)                      # a method, a label, or or_/and_ over them
        async def <l>(self, _):
            trace.append("<l>")
            return "<token>"

    result = await F().kickoff_async()
    assert <expected_check>                     # trace as a multiset per round, or exact where rounds are singletons
    assert result == <expected final output>    # CF-9
```
The emitted test cannot force the completion order. Disposition: an instance is emitted only if its word, with the
linearisation and the order inside rounds erased, and its end kind are the same for every linearisation of the same
answers (the enumeration shows this); the test then compares `trace` as a multiset per round and the end kind, and
asserts the final value only if that is linearisation-independent too. Every other instance is not emitted as a
standalone test; it is listed in the report with the command that replays it under the adapter's gates.
