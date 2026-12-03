# The CrewAI Flow study

How the study of CrewAI Flow was run, what it found and how to reproduce it. Results:
[../studies/crewai/results/TABLES.md](../studies/crewai/results/TABLES.md); contract:
[contracts/crewai-flow.md](contracts/crewai-flow.md).

## Reproducing the study

The study explores three spaces of flows on CrewAI 1.15.47 (Python 3.13.5) and classifies every instance against the
three readings of [contracts/crewai-flow.md](contracts/crewai-flow.md), Section 4.1 (the memory of an `and_`
listener: A-consume, A-sticky, A-once; termination T-quiescent).

**Engine.** CrewAI 1.15.47 in a virtual environment of Python 3.13, next to Orchestra:

    pip install crewai==1.15.47

**Spaces** (`studies/crewai/run.py`, `space.py`, `flows.py`): `docs`, the documentation's `or_`, `and_`, router and
final-output examples and the contract's order-check flows (15 flows); `k3`, every flow of 3 methods with up to 6
edges, 261 isomorphism classes; `k4e4`, every flow of 4 methods with up to 4 edges, 3,834 classes. In `k3` and `k4e4`
each method is a plain method or a router; the i-th router declares the labels go<i> and stop<i>; an edge out of a
router carries one of its labels, any other edge is unconditional; a method with two or more inputs listens to `or_`
or `and_` over them; every cycle passes through a label; every method is reachable from a start.

**Campaign.** One run per space; each writes one JSON line per flow after a header line. Runs are started with HOME and
TMPDIR pointing to scratch directories (the engine writes a key file under HOME on first use) and inside a network
namespace without network:

    cd studies/crewai
    HOME=<scratch> PYTHONHASHSEED=0 unshare -rn <venv>/bin/python run.py <space> 10 2 5000 <out.jsonl> 16

B = 10 events and V = 2 visits per method; all router labels and all linearisations of completions; run cap 5,000 per
flow (never reached); no pruning. The campaign of `k4e4` takes about 2.5 hours with 16 workers.

**Tables.** `studies/crewai/results/TABLES.md` and `MANIFEST.md` are generated from the outputs:

    python studies/crewai/analyze.py TABLES.md <outputs>/docs-B10-V2.jsonl <outputs>/k3-B10-V2.jsonl <outputs>/k4e4-B10-V2.jsonl
    python studies/crewai/manifest.py <outputs> MANIFEST.md
    ORCHESTRA_CREWAI_OUTPUTS=<outputs> python -m unittest tests.test_crewai_study_results

The last command checks that both committed files are reproduced byte for byte. The outputs (3 files, about 1.5 MB)
are attached to the v0.2.0 release as `orchestra-0.2.0-crewai-outputs.tar.gz`; MANIFEST.md lists their md5s. The host
is named h1, as in the tables.

**Checks.** `renaming.py` compares the engine's words of a sample with those of renamed copies (results:
`renaming-docs.txt`, run on the 13 flows of the documentation and the order check, `renaming-k3.txt`,
`renaming-k4e4.txt`: all equal). `xcheck.py` cross-checks the causal attribution on every documentation and
order-check flow (`xcheck.txt`): the cause from the argument and the cause from the engine's triggering event differ
only where the contract says they do, no label listener lacks a cause, and no run crashes.

**Minimal cases** (`minimal_cases.py`, `replay_one.py`, `run_emitted.py`, `swap_decl.py`): the minimal instance of
each divergence class, replayed strictly in a fresh worker and in-process, and its emitted regression test, in
`studies/crewai/results/emitted/`. The pinned environment has no pytest; `run_emitted.py <dir>` runs the tests with a
stand-in for `pytest.mark.asyncio`. `emitted-swapped/` holds copies of the router tests with the two routers'
declaration order swapped.

## Findings

All three are *diverges*: no reading allows the engine's word, and the deciding rules are documented and cited
(contract, Section 4). Distinct flows with a divergent instance: docs 5 of 15, k3 30 of 261, k4e4 753 of 3,834. A flow
can show more than one finding and more than one divergence class (fanout_or diverges both by a missing run and by
an early stop, and three flows of k4e4 likewise), so the counts per finding below overlap and do not add up to these
totals, and the class rows of TABLES.md are not to be summed.

1. **An `or_` listener runs once, not once per emission** (CF-4, CF-12; with label inputs also CF-7). The
   documentation says the listener runs when any of its inputs emits and prints two "Logger:" lines for its own
   `or_` example; the engine runs the listener once. Flows: docs 4 (including that example), k3 30, k4e4 696.
   Minimal case `or_once_per_emission`: two starts into one `or_`. `or_once_four_methods`, found in k4e4, minimises to
   the same flow and is the same class. Emitted on the number of runs per method (the rounds depend on the completion
   order); it fails on 1.15.47.
2. **A router that listens to a label runs only when the label comes from the router declared last** among the routers
   that listen to the same method (CF-3 and CF-7; with an `and_` on the labels, CF-5 and CF-7). A plain method that
   listens to the same label runs in either declaration order. Flows: docs 1 (`two_routers_router_listener`; its twin
   with the two routers declared in the other order conforms), k4e4 63, in all of which the skipped listener is a
   router. Minimal cases `router_listener_last_router_only` (taken as found, with the plain listener as a control),
   `two_routers_label_listener` and `two_routers_and_listener`. Emitted with the full word; the tests fail on 1.15.47
   and pass with the routers' declaration order swapped (`emitted-swapped/run.txt`).
3. **A started listener is cancelled** when two listeners race into one `or_`, and the flow completes with it
   cancelled (CF-3, at the end state). Flows: docs 1 (`fanout_or`), k4e4 3. Which listener is cancelled depends on the
   order of completions, so no test with an order-independent expectation exists; the cases are replayed with
   `replay_one.py`.

Every interpretation-sensitive instance (docs 16, k3 24, k4e4 1,188) is rejected by the reading A-sticky only: the
engine's `and_` does not keep the inputs it has consumed. This is a silent rule of the documentation (CF-5s), not a
finding.

## Limits

- **Declaration order.** The adapter declares the methods of a flow in the order of its nodes, which in an enumerated
  space is the order of the canonical form. Finding 2 shows that the engine's behaviour can depend on that order, so
  the reduction to one flow per isomorphism class keeps one declaration order per class; the renaming check's samples
  did not contain the shape. Counts in such shapes are for the canonical declaration order.
- **Visit numbering.** The adapter numbers the occurrences of a method in arrival order, the specification in the order
  of the events that cause them; where the engine starts the occurrences of one method out of that order the run is
  not classified (tool error): k3 4 flows, k4e4 83 flows.
- **Late starts at the bound.** The engine starts some listeners only after the cascades of routers (contract,
  Section 3); a run cut by the bound before such a start is counted as bound exhausted, not as a divergence (k3 30,
  k4e4 720 instances).
- B = 10 and V = 2 only; the space of 4 methods with up to 5 edges (12,750 classes) was not run.
