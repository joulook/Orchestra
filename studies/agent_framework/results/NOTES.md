# Agent Framework study notes

Agent Framework workflows (agent-framework-core 1.26.0), B=6 supersteps, V=2 visits per executor, all answers and
all completion orders. Tables: [TABLES.md](TABLES.md); campaign files: [MANIFEST.md](MANIFEST.md).

## Outcome

No divergence under either accepted reading of R (F-eager, F-batch) in the checks and the three generated spaces; no
tool error, no spec defect, no truncated exploration. The interpretation-sensitive instances (6 of the checks, 10 of
k5e6p in 4 workflows) are the shape S2: a source that sends twice into a fan-in before the other source's message
completes it. The engine fires at the first complete delivery and leaves the second message buffered for the target,
which only F-eager allows. This is a design choice in an area the documentation leaves silent (AF-4s), not a
divergence.

## Minimal cases and emitted tests

[cases.json](cases.json) lists three cases: `s2_carried_buffer` (k5e6p), `s2_same_superstep` (check
`double_source`) and `switch_stranded` (check `switch_fan_in`, conforms, taken as found). Each was replayed strictly
in a fresh worker and gave the same outcome and the same engine word (`emitted/emitted_*.txt`). The emitted tests
(`emitted/test_emitted_*.py`, run with `run_emitted.py`) pass on the engine.

Teeth check (`teeth.py <case.pkl> 'R(F-batch)' <dir>`): a test emitted from the same instance with the F-batch
expectation fails on the engine for both S2 cases. In `s2_carried_buffer` F-batch expects superstep 3 to be
`n3` receiving from (n0, n4, n4) with nothing left buffered; the engine runs `n3` with (n0, n4) and leaves n4's second
message buffered. In `s2_same_superstep` F-batch expects `t` receiving from (a, a, b); the engine runs `t` with (a, b).

## Renaming

Engine words equal up to renaming of the nodes: k3 200 of 200 sampled workflows, k4e4 200 of 200, k5e6p 250 of 250
(`renaming-*.txt`).

## Documentation example

The code example of the `add_fan_in_edges` docstring (`_workflow_builder.py:553`), run as written, is rejected by
the builder with `GraphConnectivityError`: `prod_2` is unreachable from the start executor `prod_1`
(`_validation.py:317`). Reproduction: `probes.py`, function `doc_fan_in_example`, which runs the example taken from
the installed package. This is a documentation defect in a documentation example, fixed by a start executor that
reaches both producers; it is not an engine defect.
