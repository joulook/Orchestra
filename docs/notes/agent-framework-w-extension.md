# What W lacks for two Agent Framework shapes, and the smallest extensions

Status: a proposal; W is not changed. Terms are those of
[docs/model.md](../model.md); the shapes S1 and S3 are those of
[docs/contracts/agent-framework.md](../contracts/agent-framework.md), Section 7.

## S1: state carried from one run to the next

**Shape.** A fan-in behind a switch. The first `run()` takes one branch, so one source's message stays in the
fan-in buffer. A second `run()` on the same `Workflow` instance takes the other branch, and the target runs with the
first run's message and the second's. This is a documented design choice, not a divergence: the `Workflow`
docstring says that "states are preserved across calls to `run`" and that independent runs need separate instances
(`_workflow.py:286-287`), and a code comment says that state and pending work persist across `run()` calls on
purpose (`_workflow.py:585`).

**What W lacks.** A run count. An instance of W (model.md Section 2) describes exactly one run of a freshly built
workflow, and a word (Section 3) is the behaviour of that one run, ending in one end state. Nothing in W can say that
a second run starts from the state the first one left. The adapter therefore builds a fresh instance per run and
declares the restriction "W: one run per Workflow instance".

**Smallest extension.** Add a run count R (default 1) to the bounds, and a run boundary to the word:
- Precondition: run r+1 starts only after run r completed. The engine refuses a new run while messages of the
  previous one are still in flight (`_workflow.py:950-958`), so a run that ends bound or crash ends the word: no
  later run follows it.
- Bounds: B counts the supersteps of each run (the engine resets its iteration count per run, `_workflow.py:591`);
  V counts the visits of a node over all runs, as the answers do.
- Instance: unchanged in shape. Answers stay keyed by (node, visit); visits count across runs, so the entry node's
  occurrence in run r is a later visit of the same node.
- Word: the concatenation of R per-run words. Each run after the first begins with an event whose cause is
  ("run", r, the end state of run r-1) instead of the kickoff; the word's end state is that of the last run. Earlier
  end states are compared as part of the causes, so the comparator needs no change.
- Specification: one new rule per framework that supports R > 1, saying what state survives between runs. For Agent
  Framework it would cite `_workflow.py:286-287` ("states are preserved across calls to `run`"); whether that state
  includes fan-in buffers is stated only in code and comments, so the rule would be silent, with the readings buffers
  kept and buffers cleared.
- Adapter: one new attribute, the largest R the adapter supports (default 1).

**Effect on GraphFlow and CrewAI.** None. Both adapters keep the default R = 1; with R = 1 the word has no run
boundary and one end state, so every word, outcome and stored result is unchanged. Both engines could in principle be
run twice on one object (a GraphFlow team, a Flow instance), but neither study needs it.

## S3: an executor that completes without sending

**Shape.** `s` fans out to `a` and `b`. `a` returns without calling `send_message`. A fan-in `[a, b] -> t` never
runs, and the run ends idle. The `add_fan_in_edges` docstring says that the target "will only be executed once all
source executors have completed". That states a prerequisite, which the engine meets; it does not promise that the
target runs. The engine waits for a message from every source, and the documentation is silent about a source that
never sends. This is not a divergence.

**What W lacks.** An answer that sends nothing. In W an occurrence's answer goes along every outgoing edge whose
condition holds, and an unconditional edge always holds (model.md Section 1). So in W "a node completed" and "a
node sent along its unconditional edges" are the same event, and a source that completes without sending cannot be
written. The adapter's stub always sends one message, which is the declared restriction "W: one message per
occurrence".

**Smallest extension.** A distinguished answer ⊥ ("no message"):
- Condition language: `holds(c, ⊥)` is false for every condition c, including the unconditional one.
- Alphabet: an adapter adds ⊥ to a node's alphabet only if the framework lets a node complete without output. For
  Agent Framework the stub then returns without sending when its answer is ⊥.
- Specification: a silent rule of the framework decides whether a ⊥ completion counts toward the fan-in or not
  (the documentation leaves it open; the engine does not count it).

**Effect on GraphFlow and CrewAI.** None. Neither adapter offers ⊥: a GraphFlow agent always produces a message,
and a CrewAI method's return, `None` included, always triggers its listeners. Their alphabets, and with them their
instances and words, stay as they are.

## What would not change

The workflow structure (nodes, edges, groups, entry), the outcomes and their attribution (model.md Section 4), the
classifier and the comparator are untouched by either extension. Both extensions are off by default (R = 1, no ⊥),
so the published GraphFlow and CrewAI results stay byte for byte the same.
