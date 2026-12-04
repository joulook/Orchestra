# Orchestra

Orchestra is a conformance tester for the orchestration engines of multi-agent LLM frameworks. It runs the real
engine on small workflows whose agents are stubs with answers chosen by the tool (no language model is ever called),
runs an executable reading of the engine's own documentation on the same inputs, and reports where the two differ.
Every difference is attributed to a cited documented rule before it is called a divergence.

Consider this AutoGen GraphFlow workflow: a start node `S`, two inner nodes `P` and `Q`, and a leaf `E`. `S` leads
to `P` through an edge placed in its own activation group; `P` runs again while its message contains `cP` and
delivers to `E` while it contains `cE`; `Q` also leads to `E`, but nothing leads to `Q`, so `Q` can never run. The
documentation says that the edges into a node form an activation group whose default rule is "all": the node runs
only after every edge of the group has delivered.

```python
builder = DiGraphBuilder()
builder.add_node(S).add_node(P).add_node(Q).add_node(E)
builder.add_edge(S, P, activation_group="g2", activation_condition="all")
builder.add_edge(P, P, condition="cP")
builder.add_edge(P, E, condition="cE")
builder.add_edge(Q, E)
builder.set_entry_point(S)
```

Orchestra explores every answer `P` can give within a bound and asks, for each run, whether the engine's sequence of
executions is one the documented rules allow. With `P` answering `cE cP` (both conditions true) and then `cE`, the
engine runs

```text
[S] [P] [P] [E]
```

