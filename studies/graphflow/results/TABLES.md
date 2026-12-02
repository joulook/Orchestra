### any-062-B6

Scope: AutoGen GraphFlow 0.6.2 (tag 062: v0.6.2; host h1, 16 workers; DiGraph md5 24392575); space any; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 12371 generated, 5976 accepted with E reachable, 4960 rejected (E reachable): engine rule, documented (GF-13) 4960; runs 18359; explorations truncated 0; worker failures 0. Left out: 763 valid workflows whose leaf E is unreachable from the start (the labelled spaces are defined on graphs with E reachable, as the O-drop diagnostic is).

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 8310 | 3381 |
| interpretation-sensitive |  | 1217 | 723 |
| diverges (resolution) | early stop | 6802 | 3513 |
| diverges (resolution) | missing run | 2030 | 796 |
| diverges | | 0 | 0 |
| unresolved | | 0 | 0 |
| bound exhausted | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 4960 |

Documentation-silence rate: 1217/18359 = 0.0663 per instance; 723/5976 = 0.1210 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- E-all: 1169 instances
- G-step-end: 32 instances
- G-own: 16 instances

Deciding rules of the first reading of R* (instances):

| outcome | violation | rules | instances |
|---|---|---|---|
| diverges (resolution) | count | GF-3, GF-4, GF-5, GF-6, GF-8 | 6178 |
| diverges (resolution) | count | GF-3, GF-4, GF-5, GF-5a, GF-6, GF-8 | 2654 |
| total | | | 8832 |

### any-075-B6-identity

Scope: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h1, 16 workers; DiGraph md5 c56148b2); space any; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 12371 generated, 5164 accepted with E reachable, 5772 rejected (E reachable): engine rule, documented (GF-13) 5772; runs 15910; explorations truncated 0; worker failures 0. Left out: 655 valid workflows whose leaf E is unreachable from the start (the labelled spaces are defined on graphs with E reachable, as the O-drop diagnostic is).

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 7042 | 2840 |
| interpretation-sensitive |  | 1181 | 698 |
| diverges (resolution) | early stop | 5805 | 2990 |
| diverges (resolution) | missing run | 1882 | 758 |
| diverges | | 0 | 0 |
| unresolved | | 0 | 0 |
| bound exhausted | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 5772 |

Documentation-silence rate: 1181/15910 = 0.0742 per instance; 698/5164 = 0.1352 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- E-all: 1165 instances
- G-step-end: 12 instances
- G-own: 4 instances

Deciding rules of the first reading of R* (instances):

| outcome | violation | rules | instances |
|---|---|---|---|
| diverges (resolution) | count | GF-3, GF-4, GF-5, GF-6, GF-8 | 5548 |
| diverges (resolution) | count | GF-3, GF-4, GF-5, GF-5a, GF-6, GF-8 | 2139 |
| total | | | 7687 |

### any-075-B6

Scope: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h1, 16 workers; DiGraph md5 c56148b2); space any; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 12371 generated, 5164 accepted with E reachable, 5772 rejected (E reachable): engine rule, documented (GF-13) 5772; runs 16261; explorations truncated 0; worker failures 0. Left out: 655 valid workflows whose leaf E is unreachable from the start (the labelled spaces are defined on graphs with E reachable, as the O-drop diagnostic is).

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 7235 | 2840 |
| interpretation-sensitive |  | 1217 | 723 |
| diverges (resolution) | early stop | 5829 | 2990 |
| diverges (resolution) | missing run | 1980 | 758 |
| diverges | | 0 | 0 |
| unresolved | | 0 | 0 |
| bound exhausted | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 5772 |

Documentation-silence rate: 1217/16261 = 0.0748 per instance; 723/5164 = 0.1400 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- E-all: 1169 instances
- G-step-end: 32 instances
- G-own: 16 instances

Deciding rules of the first reading of R* (instances):

| outcome | violation | rules | instances |
|---|---|---|---|
| diverges (resolution) | count | GF-3, GF-4, GF-5, GF-6, GF-8 | 5648 |
| diverges (resolution) | count | GF-3, GF-4, GF-5, GF-5a, GF-6, GF-8 | 2161 |
| total | | | 7809 |

### any-c1-B6-identity

Scope: AutoGen GraphFlow 0.7.5 (tag c1: fix commit C1 on v0.7.5; run split across hosts (h1 16 workers: 7921 workflows; h2 32 workers shard 0/6: 742 workflows; h2 32 workers shard 1/6: 740 workflows; h3 32 workers shard 2/6: 744 workflows; h3 32 workers shard 3/6: 741 workflows; h4 32 workers shard 4/6: 742 workflows; h4 32 workers shard 5/6: 741 workflows; merged by id, every id once); 11607 records classified at commit 84899f0 and 764 re-explored and classified at commit d3942cb on h1, h2, h3 (the workflows with an end-state attribution), backed by a control sample of 200 other workflows re-explored at d3942cb and identical to their base records; DiGraph md5 ba74a6ba); space any; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 12371 generated, 5164 accepted with E reachable, 5772 rejected (E reachable): engine rule, documented (GF-13) 5772; runs 9567565; explorations truncated 324; worker failures 0. Left out: 655 valid workflows whose leaf E is unreachable from the start (the labelled spaces are defined on graphs with E reachable, as the O-drop diagnostic is).

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 286770 | 4212 |
| interpretation-sensitive |  | 4697295 | 2194 |
| diverges | extra run | 1150621 | 528 |
| diverges (resolution) | extra run | 1415285 | 566 |
| unresolved | early stop | 2138 | 83 |
| unresolved | extra run | 812727 | 526 |
| unresolved | missing run | 5958 | 32 |
| bound exhausted |  | 1196771 | 1468 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 5772 |

Of the divergent and unresolved instances, 120724 differ from the readings of R* only at the end state; their deciding rules are GF-12 or GF-15 with the readiness rules behind the end state (graphflow.md 4.4).

Documentation-silence rate: 4697295/9567565 = 0.4910 per instance; 2194/5164 = 0.4249 per workflow. Not comparable with other files per instance: 324 explorations stopped at the run cap, so their instances are a prefix of the depth-first order.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- G-step-end: 3900825 instances
- (no single value): 540998 instances
- C-sticky: 195273 instances
- C-sticky & G-own: 32016 instances
- G-own: 17414 instances
- E-all: 10769 instances

