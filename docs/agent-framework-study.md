# The Agent Framework workflows study

How the study of the workflow engine of Microsoft Agent Framework was run, what it found and how to reproduce it.
Results: [../studies/agent_framework/results/TABLES.md](../studies/agent_framework/results/TABLES.md) and
[NOTES.md](../studies/agent_framework/results/NOTES.md); contract:
[contracts/agent-framework.md](contracts/agent-framework.md).

## Reproducing the study

The study explores four spaces of workflows on agent-framework-core 1.26.0 (Python 3.13.5) and classifies every
instance against the two readings of [contracts/agent-framework.md](contracts/agent-framework.md), Section 4.1 (how
a fan-in batches the messages of one superstep: F-eager, F-batch).

**Engine.** agent-framework-core 1.26.0 in a virtual environment of Python 3.13, next to Orchestra:

    pip install agent-framework-core==1.26.0

**Spaces** (`studies/agent_framework/run.py`, `space.py`, `workflows.py`): `docs`, the docstring examples that lie in
the fragment and seven check workflows (10 workflows); `k3`, every workflow of 3 executors with up to 6 edges, 974
isomorphism classes; `k4e4`, every workflow of 4 executors with up to 4 edges, 2,193 classes; `k5e6p`, every workflow
of 5 plain executors with up to 6 edges, 250 classes. In `k3` and `k4e4` each executor is plain or a router with the
labels go and stop; in all generated spaces the entry is one executor, a node with two or more incoming edges takes
every split of them into one fan-in and single edges, an edge out of a router that is not in a fan-in carries one of
its labels, every cycle passes through a label, and every executor is reachable from the entry. `k5e6p` is the
smallest space in which one executor runs twice in a superstep and feeds a fan-in.

**Campaign.** One run per space; each writes one JSON line per workflow after a header line. Runs are started with
TMPDIR pointing to a scratch directory and inside a network namespace without network:

    cd studies/agent_framework
    PYTHONHASHSEED=0 unshare -rn <venv>/bin/python run.py <space> 6 2 5000 <out.jsonl> 16

B = 6 supersteps and V = 2 visits per executor; all router labels and all completion orders; run cap 5,000 per
workflow (never reached); no pruning.

**Tables.** `studies/agent_framework/results/TABLES.md` and `MANIFEST.md` are generated from the outputs:

    python studies/agent_framework/analyze.py TABLES.md <outputs>/docs-B6-V2.jsonl <outputs>/k3-B6-V2.jsonl <outputs>/k4e4-B6-V2.jsonl <outputs>/k5e6p-B6-V2.jsonl
    python studies/agent_framework/manifest.py <outputs> MANIFEST.md
    ORCHESTRA_AGENT_FRAMEWORK_OUTPUTS=<outputs> python -m unittest tests.test_agent_framework_study_results

The last command checks that both committed files are reproduced byte for byte. The outputs (4 files, about 1 MB)
are attached to the v0.3.0 release as `orchestra-0.3.0-agent-framework-outputs.tar.gz`; MANIFEST.md lists their
md5s. The host is named h1, as in the tables.

**Checks.** `renaming.py` compares the engine's words of a sample with those of renamed copies (results:
`renaming-k3.txt`, `renaming-k4e4.txt`, 200 sampled workflows each, and `renaming-k5e6p.txt`, all 250: all equal).
`smoke.py` prints the outcome of every run of the `docs` space; `probes.py` runs the engine directly on the two
shapes outside the model and on the code example of the `add_fan_in_edges` docstring.

**Minimal cases** (`minimal_cases.py`, `replay_one.py`, `run_emitted.py`, `teeth.py`): the cases of `cases.json`,
replayed strictly in a fresh worker, and their emitted regression tests, in `studies/agent_framework/results/emitted/`.
The emitted tests force the instance's completion order. `run_emitted.py <dir>` runs them with a stand-in for
`pytest.mark.asyncio`; `teeth.py` emits the test of a stored case with another reading's expected word.

## Findings

No divergence under either accepted reading of R. Over the four spaces no instance diverges, no run fails or cannot be
projected, and no exploration reaches the run cap:

| space | workflows | instances | conforms | interpretation-sensitive | bound exhausted |
|---|---|---|---|---|---|
| docs | 10 | 48 | 37 | 6 | 5 |
| k3 | 974 | 21,784 | 5,344 | 0 | 16,440 |
| k4e4 | 2,193 | 39,270 | 24,960 | 0 | 14,310 |
| k5e6p | 250 | 1,692 | 1,154 | 10 | 528 |

The interpretation-sensitive instances (1 workflow of `docs`, 4 of `k5e6p`) all have one shape: a source sends twice
into a fan-in, and the other source's message is buffered first. The engine runs the target at the first complete
delivery, with one message of the double source, and keeps the second buffered for the target to the end of the
run; only F-eager allows that. The documentation does not state how a fan-in batches one superstep's messages, so this
is a design choice, not a divergence. The emitted tests of the two minimal cases pass on the engine, and the same
tests with the F-batch expectation fail (NOTES.md).

One documentation defect lies in a documentation example: the code example of the `add_fan_in_edges` docstring,
run as written, is rejected by the builder because its second producer is not reachable from the start executor
(contract, Section 7; reproduction: `probes.py`, `doc_fan_in_example`). The fix is in the example; it is not an
engine defect.

## Limits

- Bounds: B = 6 supersteps, V = 2 visits per executor. An instance is bound exhausted when a run would reach a
  seventh superstep or a third visit of an executor (a loop through a router, or several paths into one executor).
  Most instances of `k3` (16,440 of 21,784) and many of `k4e4` (14,310 of 39,270) are bound exhausted, so "no
  divergence" holds within the bound.
- The fragment (contract, Section 1): one entry executor, unconditional fan-in edges, one run per `Workflow`
  instance, one message per occurrence. Two engine shapes lie outside it, a fan-in buffer carried into the next run
  of the same instance and an executor that completes without sending;
  [notes/agent-framework-w-extension.md](notes/agent-framework-w-extension.md) states what the model would need.
- The specification cites docstrings only, one of them internal (AF-5, contract Section 4); the counts of an
  executor that receives several messages in one superstep depend on it.
- The end value of a run is read from a private attribute of the engine's runner (the fan-in buffers).
