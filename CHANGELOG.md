# Changelog

## 0.2.0 (2026-12-03)

- CrewAI Flow: adapter (`orchestra/frameworks/crewai.py`: gated async stubs, loop quiescence, causes matched to the
  emissions of a listener's inputs, B and V cut before a release beyond them, end state with the final output) and
  specification (`orchestra/frameworks/crewai_spec.py`: rules CF-1 to CF-13, three readings of the `and_` memory); the
  contract states the cause matching and splits the router rule into its documented and resolved parts.
- CrewAI study (`studies/crewai/`): spaces of 3 and 4 methods, campaign driver, analysis, manifest, renaming check,
  cause cross-check, minimal cases with replays and emitted regression tests; results in `studies/crewai/results/`;
  the campaign outputs are attached to the release as orchestra-0.2.0-crewai-outputs.tar.gz. Three documented
  divergences are reported in docs/crewai-study.md.
- Core: a silent rule of a single-valued dimension counts in the attribution; readings cut by their bound before the
  engine's event make the instance bound exhausted; adapters can declare late starts and report runs that cannot be
  projected. The GraphFlow tables are unchanged by these changes.
- Emitter: CrewAI tests match causes as the adapter does, complete the expected word past the engine, and check the
  runs per method when the rounds depend on the completion order.
- Tests: CrewAI specification, CrewAI engine (skipped without crewai), stored CrewAI results (skipped without the
  outputs).

## 0.1.0 (2026-12-02)

First release.

- Core (`orchestra/`): the workflow and word model W; bounded enumeration with canonical form and isomorphism
  reduction; reading families with cited rules and rule traces; comparator with first difference and violated
  predicate; classifier with attribution to documented rules and the counterfactual test for silent rules;
  adapter interface, stub agents with gates, isolated workers with timeouts and blocked network and process
  creation; exploration of all answers and completion orders, minimiser, replay, reports with scope lines, and a
  regression-test emitter for GraphFlow and CrewAI.
- AutoGen GraphFlow: contract (docs/contracts/graphflow.md), adapter and specification (24 readings) in
  `orchestra/frameworks/`.
- CrewAI Flow and LangGraph: contracts; CrewAI smoke code and order check (`smoke/crewai/`).
- GraphFlow study (`studies/graphflow/`): spaces, campaign driver, merge and replacement of records, analysis, the
  result tables and manifest, minimal cases with engine replays on 0.6.2, 0.7.5 and the fix builds C1 and C3, and
  their emitted regression tests; the engine fixes C1-C3 as patches of AutoGen 0.7.5. The campaign outputs are
  attached to the release as orchestra-0.1.0-graphflow-outputs.tar.gz.
- Documentation: README, docs/model.md, docs/related-work.md, CONTRIBUTING.md.