Deciding rules of the first reading of R* (instances):

| outcome | violation | rules | instances |
|---|---|---|---|
| diverges (resolution) | count | GF-3, GF-4, GF-5, GF-5a, GF-6 | 1377147 |
| diverges | count | GF-3, GF-4, GF-5, GF-6 | 1150621 |
| unresolved | count | GF-3, GF-3s, GF-4, GF-5, GF-6, GF-9 | 271148 |
| unresolved | count | GF-3, GF-3s, GF-4, GF-5, GF-6 | 227999 |
| unresolved | count | GF-3, GF-4, GF-5, GF-6, GF-9 | 203532 |
| unresolved | end | GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-5a, GF-6, GF-8, GF-9 | 40433 |
| unresolved | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-5a, GF-6, GF-8, GF-9 | 38695 |
| diverges (resolution) | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-5a, GF-6, GF-8 | 37788 |
| unresolved | count | GF-3, GF-4, GF-5, GF-5a, GF-6 | 19708 |
| unresolved | count | GF-3, GF-3s, GF-4, GF-5, GF-5a, GF-6, GF-8, GF-9 | 6580 |
| unresolved | count | GF-3, GF-3s, GF-4, GF-5, GF-6, GF-8, GF-9 | 4506 |
| unresolved | count | GF-3, GF-4, GF-5, GF-6 | 4500 |
| unresolved | end | GF-15, GF-3, GF-3s, GF-4, GF-5, GF-6, GF-9 | 1104 |
| unresolved | end | GF-15, GF-3, GF-4, GF-5, GF-6, GF-9 | 910 |
| unresolved | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-8, GF-9 | 716 |
| unresolved | end | GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-6, GF-8, GF-9 | 708 |
| diverges (resolution) | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-8 | 350 |
| unresolved | count | GF-3, GF-3s, GF-4, GF-5, GF-6, GF-8 | 264 |
| unresolved | end | GF-15, GF-3, GF-3s, GF-4, GF-5, GF-6 | 20 |
| total | | | 3386729 |

### default-062-B6

Scope: AutoGen GraphFlow 0.6.2 (tag 062: v0.6.2; host h1, 16 workers; DiGraph md5 24392575); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 3375 generated, 1594 accepted with E reachable, 1166 rejected (E reachable): engine rule, documented (GF-13) 1166; runs 4814; explorations truncated 0; worker failures 0. Left out: 341 valid workflows whose leaf E is unreachable from the start (the labelled spaces are defined on graphs with E reachable, as the O-drop diagnostic is).

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 4089 | 1248 |
| interpretation-sensitive |  | 725 | 374 |
| diverges | | 0 | 0 |
| diverges (resolution) | | 0 | 0 |
| unresolved | | 0 | 0 |
| bound exhausted | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 1166 |

Documentation-silence rate: 725/4814 = 0.1506 per instance; 374/1594 = 0.2346 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- E-all: 693 instances
- G-step-end: 32 instances

### default-075-B6

Scope: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h1, 16 workers; DiGraph md5 c56148b2); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 3375 generated, 1446 accepted with E reachable, 1314 rejected (E reachable): engine rule, documented (GF-13) 1314; runs 4454; explorations truncated 0; worker failures 0. Left out: 309 valid workflows whose leaf E is unreachable from the start (the labelled spaces are defined on graphs with E reachable, as the O-drop diagnostic is).

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 3729 | 1100 |
| interpretation-sensitive |  | 725 | 374 |
| diverges | | 0 | 0 |
| diverges (resolution) | | 0 | 0 |
| unresolved | | 0 | 0 |
| bound exhausted | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 1314 |

Documentation-silence rate: 725/4454 = 0.1628 per instance; 374/1446 = 0.2586 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- E-all: 693 instances
- G-step-end: 32 instances

### default-base-B6

