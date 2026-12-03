# The GraphFlow study

How the study of AutoGen GraphFlow was run and how to reproduce it. Results: [../studies/graphflow/results/TABLES.md](../studies/graphflow/results/TABLES.md); contract: [contracts/graphflow.md](contracts/graphflow.md).

## Reproducing the study

The study explores four spaces of workflows on six builds of AutoGen GraphFlow and classifies every instance
against the 24 readings of [contracts/graphflow.md](contracts/graphflow.md), Section 4.1.

**Spaces** (`studies/graphflow/run.py`): `default`, the 3,375 graphs on a start node S, inner nodes P and Q and a
leaf E, where each of S, P, Q has edges to a subset of {P, Q, E}, all conditional (keyword `c<target>`) or all
unconditional; `any`, the same graphs with `activation="any"` on every nonempty subset of the nodes with two or
more incoming edges; `groups`, every split of one node's incoming edges into two explicit activation groups with
rules in {all, any}^2; `docs`, the 16 documentation examples of `studies/graphflow/docs_examples.py`.

**Engine builds**, one virtual environment each, named by the tag the scripts take:

| tag | build |
|---|---|
| 062 | autogen-agentchat 0.6.2 |
| 075 | autogen-agentchat 0.7.5 |
| base | 0.6.2 with `_digraph_group_chat.py` and `_graph_builder.py` of microsoft/autogen commit c5b893d3, the state before pull request #6711 |
| c1 | 0.7.5 with fix C1: a default activation group follows the node's `activation`, so `activation="any"` takes effect |
| c2 | C1 and fix C2: a default self edge forms a group of its own instead of being an "all" parent of its node |
| c3 | C1, C2 and fix C3: a node enters the ready queue at most once per step |

The fixes are in `studies/graphflow/patches/` as plain diffs of `_digraph_group_chat.py` and `_graph_builder.py`
(AutoGen code, MIT License), each with a header naming the AutoGen release and commit it applies to and the issue it
addresses. They are cumulative: a c<k> build is a copy of a 0.7.5 environment with c1.patch to c<k>.patch applied in
order inside its site-packages directory:

    cp -a venv-075 venv-c3
    for p in c1 c2 c3; do patch -p1 -d venv-c3/lib/python3.13/site-packages < studies/graphflow/patches/$p.patch; done

The c1 build ran the `default`, `any` (identity orders), `groups` and `docs` spaces, the c2 build `default` and
`docs`, and the c3 build `default`, `groups` and `docs`; the minimal cases were replayed on c1 and c3. Every output
records the md5 of the installed `_digraph_group_chat.py`; the patched files have the md5s listed in the column
"DiGraph md5" of `studies/graphflow/results/MANIFEST.md` (ba74a6ba, 973b68c0, e47f4a11), so a build can be
matched to the outputs.

**Campaign.** One run per space, build and bound; each writes one JSON line per workflow after a header line:

    cd studies/graphflow
    PYTHONHASHSEED=0 <venv>/bin/python run.py <tag> <space> <B> <cap> <out.jsonl> [threads] [all|identity]

`runs.sh` and `runs2.sh` list the runs of the study (B = 6 for `default`, `any` and `docs`, B = 3 for `groups`;
run cap 20,000 per workflow; 16 workers). A run can be split with `--shard=k/n` and merged with `merge.py`; records
can be re-explored at a later commit with `--ids=<file>` and replaced with `replace.py`, which records the base and
the re-explored commit in the file's header.

**Tables.** `studies/graphflow/results/TABLES.md` and `MANIFEST.md` are generated from the outputs:

    python studies/graphflow/analyze.py <outputs> TABLES.md
    python studies/graphflow/manifest.py <outputs> MANIFEST.md
    ORCHESTRA_GRAPHFLOW_OUTPUTS=<outputs> python -m unittest tests.test_study_results

The last command checks that both committed files are reproduced byte for byte. The campaign outputs (19 files,
about 89 MB) are not in this repository: they are attached to the v0.1.0 release as
`orchestra-0.1.0-graphflow-outputs.tar.gz`; MANIFEST.md lists their md5s. In these files the hosts are named h1 to h4,
as in the tables.

Each scope line in TABLES.md names the development commits that produced its records (for example "11607 records
classified at commit 84899f0 and 764 re-explored and classified at commit d3942cb"). These commits precede the
published history of this repository. The package code at dafcfe5 and d3942cb is the code of this release up to
comments, docstrings and the name of `labelled_space`; records classified at 84899f0 predate the attribution of
end-state differences to the readiness rules behind them (model.md, Section 6), and the file headers name the
records that were re-explored after that change. Hosts are named h1 to h4 in the tables.

**Minimal cases** (`minimal_cases.py find|replay`, `replay_one.py`, `emit_c1.py`): the minimal instance of each
divergence class, with its replay on the builds 062, 075, c1 and c3 and its emitted regression test, in
`studies/graphflow/results/emitted/` (`replay-<tag>.txt`, `emitted_<case>.txt`, `test_emitted_<case>.py`,
`pytest-emitted.txt`). The emitted tests are run per build with
`cd studies/graphflow/results/emitted && <venv>/bin/python -m pytest -q -p no:cacheprovider test_emitted_*.py`.

## Upstream status

The study found two defects in AutoGen GraphFlow. The first is the regression behind microsoft/autogen#6716 and
microsoft/autogen#7008: since microsoft/autogen#6711 a node's `activation="any"` has no effect on scheduling. The fix
C1 in `../studies/graphflow/patches/` removes it. The second is GF-6 of the contract: an "all" activation group is
satisfied by repeated deliveries of one of its edges, so a node runs although another of its edges never delivered.
It is present on 0.6.2, 0.7.5 and the fix builds c1 and c3 (`../studies/graphflow/results/emitted/replay-<tag>.txt`),
and no fix for it is in the patches.

Neither defect could be reported upstream: the microsoft/autogen repository was archived on 2026-11-12, before this
study was published, and is read-only; its README states that the project is no longer maintained and refers users to
microsoft/agent-framework. The two issues above were still open when the repository was archived. The minimal cases,
their replays on each build, the emitted tests and the patches in this repository are therefore the record of the
findings. Whether the successor's workflow engine has fan-in semantics of the same kind is a separate study.