`E` ran although `Q` never did: the edge `P` -> `E` delivered twice, once per completion of `P`, and those two
deliveries satisfied `E`'s "all" group {`P` -> `E`, `Q` -> `E`}, which has two edges. The report names the outcome (*diverges*, class *extra run*), the documented rules the engine broke (GF-3 to GF-6 of the
[GraphFlow contract](docs/contracts/graphflow.md)), the smallest workflow that shows it, and a regression test in the
framework's own test style. The same word and outcome occur on AutoGen 0.6.2 and 0.7.5 and on the fix builds c1 and c3 for the related
upstream issues (c3 contains all three fixes C1-C3), so none of those fixes removes it. AutoGen was archived in
November 2026, so the defect could not be reported to its maintainers; the study, the replays, the emitted tests and
the fix patches in this repository are the record ([docs/graphflow-study.md](docs/graphflow-study.md), "Upstream
status").

## How it works

- **A workflow model** shared by all frameworks: nodes, conditional edges over a finite answer alphabet, activation
  rules, entry nodes, a termination rule. Workflows are enumerated within bounds, isomorphic ones once.
- **Two programs per instance.** The adapter builds the workflow with the framework's API and runs the engine with
  stub agents; the specification is a small interpreter of the documented rules, each rule citing its source. Where
  the documentation is silent, the specification is a family of named readings, and an instance on which the
  readings disagree is reported as *interpretation-sensitive* rather than as a divergence.
- **Words.** Each run records the sequence of executions with the round that caused each one, and an end state.
  Where the order in which concurrent agents finish matters, the tool forces it and explores every order.
- **Outcomes.** *Conforms*, *interpretation-sensitive*, *diverges* (with the violated documented rule), *rejected*
  by the framework, *bound exhausted*, *tool error*. Every count is reported with its scope: framework version,
  bounds, answer alphabet, readings.
- **Minimal cases and tests.** For each divergence class the smallest instance is kept, replayed in a fresh worker,
  and emitted as a regression test.
- **Isolation.** Engine and specification run in worker processes with a timeout; network access and the start of
  other programs are blocked in the worker; runs are meant to be started inside a network namespace without network.

The method in full: [docs/method.md](docs/method.md). The workflow and word model, with the reason for each part:
[docs/model.md](docs/model.md).

## Frameworks

| Framework | Status | Contract |
|---|---|---|
| AutoGen GraphFlow | adapter, specification (24 readings), study with results | [docs/contracts/graphflow.md](docs/contracts/graphflow.md) |
| CrewAI Flow | adapter, specification (3 readings), study with results | [docs/contracts/crewai-flow.md](docs/contracts/crewai-flow.md) |
| Microsoft Agent Framework workflows | adapter, specification (2 readings), study with results | [docs/contracts/agent-framework.md](docs/contracts/agent-framework.md) |
| LangGraph | rules drafted from the documentation; not installed | [docs/contracts/langgraph.md](docs/contracts/langgraph.md) |

On CrewAI Flow 1.15.47 the study found three documented divergences ([docs/crewai-study.md](docs/crewai-study.md)):
an `or_` listener runs once instead of once per emission of its inputs (4 documentation flows, 30 of 261 flows of 3
methods, 696 of 3,834 flows of 4 methods); a router that listens to a label runs only when the label comes from the
router declared last among the routers on the same method (1 documentation flow, 63 of 3,834 flows of 4 methods); and
a started listener is cancelled when two listeners race into one `or_` (1 documentation flow, 3 of 3,834 flows of 4
methods).

On Agent Framework workflows (agent-framework-core 1.26.0) the study found no divergence under either accepted
reading of the specification, over 10 check workflows and three generated spaces (974, 2,193 and 250 workflows); the
only instances that depend on the reading are those where a fan-in leaves a second message of one source buffered,
a behaviour the documentation leaves open. The one documentation defect is in a documentation example: the code
example of the `add_fan_in_edges` docstring is rejected by the builder
([docs/agent-framework-study.md](docs/agent-framework-study.md)).

A framework is added as a contract, an adapter and a specification; the core is not changed
([CONTRIBUTING.md](CONTRIBUTING.md)).

## Requirements

- CPython 3.13 (tested with 3.13.5; the CrewAI loop-quiescence check reads private asyncio attributes of 3.13). The
  tool has no dependencies of its own.
- To test AutoGen GraphFlow: `autogen-agentchat` of the version under test (the study used 0.7.5; the tool itself
  imports only this package), `autogen-ext` for the replay model client of the emitted regression tests, and `pytest`
  with `pytest-asyncio` to run them.
- To test CrewAI Flow: `pip install crewai==1.15.47` (the version of the study).
- To test Agent Framework workflows: `pip install agent-framework-core==1.26.0` (the version of the study).

## Getting Started

```bash
git clone https://github.com/joulook/Orchestra.git
cd Orchestra
python3.13 -m venv .venv && . .venv/bin/activate
pip install .
pip install autogen-agentchat==0.7.5 autogen-ext==0.7.5 pytest pytest-asyncio   # for GraphFlow
python -m unittest discover -s tests -t .                                        # 108 tests
```

Without `autogen-agentchat`, `crewai` or `agent-framework-core` the tests of the adapters on the installed engines
are skipped; the tests of `tests/test_crewai_study_results.py` run only when `ORCHESTRA_CREWAI_OUTPUTS` names the
directory of the stored CrewAI outputs, those of `tests/test_agent_framework_study_results.py` only when
`ORCHESTRA_AGENT_FRAMEWORK_OUTPUTS` names the directory of the stored Agent Framework outputs, and the two tests of
`tests/test_study_results.py` run only when `ORCHESTRA_GRAPHFLOW_OUTPUTS` names the directory of the stored study
outputs.

Run one documentation example end to end (the user guide's conditional loop, every answer within 6 steps, checked
against the 24 readings), from `studies/graphflow`:

```bash
printf 'ug_loop_summary\n' > /tmp/ids.txt
PYTHONHASHSEED=0 python run.py 075 docs 6 20000 /tmp/docs.jsonl 4 --ids=/tmp/ids.txt
```

The output holds a header line with the scope and one record per workflow. On AutoGen 0.7.5 the example has four
runs: the two in which the reviewer approves at its first or second visit complete and conform; the two in which it
approves at its third visit or never are cut by the bound and reported as *bound exhausted*. Find, replay and emit the minimal divergent cases (about 15 seconds):

```bash
PYTHONHASHSEED=0 python minimal_cases.py find 075 /tmp/minimal
PYTHONHASHSEED=0 python replay_one.py /tmp/minimal/gf6_explicit_groups.pkl 075
python -m pytest -q -p no:cacheprovider results/emitted/test_emitted_gf6_explicit_groups.py
```

The files written to `/tmp/minimal` are byte-identical to the committed ones in `studies/graphflow/results/emitted/`,
and the emitted test fails on 0.7.5 with `assert ['S', 'P', 'P', 'E'] == ['S', 'P', 'P']`, the divergence of the
example above. Engine runs can be started inside a network namespace without network: `unshare -rn <command>`.

Reproducing the whole GraphFlow study (four workflow spaces, six engine builds, the result tables):
[docs/graphflow-study.md](docs/graphflow-study.md). The campaign outputs are attached to the v0.1.0 release.
Reproducing the CrewAI study (three spaces of flows on CrewAI 1.15.47): [docs/crewai-study.md](docs/crewai-study.md);
its outputs are attached to the v0.2.0 release. Reproducing the Agent Framework study (four spaces of workflows on
agent-framework-core 1.26.0): [docs/agent-framework-study.md](docs/agent-framework-study.md); its outputs are
attached to the v0.3.0 release.

## Documentation

- [docs/method.md](docs/method.md): the method, the package modules, the rules the tool follows.
- [docs/model.md](docs/model.md): the workflow and word model W and its outcomes.
- [docs/contracts/](docs/contracts/): one contract per framework (sources, fragment, alphabet, cited rules,
  readings, bounds, order check).
- [docs/graphflow-study.md](docs/graphflow-study.md): the GraphFlow study and how to reproduce it;
  results in [studies/graphflow/results/](studies/graphflow/results/).
- [docs/crewai-study.md](docs/crewai-study.md): the CrewAI Flow study, its findings and limits, and how to reproduce
  it; results in [studies/crewai/results/](studies/crewai/results/).
- [docs/agent-framework-study.md](docs/agent-framework-study.md): the Agent Framework workflows study, its outcome and
  limits, and how to reproduce it; results in [studies/agent_framework/results/](studies/agent_framework/results/).
- [docs/notes/](docs/notes/): notes on possible extensions of the model.
- [docs/related-work.md](docs/related-work.md): bug studies of agent frameworks and specification-based analyses
  of agent protocols.
- [CONTRIBUTING.md](CONTRIBUTING.md): repository layout, how to add a framework, the form of a scope line.
- [CHANGELOG.md](CHANGELOG.md).

## Citing

Until the paper that describes the method is published (it is in preparation), cite the repository:

```text
Mohammad Hossein Khoshechin Jorshari. Orchestra: conformance testing of orchestration engines of multi-agent
LLM frameworks against their documentation. Version v0.3.0. https://github.com/joulook/Orchestra
```

Questions and reports: the issue tracker of this repository, or mkhoshechin@mpi-sws.org.

## License

Apache-2.0, see [LICENSE](LICENSE).