Scope: AutoGen GraphFlow 0.6.2 (tag base: pre-#6711 (0.6.2 with c5b893d3's DiGraph/builder); host h4, 32 workers; DiGraph md5 1b0b56a3); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 3375 generated, 1594 accepted with E reachable, 1166 rejected (E reachable): engine rule, documented (GF-13) 1166; runs 2673365; explorations truncated 111; worker failures 0. Left out: 341 valid workflows whose leaf E is unreachable from the start (the labelled spaces are defined on graphs with E reachable, as the O-drop diagnostic is).

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 3404 | 1093 |
| interpretation-sensitive |  | 677 | 356 |
| diverges (resolution) | extra run | 2669284 | 402 |
| diverges | | 0 | 0 |
| unresolved | | 0 | 0 |
| bound exhausted | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 1166 |

Documentation-silence rate: 677/2673365 = 0.0003 per instance; 356/1594 = 0.2233 per workflow. Not comparable with other files per instance: 111 explorations stopped at the run cap, so their instances are a prefix of the depth-first order.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- E-all: 645 instances
- G-step-end: 32 instances

Deciding rules of the first reading of R* (instances):

| outcome | violation | rules | instances |
|---|---|---|---|
| diverges (resolution) | count | GF-3, GF-4, GF-5, GF-5a, GF-6 | 2669284 |
| total | | | 2669284 |

### default-c1-B6

Scope: AutoGen GraphFlow 0.7.5 (tag c1: fix commit C1 on v0.7.5; host h1, 16 workers; DiGraph md5 ba74a6ba); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 3375 generated, 1446 accepted with E reachable, 1314 rejected (E reachable): engine rule, documented (GF-13) 1314; runs 4454; explorations truncated 0; worker failures 0. Left out: 309 valid workflows whose leaf E is unreachable from the start (the labelled spaces are defined on graphs with E reachable, as the O-drop diagnostic is).

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 3729 | 1100 |
| interpretation-sensitive |  | 725 | 374 |
| diverges | | 0 | 0 |
| diverges (resolution) | | 0 | 0 |
| unresolved | | 0 | 0 |
| bound exhausted | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 1314 |

Documentation-silence rate: 725/4454 = 0.1628 per instance; 374/1446 = 0.2586 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- E-all: 693 instances
- G-step-end: 32 instances

### default-c2-B6

Scope: AutoGen GraphFlow 0.7.5 (tag c2: C1+C2 on v0.7.5; host h4, 32 workers; DiGraph md5 973b68c0); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 3375 generated, 1446 accepted with E reachable, 1314 rejected (E reachable): engine rule, documented (GF-13) 1314; runs 2426873; explorations truncated 102; worker failures 0. Left out: 309 valid workflows whose leaf E is unreachable from the start (the labelled spaces are defined on graphs with E reachable, as the O-drop diagnostic is).

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 3091 | 959 |
| interpretation-sensitive |  | 677 | 356 |
| diverges (resolution) | extra run | 2423105 | 374 |
| diverges | | 0 | 0 |
| unresolved | | 0 | 0 |
| bound exhausted | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 1314 |

Documentation-silence rate: 677/2426873 = 0.0003 per instance; 356/1446 = 0.2462 per workflow. Not comparable with other files per instance: 102 explorations stopped at the run cap, so their instances are a prefix of the depth-first order.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- E-all: 645 instances
- G-step-end: 32 instances

Deciding rules of the first reading of R* (instances):

| outcome | violation | rules | instances |
|---|---|---|---|
| diverges (resolution) | count | GF-3, GF-4, GF-5, GF-5a, GF-6 | 2423105 |
| total | | | 2423105 |

### default-c3-B6

Scope: AutoGen GraphFlow 0.7.5 (tag c3: C1+C2+C3 on v0.7.5 (cumulative); host h3, 32 workers; 6 records lost to worker failures re-explored at commit d3942cb on h3 and replaced, the other 3369 classified at dafcfe5; DiGraph md5 e47f4a11); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 3375 generated, 1446 accepted with E reachable, 1314 rejected (E reachable): engine rule, documented (GF-13) 1314; runs 2426873; explorations truncated 102; worker failures 0. Left out: 309 valid workflows whose leaf E is unreachable from the start (the labelled spaces are defined on graphs with E reachable, as the O-drop diagnostic is).

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 3091 | 959 |
| interpretation-sensitive |  | 677 | 356 |
| diverges (resolution) | extra run | 2423105 | 374 |
| diverges | | 0 | 0 |
| unresolved | | 0 | 0 |
| bound exhausted | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 1314 |

Documentation-silence rate: 677/2426873 = 0.0003 per instance; 356/1446 = 0.2462 per workflow. Not comparable with other files per instance: 102 explorations stopped at the run cap, so their instances are a prefix of the depth-first order.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- E-all: 645 instances
- G-step-end: 32 instances

Deciding rules of the first reading of R* (instances):

| outcome | violation | rules | instances |
|---|---|---|---|
| diverges (resolution) | count | GF-3, GF-4, GF-5, GF-5a, GF-6 | 2423105 |
| total | | | 2423105 |

### docs-062-B6

Scope: AutoGen GraphFlow 0.6.2 (tag 062: v0.6.2; host h1, 16 workers; DiGraph md5 24392575); space docs; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 16 generated, 13 accepted with E reachable, 3 rejected (E reachable): engine rule, undocumented (graphflow.md 8.2) 2, engine rule, documented (GF-14) 1; runs 2631; explorations truncated 0; worker failures 0.

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 35 | 12 |
| interpretation-sensitive |  | 2592 | 3 |
| bound exhausted |  | 4 | 2 |
| diverges | | 0 | 0 |
| diverges (resolution) | | 0 | 0 |
| unresolved | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-14) | | - | 1 |
| rejected: engine rule, undocumented (graphflow.md 8.2) | | - | 2 |

Documentation-silence rate: 2592/2631 = 0.9852 per instance; 3/13 = 0.2308 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- (no single value): 1848 instances
- C-sticky & M-per-group: 738 instances
- M-once: 6 instances

### docs-075-B6

Scope: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h1, 16 workers; DiGraph md5 c56148b2); space docs; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 16 generated, 13 accepted with E reachable, 3 rejected (E reachable): engine rule, undocumented (graphflow.md 8.2) 2, engine rule, documented (GF-14) 1; runs 2631; explorations truncated 0; worker failures 0.

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 35 | 12 |
| interpretation-sensitive |  | 2592 | 3 |
| bound exhausted |  | 4 | 2 |
| diverges | | 0 | 0 |
| diverges (resolution) | | 0 | 0 |
| unresolved | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-14) | | - | 1 |
| rejected: engine rule, undocumented (graphflow.md 8.2) | | - | 2 |

Documentation-silence rate: 2592/2631 = 0.9852 per instance; 3/13 = 0.2308 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- (no single value): 1848 instances
- C-sticky & M-per-group: 738 instances
- M-once: 6 instances

### docs-base-B6

Scope: AutoGen GraphFlow 0.6.2 (tag base: pre-#6711 (0.6.2 with c5b893d3's DiGraph/builder); host h1, 16 workers; DiGraph md5 1b0b56a3); space docs; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 16 generated, 10 accepted with E reachable, 6 rejected (E reachable): engine rule, other: DiGraphBuilder.add_edge() got an unexpected keyword argument 5, engine rule, documented (GF-14) 1; runs 27; explorations truncated 0; worker failures 0.

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 23 | 10 |
| bound exhausted |  | 4 | 2 |
| interpretation-sensitive | | 0 | 0 |
| diverges | | 0 | 0 |
| diverges (resolution) | | 0 | 0 |
| unresolved | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-14) | | - | 1 |
| rejected: engine rule, other: DiGraphBuilder.add_edge() got an unexpected keyword argument | | - | 5 |

Documentation-silence rate: 0/27 = 0.0000 per instance; 0/10 = 0.0000 per workflow.

### docs-c1-B6

Scope: AutoGen GraphFlow 0.7.5 (tag c1: fix commit C1 on v0.7.5; host h1, 16 workers; DiGraph md5 ba74a6ba); space docs; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 16 generated, 13 accepted with E reachable, 3 rejected (E reachable): engine rule, undocumented (graphflow.md 8.2) 2, engine rule, documented (GF-14) 1; runs 2631; explorations truncated 0; worker failures 0.

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 35 | 12 |
| interpretation-sensitive |  | 2592 | 3 |
| bound exhausted |  | 4 | 2 |
| diverges | | 0 | 0 |
| diverges (resolution) | | 0 | 0 |
| unresolved | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-14) | | - | 1 |
| rejected: engine rule, undocumented (graphflow.md 8.2) | | - | 2 |

