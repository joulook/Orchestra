### docs-B10-V2

Scope: CrewAI Flow 1.15.47 (engine runtime md5 9972f044); space docs (15 workflows); B=10 events, V=2 visits per method; run cap 5000 per workflow; all router labels and all linearisations of completions; rounds compared as multisets; no pruning; readings: R of crewai-flow.md 4.1 (3); methods declared in node order (the canonical order in an enumerated space; the engine can depend on it: docs/crewai-study.md); host h1, 16 workers; PYTHONHASHSEED=0.

Workflows: 15 generated, 15 accepted, 0 rejected; runs 81; explorations truncated 0; worker failures 0.

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 28 | 11 |
| interpretation-sensitive |  | 16 | 1 |
| diverges | early stop | 2 | 1 |
| diverges | missing run | 19 | 5 |
| bound exhausted |  | 16 | 2 |
| diverges (resolution) | | 0 | 0 |
| unresolved | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |

Distinct workflows per outcome (a workflow counts once per outcome even if it has instances in several classes; the class rows above overlap and are not to be summed): conforms 11; interpretation-sensitive 1; diverges 5; bound exhausted 2.

Documentation-silence rate: 16/81 = 0.1975 per instance; 1/15 = 0.0667 per workflow.

2 divergent or unresolved instances differ only at the end state (deciding rules include the readiness rules behind it).

Interpretation-sensitive instances by what the readings that do not allow the word share:

- A-sticky & T-quiescent: 16 instances

Deciding rules of the first reading of R* (every combination):

| outcome | class | violation | rules | instances |
|---|---|---|---|---|
| diverges | missing run | count | CF-12, CF-4 | 17 |
| diverges | missing run | count | CF-3, CF-7 | 2 |
| diverges | early stop | end | CF-3 | 2 |
| total | | | | 21 |

### k3-B10-V2

Scope: CrewAI Flow 1.15.47 (engine runtime md5 9972f044); space k3 (261 workflows); B=10 events, V=2 visits per method; run cap 5000 per workflow; all router labels and all linearisations of completions; rounds compared as multisets; no pruning; readings: R of crewai-flow.md 4.1 (3); methods declared in node order (the canonical order in an enumerated space; the engine can depend on it: docs/crewai-study.md); host h1, 16 workers; PYTHONHASHSEED=0.

Workflows: 261 generated, 261 accepted, 0 rejected; runs 1290; explorations truncated 0; worker failures 0.

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 1049 | 259 |
| interpretation-sensitive |  | 24 | 24 |
| diverges | missing run | 75 | 30 |
| bound exhausted |  | 134 | 47 |
| tool error |  | 8 | 4 |
| diverges (resolution) | | 0 | 0 |
| unresolved | | 0 | 0 |
| spec defect | | 0 | 0 |

Distinct workflows per outcome (a workflow counts once per outcome even if it has instances in several classes; the class rows above overlap and are not to be summed): conforms 259; interpretation-sensitive 24; diverges 30; bound exhausted 47; tool error 4.

Documentation-silence rate: 24/1290 = 0.0186 per instance; 24/261 = 0.0920 per workflow.

Of these:

- bound exhausted after a late start (was diverges / missing run): 30 instances
- tool error: projection inconclusive: 8 instances

Interpretation-sensitive instances by what the readings that do not allow the word share:

- A-sticky & T-quiescent: 24 instances

Deciding rules of the first reading of R* (every combination):

| outcome | class | violation | rules | instances |
|---|---|---|---|---|
| diverges | missing run | count | CF-4, CF-7 | 30 |
| diverges | missing run | count | CF-12, CF-4, CF-7 | 22 |
| diverges | missing run | count | CF-12, CF-4 | 14 |
| diverges | missing run | count | CF-11, CF-12, CF-4, CF-7 | 9 |
| total | | | | 75 |

### k4e4-B10-V2

Scope: CrewAI Flow 1.15.47 (engine runtime md5 9972f044); space k4e4 (3834 workflows); B=10 events, V=2 visits per method; run cap 5000 per workflow; all router labels and all linearisations of completions; rounds compared as multisets; no pruning; readings: R of crewai-flow.md 4.1 (3); methods declared in node order (the canonical order in an enumerated space; the engine can depend on it: docs/crewai-study.md); host h1, 16 workers; PYTHONHASHSEED=0.

Workflows: 3834 generated, 3834 accepted, 0 rejected; runs 88343; explorations truncated 0; worker failures 0.

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 55969 | 3787 |
| interpretation-sensitive |  | 1188 | 156 |
| diverges | early stop | 27 | 18 |
| diverges | missing run | 7613 | 738 |
| bound exhausted |  | 21462 | 596 |
| tool error |  | 2084 | 83 |
| diverges (resolution) | | 0 | 0 |
| unresolved | | 0 | 0 |
| spec defect | | 0 | 0 |

Distinct workflows per outcome (a workflow counts once per outcome even if it has instances in several classes; the class rows above overlap and are not to be summed): conforms 3787; interpretation-sensitive 156; diverges 753; bound exhausted 596; tool error 83.

Documentation-silence rate: 1188/88343 = 0.0134 per instance; 156/3834 = 0.0407 per workflow.

Of these:

- bound exhausted after a late start (was diverges / missing run): 720 instances
- tool error: projection inconclusive: 2084 instances

6 divergent or unresolved instances differ only at the end state (deciding rules include the readiness rules behind it).

Interpretation-sensitive instances by what the readings that do not allow the word share:

- A-sticky & T-quiescent: 1188 instances

Deciding rules of the first reading of R* (every combination):

| outcome | class | violation | rules | instances |
|---|---|---|---|---|
| diverges | missing run | count | CF-12, CF-4, CF-7 | 3001 |
| diverges | missing run | count | CF-4, CF-7 | 2811 |
| diverges | missing run | count | CF-12, CF-4 | 1220 |
| diverges | missing run | count | CF-11, CF-12, CF-4, CF-7 | 251 |
| diverges | missing run | count | CF-4 | 178 |
| diverges | missing run | count | CF-3, CF-7 | 76 |
| diverges | missing run | count | CF-11, CF-12, CF-4 | 52 |
| diverges | missing run | count | CF-11, CF-12, CF-3, CF-7 | 24 |
| diverges | early stop | count | CF-5, CF-7 | 21 |
| diverges | early stop | end | CF-3, CF-7 | 4 |
| diverges | early stop | end | CF-3 | 2 |
| total | | | | 7640 |