Documentation-silence rate: 2592/2631 = 0.9852 per instance; 3/13 = 0.2308 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- (no single value): 1848 instances
- C-sticky & M-per-group: 738 instances
- M-once: 6 instances

### docs-c2-B6

Scope: AutoGen GraphFlow 0.7.5 (tag c2: C1+C2 on v0.7.5; host h1, 16 workers; DiGraph md5 973b68c0); space docs; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 16 generated, 13 accepted with E reachable, 3 rejected (E reachable): engine rule, undocumented (graphflow.md 8.2) 2, engine rule, documented (GF-14) 1; runs 2631; explorations truncated 0; worker failures 0.

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 35 | 12 |
| interpretation-sensitive |  | 2592 | 3 |
| bound exhausted |  | 4 | 2 |
| diverges | | 0 | 0 |
| diverges (resolution) | | 0 | 0 |
| unresolved | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-14) | | - | 1 |
| rejected: engine rule, undocumented (graphflow.md 8.2) | | - | 2 |

Documentation-silence rate: 2592/2631 = 0.9852 per instance; 3/13 = 0.2308 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- (no single value): 1848 instances
- C-sticky & M-per-group: 738 instances
- M-once: 6 instances

### docs-c3-B6

Scope: AutoGen GraphFlow 0.7.5 (tag c3: C1+C2+C3 on v0.7.5 (cumulative); host h1, 16 workers; DiGraph md5 e47f4a11); space docs; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 16 generated, 13 accepted with E reachable, 3 rejected (E reachable): engine rule, undocumented (graphflow.md 8.2) 2, engine rule, documented (GF-14) 1; runs 2631; explorations truncated 0; worker failures 0.

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 35 | 12 |
| interpretation-sensitive |  | 2592 | 3 |
| bound exhausted |  | 4 | 2 |
| diverges | | 0 | 0 |
| diverges (resolution) | | 0 | 0 |
| unresolved | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-14) | | - | 1 |
| rejected: engine rule, undocumented (graphflow.md 8.2) | | - | 2 |

Documentation-silence rate: 2592/2631 = 0.9852 per instance; 3/13 = 0.2308 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- (no single value): 1848 instances
- C-sticky & M-per-group: 738 instances
- M-per-group: 6 instances

### groups-075-B3-identity

Scope: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h2, 32 workers; DiGraph md5 c56148b2); space groups; B=3 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 30656 generated, 14232 accepted with E reachable, 16424 rejected (E reachable): engine rule, documented (GF-13) 16424; runs 158796; explorations truncated 0; worker failures 0.

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 48420 | 10896 |
| interpretation-sensitive |  | 86512 | 7080 |
| diverges (resolution) | extra run | 1028 | 354 |
| unresolved | extra run | 4472 | 1464 |
| bound exhausted |  | 18364 | 3212 |
| diverges | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 16424 |

Of the divergent and unresolved instances, 5500 differ from the readings of R* only at the end state; their deciding rules are GF-12 or GF-15 with the readiness rules behind the end state (graphflow.md 4.4).

Documentation-silence rate: 86512/158796 = 0.5448 per instance; 7080/14232 = 0.4975 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- C-sticky & M-per-group: 52728 instances
- (no single value): 13980 instances
- E-all: 7264 instances
- C-sticky: 5726 instances
- M-once: 3364 instances
- G-step-end: 2012 instances
- G-step-end & M-per-group: 452 instances
- M-per-group: 432 instances
- C-node: 284 instances
- C-sticky & G-own: 246 instances
- G-own: 24 instances

Deciding rules of the first reading of R* (instances):

| outcome | violation | rules | instances |
|---|---|---|---|
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-8, GF-9 | 1778 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-7, GF-8, GF-9 | 1608 |
| diverges (resolution) | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-8 | 540 |
| diverges (resolution) | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-7, GF-8 | 488 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-6, GF-7, GF-8, GF-9 | 432 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-9 | 254 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-7, GF-9 | 232 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-8, GF-9 | 112 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-6, GF-7, GF-9 | 24 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-9 | 16 |
| unresolved | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-7, GF-8 | 16 |
| total | | | 5500 |

### groups-c1-B3-identity

Scope: AutoGen GraphFlow 0.7.5 (tag c1: fix commit C1 on v0.7.5; host h2, 32 workers; DiGraph md5 ba74a6ba); space groups; B=3 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 30656 generated, 14232 accepted with E reachable, 16424 rejected (E reachable): engine rule, documented (GF-13) 16424; runs 158796; explorations truncated 0; worker failures 0.

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 48420 | 10896 |
| interpretation-sensitive |  | 86512 | 7080 |
| diverges (resolution) | extra run | 1028 | 354 |
| unresolved | extra run | 4472 | 1464 |
| bound exhausted |  | 18364 | 3212 |
| diverges | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 16424 |

Of the divergent and unresolved instances, 5500 differ from the readings of R* only at the end state; their deciding rules are GF-12 or GF-15 with the readiness rules behind the end state (graphflow.md 4.4).

Documentation-silence rate: 86512/158796 = 0.5448 per instance; 7080/14232 = 0.4975 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- C-sticky & M-per-group: 52728 instances
- (no single value): 13980 instances
- E-all: 7264 instances
- C-sticky: 5726 instances
- M-once: 3364 instances
- G-step-end: 2012 instances
- G-step-end & M-per-group: 452 instances
- M-per-group: 432 instances
- C-node: 284 instances
- C-sticky & G-own: 246 instances
- G-own: 24 instances

Deciding rules of the first reading of R* (instances):

| outcome | violation | rules | instances |
|---|---|---|---|
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-8, GF-9 | 1778 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-7, GF-8, GF-9 | 1608 |
| diverges (resolution) | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-8 | 540 |
| diverges (resolution) | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-7, GF-8 | 488 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-6, GF-7, GF-8, GF-9 | 432 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-9 | 254 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-7, GF-9 | 232 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-8, GF-9 | 112 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-6, GF-7, GF-9 | 24 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-9 | 16 |
| unresolved | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-7, GF-8 | 16 |
| total | | | 5500 |

### groups-c3-B3-identity

Scope: AutoGen GraphFlow 0.7.5 (tag c3: C1+C2+C3 on v0.7.5 (cumulative); host h3, 32 workers; 9 records lost to worker failures re-explored at commit d3942cb on h1 and replaced, the other 30647 classified at dafcfe5; DiGraph md5 e47f4a11); space groups; B=3 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

Workflows: 30656 generated, 14232 accepted with E reachable, 16424 rejected (E reachable): engine rule, documented (GF-13) 16424; runs 348024; explorations truncated 0; worker failures 0.

| outcome | class | instances | workflows |
|---|---|---|---|
| conforms |  | 41444 | 9948 |
| interpretation-sensitive |  | 73080 | 6748 |
| diverges (resolution) | extra run | 196776 | 3462 |
| unresolved | extra run | 19440 | 1648 |
| bound exhausted |  | 17284 | 3184 |
| diverges | | 0 | 0 |
| tool error | | 0 | 0 |
| spec defect | | 0 | 0 |
| rejected: engine rule, documented (GF-13) | | - | 16424 |

Of the divergent and unresolved instances, 5240 differ from the readings of R* only at the end state; their deciding rules are GF-12 or GF-15 with the readiness rules behind the end state (graphflow.md 4.4).

Documentation-silence rate: 73080/348024 = 0.2100 per instance; 6748/14232 = 0.4741 per workflow.

Interpretation-sensitive instances by what the readings that do not allow the word share:

- C-sticky & M-per-group: 45064 instances
- (no single value): 11068 instances
- E-all: 7016 instances
- C-sticky: 5122 instances
- G-step-end: 2012 instances
- M-per-group: 1652 instances
- G-step-end & M-per-group: 452 instances
- C-node: 284 instances
- C-sticky & G-own: 246 instances
- G-own & M-per-group: 140 instances
- G-own: 24 instances

Deciding rules of the first reading of R* (instances):

| outcome | violation | rules | instances |
|---|---|---|---|
| diverges (resolution) | count | GF-3, GF-4, GF-5, GF-5a, GF-6 | 195760 |
| unresolved | count | GF-3, GF-4, GF-5, GF-5a, GF-6 | 15216 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-8, GF-9 | 1708 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-7, GF-8, GF-9 | 1672 |
| diverges (resolution) | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-8 | 528 |
| diverges (resolution) | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-7, GF-8 | 488 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-9 | 244 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-7, GF-9 | 232 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-6, GF-7, GF-8, GF-9 | 168 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-8, GF-9 | 140 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-6, GF-7, GF-9 | 24 |
| unresolved | end | GF-10, GF-12, GF-2, GF-3, GF-3s, GF-4, GF-5, GF-5a, GF-6, GF-7, GF-9 | 20 |
| unresolved | end | GF-12, GF-2, GF-3, GF-4, GF-5, GF-6, GF-7, GF-8 | 16 |
| total | | | 216216 |

## O-drop diagnostic across versions

O-drop: a taken edge's target never runs before a natural stop (per run; a workflow counts if one of its runs drops). Scope: as in each file's table.

- default space, base: accepted with E reachable 1594; O-drop 1328
- default space, 062: accepted with E reachable 1594; O-drop 1440
- default space, 075: accepted with E reachable 1446; O-drop 1298
- default space, c1: accepted with E reachable 1446; O-drop 1298
- default space, c2: accepted with E reachable 1446; O-drop 1196
- default space, c3: accepted with E reachable 1446; O-drop 1196
- default: base -> 062 on 1594 common: newly dropping 112 (with a self loop 112), repaired 0 (with a self loop 0)
- default: base -> 075 on 1446 common: newly dropping 94 (with a self loop 94), repaired 0 (with a self loop 0)
- default: 075 -> c1 on 1446 common: newly dropping 0 (with a self loop 0), repaired 0 (with a self loop 0)
- default: 075 -> c2 on 1446 common: newly dropping 0 (with a self loop 0), repaired 102 (with a self loop 102)
- default: 075 -> c3 on 1446 common: newly dropping 0 (with a self loop 0), repaired 102 (with a self loop 102)
- any space, 062: accepted with E reachable 5976; O-drop 5736
- any space, 075: accepted with E reachable 5164; O-drop 4940
- any space, identity orders: 075 -> c1 on 5164 common: O-drop 4940 -> 3552; newly dropping 6, repaired 1394 (with a self loop 920)

## GF-8 in the deciding rules (first reading of R*), workflows per file

count-attributed: GF-8 decides a node's count in a round; end-state: GF-8 is among the readiness rules behind an end-state difference (graphflow.md 4.4). Scope: as in each file's table.

| file | count-attributed GF-8 | end-state GF-8 (diverges (resolution)) | end-state GF-8 (unresolved) | count GF-8 (unresolved) | any GF-8 |
|---|---|---|---|---|---|
| any-062-B6 | 3905 | 0 | 0 | 0 | 3905 |
| any-075-B6-identity | 3363 | 0 | 0 | 0 | 3363 |
| any-075-B6 | 3363 | 0 | 0 | 0 | 3363 |
| any-c1-B6-identity | 0 | 566 | 506 | 40 | 736 |
| groups-075-B3-identity | 0 | 354 | 1266 | 0 | 1574 |
| groups-c1-B3-identity | 0 | 354 | 1266 | 0 | 1574 |
| groups-c3-B3-identity | 0 | 346 | 1238 | 0 | 1538 |

## Workflows by deciding rule (first reading of R*), per file

- any-062-B6, GF-5a: diverges (resolution) (self loop) 1455 workflows
- any-062-B6, GF-8: diverges (resolution) 961 workflows; diverges (resolution) (self loop) 2944 workflows
- any-062-B6, GF-6: diverges (resolution) 961 workflows; diverges (resolution) (self loop) 2944 workflows
- any-062-B6, GF-3: diverges (resolution) 961 workflows; diverges (resolution) (self loop) 2944 workflows
- any-075-B6-identity, GF-5a: diverges (resolution) (self loop) 1161 workflows
- any-075-B6-identity, GF-8: diverges (resolution) 961 workflows; diverges (resolution) (self loop) 2402 workflows
- any-075-B6-identity, GF-6: diverges (resolution) 961 workflows; diverges (resolution) (self loop) 2402 workflows
- any-075-B6-identity, GF-3: diverges (resolution) 961 workflows; diverges (resolution) (self loop) 2402 workflows
- any-075-B6, GF-5a: diverges (resolution) (self loop) 1161 workflows
- any-075-B6, GF-8: diverges (resolution) 961 workflows; diverges (resolution) (self loop) 2402 workflows
- any-075-B6, GF-6: diverges (resolution) 961 workflows; diverges (resolution) (self loop) 2402 workflows
- any-075-B6, GF-3: diverges (resolution) 961 workflows; diverges (resolution) (self loop) 2402 workflows
- any-c1-B6-identity, GF-5a: diverges (resolution) (self loop) 542 workflows; unresolved (self loop) 470 workflows
- any-c1-B6-identity, GF-8: diverges (resolution) 24 workflows; diverges (resolution) (self loop) 542 workflows; unresolved 36 workflows; unresolved (self loop) 470 workflows
- any-c1-B6-identity, GF-6: diverges 106 workflows; diverges (self loop) 422 workflows; diverges (resolution) 24 workflows; diverges (resolution) (self loop) 542 workflows; unresolved 44 workflows; unresolved (self loop) 482 workflows
- any-c1-B6-identity, GF-3: diverges 106 workflows; diverges (self loop) 422 workflows; diverges (resolution) 24 workflows; diverges (resolution) (self loop) 542 workflows; unresolved 44 workflows; unresolved (self loop) 482 workflows
- default-base-B6, GF-5a: diverges (resolution) (self loop) 402 workflows
- default-base-B6, GF-6: diverges (resolution) (self loop) 402 workflows
- default-base-B6, GF-3: diverges (resolution) (self loop) 402 workflows
- default-c2-B6, GF-5a: diverges (resolution) (self loop) 374 workflows
- default-c2-B6, GF-6: diverges (resolution) (self loop) 374 workflows
- default-c2-B6, GF-3: diverges (resolution) (self loop) 374 workflows
- default-c3-B6, GF-5a: diverges (resolution) (self loop) 374 workflows
- default-c3-B6, GF-6: diverges (resolution) (self loop) 374 workflows
- default-c3-B6, GF-3: diverges (resolution) (self loop) 374 workflows
- groups-075-B3-identity, GF-5a: diverges (resolution) (self loop) 152 workflows; unresolved (self loop) 608 workflows
- groups-075-B3-identity, GF-8: diverges (resolution) (self loop) 354 workflows; unresolved 84 workflows; unresolved (self loop) 1182 workflows
- groups-075-B3-identity, GF-6: diverges (resolution) (self loop) 354 workflows; unresolved 112 workflows; unresolved (self loop) 1352 workflows
- groups-075-B3-identity, GF-3: diverges (resolution) (self loop) 354 workflows; unresolved 112 workflows; unresolved (self loop) 1352 workflows
- groups-c1-B3-identity, GF-5a: diverges (resolution) (self loop) 152 workflows; unresolved (self loop) 608 workflows
- groups-c1-B3-identity, GF-8: diverges (resolution) (self loop) 354 workflows; unresolved 84 workflows; unresolved (self loop) 1182 workflows
- groups-c1-B3-identity, GF-6: diverges (resolution) (self loop) 354 workflows; unresolved 112 workflows; unresolved (self loop) 1352 workflows
- groups-c1-B3-identity, GF-3: diverges (resolution) (self loop) 354 workflows; unresolved 112 workflows; unresolved (self loop) 1352 workflows
- groups-c3-B3-identity, GF-5a: diverges (resolution) (self loop) 3260 workflows; unresolved (self loop) 792 workflows
- groups-c3-B3-identity, GF-8: diverges (resolution) (self loop) 346 workflows; unresolved 84 workflows; unresolved (self loop) 1154 workflows
- groups-c3-B3-identity, GF-6: diverges (resolution) (self loop) 3462 workflows; unresolved 112 workflows; unresolved (self loop) 1536 workflows
- groups-c3-B3-identity, GF-3: diverges (resolution) (self loop) 3462 workflows; unresolved 112 workflows; unresolved (self loop) 1536 workflows

## Summary per version and commit (workflows; instances in the tables above)

| file | commit | accepted | conforms only | interp.-sensitive | diverges | div. (resolution) | unresolved | bound exhausted | tool error | rejected | silence/instance | silence/workflow |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| any-062-B6 | v0.6.2 | 5976 | 1633 | 723 | 0 | 3905 | 0 | 0 | 0 | 4960 | 1217/18359 | 723/5976 |
| any-075-B6-identity | v0.7.5 (DiGraph identical to main 8390985) | 5164 | 1379 | 698 | 0 | 3363 | 0 | 0 | 0 | 5772 | 1181/15910 | 698/5164 |
| any-075-B6 | v0.7.5 (DiGraph identical to main 8390985) | 5164 | 1363 | 723 | 0 | 3363 | 0 | 0 | 0 | 5772 | 1217/16261 | 723/5164 |
| any-c1-B6-identity | fix commit C1 on v0.7.5 | 5164 | 2446 | 2194 | 528 | 566 | 526 | 1468 | 0 | 5772 | 4697295/9567565 | 2194/5164 |
| default-062-B6 | v0.6.2 | 1594 | 1220 | 374 | 0 | 0 | 0 | 0 | 0 | 1166 | 725/4814 | 374/1594 |
| default-075-B6 | v0.7.5 (DiGraph identical to main 8390985) | 1446 | 1072 | 374 | 0 | 0 | 0 | 0 | 0 | 1314 | 725/4454 | 374/1446 |
| default-base-B6 | pre-#6711 (0.6.2 with c5b893d3's DiGraph/builder) | 1594 | 854 | 356 | 0 | 402 | 0 | 0 | 0 | 1166 | 677/2673365 | 356/1594 |
| default-c1-B6 | fix commit C1 on v0.7.5 | 1446 | 1072 | 374 | 0 | 0 | 0 | 0 | 0 | 1314 | 725/4454 | 374/1446 |
| default-c2-B6 | C1+C2 on v0.7.5 | 1446 | 734 | 356 | 0 | 374 | 0 | 0 | 0 | 1314 | 677/2426873 | 356/1446 |
| default-c3-B6 | C1+C2+C3 on v0.7.5 (cumulative) | 1446 | 734 | 356 | 0 | 374 | 0 | 0 | 0 | 1314 | 677/2426873 | 356/1446 |
| docs-062-B6 | v0.6.2 | 13 | 8 | 3 | 0 | 0 | 0 | 2 | 0 | 3 | 2592/2631 | 3/13 |
| docs-075-B6 | v0.7.5 (DiGraph identical to main 8390985) | 13 | 8 | 3 | 0 | 0 | 0 | 2 | 0 | 3 | 2592/2631 | 3/13 |
| docs-base-B6 | pre-#6711 (0.6.2 with c5b893d3's DiGraph/builder) | 10 | 8 | 0 | 0 | 0 | 0 | 2 | 0 | 6 | 0/27 | 0/10 |
| docs-c1-B6 | fix commit C1 on v0.7.5 | 13 | 8 | 3 | 0 | 0 | 0 | 2 | 0 | 3 | 2592/2631 | 3/13 |
| docs-c2-B6 | C1+C2 on v0.7.5 | 13 | 8 | 3 | 0 | 0 | 0 | 2 | 0 | 3 | 2592/2631 | 3/13 |
| docs-c3-B6 | C1+C2+C3 on v0.7.5 (cumulative) | 13 | 8 | 3 | 0 | 0 | 0 | 2 | 0 | 3 | 2592/2631 | 3/13 |
| groups-075-B3-identity | v0.7.5 (DiGraph identical to main 8390985) | 14232 | 5480 | 7080 | 0 | 354 | 1464 | 3212 | 0 | 16424 | 86512/158796 | 7080/14232 |
| groups-c1-B3-identity | fix commit C1 on v0.7.5 | 14232 | 5480 | 7080 | 0 | 354 | 1464 | 3212 | 0 | 16424 | 86512/158796 | 7080/14232 |
| groups-c3-B3-identity | C1+C2+C3 on v0.7.5 (cumulative) | 14232 | 3624 | 6748 | 0 | 3462 | 1648 | 3184 | 0 | 16424 | 73080/348024 | 6748/14232 |

A workflow is counted in every column one of its instances falls in (columns overlap); 'conforms only' = every instance conforms. Rejected: by validity, E reachable (split documented / undocumented in each file's table). Scope of each row:

- any-062-B6: AutoGen GraphFlow 0.6.2 (tag 062: v0.6.2; host h1, 16 workers; DiGraph md5 24392575); space any; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- any-075-B6-identity: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h1, 16 workers; DiGraph md5 c56148b2); space any; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- any-075-B6: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h1, 16 workers; DiGraph md5 c56148b2); space any; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- any-c1-B6-identity: AutoGen GraphFlow 0.7.5 (tag c1: fix commit C1 on v0.7.5; run split across hosts (h1 16 workers: 7921 workflows; h2 32 workers shard 0/6: 742 workflows; h2 32 workers shard 1/6: 740 workflows; h3 32 workers shard 2/6: 744 workflows; h3 32 workers shard 3/6: 741 workflows; h4 32 workers shard 4/6: 742 workflows; h4 32 workers shard 5/6: 741 workflows; merged by id, every id once); 11607 records classified at commit 84899f0 and 764 re-explored and classified at commit d3942cb on h1, h2, h3 (the workflows with an end-state attribution), backed by a control sample of 200 other workflows re-explored at d3942cb and identical to their base records; DiGraph md5 ba74a6ba); space any; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- default-062-B6: AutoGen GraphFlow 0.6.2 (tag 062: v0.6.2; host h1, 16 workers; DiGraph md5 24392575); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- default-075-B6: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h1, 16 workers; DiGraph md5 c56148b2); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- default-base-B6: AutoGen GraphFlow 0.6.2 (tag base: pre-#6711 (0.6.2 with c5b893d3's DiGraph/builder); host h4, 32 workers; DiGraph md5 1b0b56a3); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- default-c1-B6: AutoGen GraphFlow 0.7.5 (tag c1: fix commit C1 on v0.7.5; host h1, 16 workers; DiGraph md5 ba74a6ba); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- default-c2-B6: AutoGen GraphFlow 0.7.5 (tag c2: C1+C2 on v0.7.5; host h4, 32 workers; DiGraph md5 973b68c0); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- default-c3-B6: AutoGen GraphFlow 0.7.5 (tag c3: C1+C2+C3 on v0.7.5 (cumulative); host h3, 32 workers; 6 records lost to worker failures re-explored at commit d3942cb on h3 and replaced, the other 3369 classified at dafcfe5; DiGraph md5 e47f4a11); space default; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- docs-062-B6: AutoGen GraphFlow 0.6.2 (tag 062: v0.6.2; host h1, 16 workers; DiGraph md5 24392575); space docs; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- docs-075-B6: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h1, 16 workers; DiGraph md5 c56148b2); space docs; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- docs-base-B6: AutoGen GraphFlow 0.6.2 (tag base: pre-#6711 (0.6.2 with c5b893d3's DiGraph/builder); host h1, 16 workers; DiGraph md5 1b0b56a3); space docs; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- docs-c1-B6: AutoGen GraphFlow 0.7.5 (tag c1: fix commit C1 on v0.7.5; host h1, 16 workers; DiGraph md5 ba74a6ba); space docs; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- docs-c2-B6: AutoGen GraphFlow 0.7.5 (tag c2: C1+C2 on v0.7.5; host h1, 16 workers; DiGraph md5 973b68c0); space docs; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- docs-c3-B6: AutoGen GraphFlow 0.7.5 (tag c3: C1+C2+C3 on v0.7.5 (cumulative); host h1, 16 workers; DiGraph md5 e47f4a11); space docs; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- groups-075-B3-identity: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h2, 32 workers; DiGraph md5 c56148b2); space groups; B=3 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- groups-c1-B3-identity: AutoGen GraphFlow 0.7.5 (tag c1: fix commit C1 on v0.7.5; host h2, 32 workers; DiGraph md5 ba74a6ba); space groups; B=3 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.
- groups-c3-B3-identity: AutoGen GraphFlow 0.7.5 (tag c3: C1+C2+C3 on v0.7.5 (cumulative); host h3, 32 workers; 9 records lost to worker failures re-explored at commit d3942cb on h1 and replaced, the other 30647 classified at dafcfe5; DiGraph md5 e47f4a11); space groups; B=3 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

## Self-loop workflows of the default space (GF-5a: contradictory documentation, literal resolution)

Scope: as in each file's table (B=6, all orders).

- default-base-B6 (pre-#6711 (0.6.2 with c5b893d3's DiGraph/builder)): 1028 accepted workflows with a self loop; worst outcome per workflow: conforms 522, diverges (resolution) 402, interpretation-sensitive 104; divergent with GF-5a deciding: 402
- default-062-B6 (v0.6.2): 1028 accepted workflows with a self loop; worst outcome per workflow: conforms 888, interpretation-sensitive 140; divergent with GF-5a deciding: 0
- default-075-B6 (v0.7.5 (DiGraph identical to main 8390985)): 880 accepted workflows with a self loop; worst outcome per workflow: conforms 740, interpretation-sensitive 140; divergent with GF-5a deciding: 0
- default-c1-B6 (fix commit C1 on v0.7.5): 880 accepted workflows with a self loop; worst outcome per workflow: conforms 740, interpretation-sensitive 140; divergent with GF-5a deciding: 0
- default-c2-B6 (C1+C2 on v0.7.5): 880 accepted workflows with a self loop; worst outcome per workflow: conforms 402, diverges (resolution) 374, interpretation-sensitive 104; divergent with GF-5a deciding: 374
- default-c3-B6 (C1+C2+C3 on v0.7.5 (cumulative)): 880 accepted workflows with a self loop; worst outcome per workflow: conforms 402, diverges (resolution) 374, interpretation-sensitive 104; divergent with GF-5a deciding: 374

## Identity release order against all orders (0.7.5, 'any' space, B=6)

Scope: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h1, 16 workers; DiGraph md5 c56148b2); space any; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet) and all arrival orders; no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

against: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h1, 16 workers; DiGraph md5 c56148b2); space any; B=6 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

- accepted: 5164 (all orders), 5164 (identity), common 5164; runs 16261 vs 15910
- workflows with the same set of outcome kinds: 5139 of 5164
- outcome kinds present with all orders and absent with identity (workflows): {'interpretation-sensitive': 25}
- present with identity only: 0
- O-drop workflows: 4940 vs 4940, equal sets: True
- workflows with an instance 'conforms': 2840 (all orders) vs 2840 (identity)
- workflows with an instance 'interpretation-sensitive': 723 (all orders) vs 698 (identity)
- workflows with an instance 'diverges (resolution)': 3363 (all orders) vs 3363 (identity)

## C3 on the explicit-group space (B=3, identity orders; workflows without a self loop, where C2 has no effect, so c3 against c1 is C3's effect)

Scope: AutoGen GraphFlow 0.7.5 (tag c1: fix commit C1 on v0.7.5; host h2, 32 workers; DiGraph md5 ba74a6ba); space groups; B=3 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

against: AutoGen GraphFlow 0.7.5 (tag c3: C1+C2+C3 on v0.7.5 (cumulative); host h3, 32 workers; 9 records lost to worker failures re-explored at commit d3942cb on h1 and replaced, the other 30647 classified at dafcfe5; DiGraph md5 e47f4a11); space groups; B=3 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

- workflows: 3848; with a different outcome distribution: 96

| instances | c1 | c3 |
|---|---|---|
| M-once only | 0 | 84 |
| M-per-group only | 112 | 0 |
| both M | 5272 | 5300 |
| bound exhausted | 2864 | 2864 |
| conforms | 9904 | 9904 |
| unresolved | 128 | 128 |

'M-once only' / 'M-per-group only': interpretation-sensitive instances allowed only by readings with that GF-10 choice (the engine runs a node once per step / once per satisfied group).

## groups-075-B3-identity: divergent and unresolved workflows by self loop

Scope: AutoGen GraphFlow 0.7.5 (tag 075: v0.7.5 (DiGraph identical to main 8390985); host h2, 32 workers; DiGraph md5 c56148b2); space groups; B=3 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

| outcome | self loop | workflows |
|---|---|---|
| diverges (resolution) | self loop on the split node (in an explicit group) | 354 |
| unresolved | no self loop | 112 |
| unresolved | self loop on the split node (in an explicit group) | 1352 |

## groups-c1-B3-identity: divergent and unresolved workflows by self loop

Scope: AutoGen GraphFlow 0.7.5 (tag c1: fix commit C1 on v0.7.5; host h2, 32 workers; DiGraph md5 ba74a6ba); space groups; B=3 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

| outcome | self loop | workflows |
|---|---|---|
| diverges (resolution) | self loop on the split node (in an explicit group) | 354 |
| unresolved | no self loop | 112 |
| unresolved | self loop on the split node (in an explicit group) | 1352 |

## groups-c3-B3-identity: divergent and unresolved workflows by self loop

Scope: AutoGen GraphFlow 0.7.5 (tag c3: C1+C2+C3 on v0.7.5 (cumulative); host h3, 32 workers; 9 records lost to worker failures re-explored at commit d3942cb on h1 and replaced, the other 30647 classified at dafcfe5; DiGraph md5 e47f4a11); space groups; B=3 rounds, V unset; run cap 20000 per workflow; all answers (validated alphabet); release order fixed to the engine's list order (identity, one arrival order per round: a scope restriction); no pruning; readings: R of graphflow.md 4.1 (24); restriction: W: synchronous steps; PYTHONHASHSEED=0.

| outcome | self loop | workflows |
|---|---|---|
| diverges (resolution) | self loop on another node only (default group) | 2008 |
| diverges (resolution) | self loop on the split node (in an explicit group) | 1454 |
| unresolved | no self loop | 112 |
| unresolved | self loop on another node only (default group) | 160 |
| unresolved | self loop on the split node (in an explicit group) | 1376 |
