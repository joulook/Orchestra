# Contract: LangGraph (rules from the documentation only)

Framework: LangGraph `StateGraph`. Latest release on PyPI on the date read: langgraph 1.2.24 (uploaded
2026-11-20). Written from the documentation only: LangGraph is not installed and nothing here has been run. The parts of the
adapter contract that depend on the engine are marked **(to be confirmed on install)**.

**How to read this contract.** It is written from the documentation alone, before any run. Section 0 lists the
sources; Sections 1-2 define the supported fragment and the answer alphabet; Section 3 states the rules with their
citations and status; Section 4 the rounds, instrumentation points, end states and bound; Section 5 the family R;
Section 6 the emitter template. Every statement about the engine is marked to be confirmed when it is installed.
Terms are those of [docs/model.md](../model.md).

## 0. Sources

| Id | Document | URL | Version | Read |
|---|---|---|---|---|
| GA | "Graph API overview" | https://docs.langchain.com/oss/python/langgraph/graph-api.md | unversioned page; it states defaults "starting in version 1.1.4", so it describes 1.1.4 or later | 2026-12-01 |
| CF | "Build sequences, branches, and loops" | https://docs.langchain.com/oss/python/langgraph/graph-api-control-flow.md | unversioned | 2026-12-01 |

The pages are not versioned; the version pinned at installation is recorded next to the date read. Section names below are the pages' headings.

## 1. Supported fragment

Accepted:
- `StateGraph` over a `TypedDict` state with one key per node, named after the node, with the default reducer
  (overwrite; GA "Default reducer"). Each node writes only its own key.
- `add_node(name, fn)` with stub nodes supplied by the adapter.
- Normal edges `add_edge(a, b)`, edges from `START` and to `END`.
- List-form join edges `add_edge([a1, ..., an], b)` (CF "Defer node execution").
- Conditional edges `add_conditional_edges(src, route, path_map)` where `route` reads only `src`'s key and returns
  one key of `path_map`; `path_map` values are node names or `END`. The conditional entry point
  `add_conditional_edges(START, ...)` with the same restriction.

Rejected (outcome *rejected*):

| Rule | Reason |
|---|---|
| L1 reducers other than the default; `Overwrite` | out of scope at first |
| L2 `Send`, `Command` | dynamic routing, out of scope at first |
| L3 interrupts, human input, checkpointers, resume, time travel | out of scope |
| L4 subgraphs, tasks, node caching, retry policies | out of scope |
| L5 a node with both normal and conditional outgoing edges | GA "Edges": "For each node, use either static edges or dynamic routing ..., not both. Mixing them can run both paths." |
| L6 routing functions that read other keys, return lists, or return names outside `path_map` | the alphabet must be the path map's labels |
| L7 `defer=True` | documented (CF), deferred to a later revision of the fragment |
| L8 nodes that raise; `max_concurrency` | out of scope |

## 2. Condition language and answer alphabet

A node with conditional edges answers one label of its path map per visit; the stub writes the label to its key and
`route` returns it. The alphabet is the set of path-map keys; each label is validated by running a one-node graph
and checking that the mapped target runs (after installation). A node with only normal edges has a one-value
alphabet (a token naming the occurrence).

## 3. Rules

**LG-1 Super-steps.** Execution advances in discrete super-steps; nodes that run in parallel share one super-step,
nodes in sequence use separate ones. Cite: GA "Super-steps". Status: documented.

**LG-2 Activation.** A node becomes active when it receives input on an incoming edge; after a super-step, nodes
with no pending messages become inactive. Cite: GA "Super-steps". Status: documented.

**LG-3 Termination.** The run ends when every node is inactive and no messages remain in transit; an edge to `END`
is a terminal edge. Cite: GA "Super-steps", "`END` node". Status: documented.

**LG-4 Entry.** The nodes reached from `START` run first. Cite: GA "`START` node", "Entry point", "Conditional
entry point". Status: documented.

**LG-5 Normal edges and fan-out.** A normal edge always goes from its source to its target; when a node has several
outgoing edges, their destinations run in parallel in the next super-step. Cite: GA "Edges", "Normal edges". Status:
documented.

**LG-6 Conditional edges.** The routing function runs after its source node, receives the current graph state, and
its return value (mapped through `path_map` if given) names the nodes that run in the next super-step. Cite: GA
"Conditional edges". The routing function sees the source's own update: CF "Conditional branching" (node `a`
returns `{"which": "c"}`, the routing function returns `state["which"]`, and the printed output shows `C` running).
Status: documented. Whether it also sees updates of other nodes of the same super-step is **silent**; the fragment
avoids the question (L6: routing reads only its source's key).

**LG-7 Separate incoming edges.** A node with several separate incoming edges runs once per super-step in which any
incoming branch completes; with branches of different lengths it runs more than once. Cite: CF "Defer node
execution" (bullet "Separate edges"). Status: documented. Consequence used by the fragment: two sources completing
in the same super-step give one run of the target.

**LG-8 List-form join.** `add_edge([a1, ..., an], b)` runs b once, after all listed nodes have completed; if one of
them never runs, b never runs and no error is raised. Cite: CF "Defer node execution" (bullet "A list of start
nodes"; "This is not shorthand for separate `add_edge` calls"). Status: documented for one completion of each
listed node. **Silent** in loops: whether completions before b's last run still count, and whether one listed node
completing twice counts twice. Readings: **J-consume** (after b runs, every listed node must complete again before b runs again) and
**J-sticky** (completions are never consumed: once every listed node has completed at least once, b runs after each
later super-step in which a listed node completes). Excluded: **J-count** (one node's two completions standing
for two nodes; contradicts "after all of the listed nodes have completed"), and an at-most-once-per-run join
(contradicts LG-2: a node becomes active whenever it receives input, and CF's loop pattern re-runs nodes).

**LG-9 Conditional edges with a normal edge into the same target in one super-step.** A node made active by
several incoming messages in one super-step runs once (LG-2, a node is active or not; LG-7). Status: derived from those
two rules taken together.

**LG-10 Order of updates in a super-step.** "Updates from a parallel superstep may not be ordered consistently."
Cite: CF "Run graph nodes in parallel", note. Status: documented. In the fragment (one key per node, overwrite)
no two nodes write the same key, so the order of updates cannot change the state (argued, not checked).

**LG-11 Bound.** The recursion limit caps the number of super-steps of one run; exceeding it raises
`GraphRecursionError`. Default 10,007 from version 1.1.4. Cite: GA "Recursion limit"; CF "Create and control loops".
Status: documented. The adapter sets the limit to its bound B; `GraphRecursionError` maps to *bound exhausted*.
Whether the count includes the step that reads the input is **silent**; calibrated on a chain after installation.

**LG-12 Failures.** A super-step is transactional: if a branch raises, none of that super-step's updates apply.
Cite: CF "Run graph nodes in parallel", "Exception handling". Out of the fragment (L8).

## 4. Rounds, instrumentation, end states, bound

**Round.** One super-step (LG-1), the documented unit. Order inside a round: by LG-10 and the one-key-per-node
fragment, expected not to matter; checked with the order-erasure method of the GraphFlow contract (Section 7) on
install, and kept in the word until then. How the adapter forces the order of nodes running in one super-step is
written on install.

**Instrumentation points (to be confirmed on install).**
1. Stub node entry and return: (node, visit) and the label written to its key.
2. The super-step boundary: the engine's per-step stream (`graph.stream(..., stream_mode=...)`) or the step counter
   the documentation names for recursion handling (GA "Recursion limit": `langgraph_step`, `RemainingSteps`).
3. `invoke`/`stream` result and exceptions: the end state.
4. `StateGraph.compile()`: validity.

**End states.**

| engine result | end state |
|---|---|
| `invoke` returns (every node inactive, LG-3) | *complete* |
| `GraphRecursionError` with the adapter's `recursion_limit` (LG-11) | *bound exhausted* |
| the adapter's visit bound reached | *bound exhausted* |
| an interrupt or other stop of the run (none exists in the fragment, L3) | *stopped* |
| any other exception, or the timeout | *crash* |

**Bound.** `recursion_limit=B` in the run config (LG-11); the exact count is calibrated on a chain on install.

## 5. Family R

R = {J-consume, J-sticky}; it collapses on workflows without list-form joins in loops. Every reading satisfies LG-1
to LG-7 and LG-9 to LG-11 (they do not depend on the join's memory) and LG-8's documented part (both run b once after
the first completion of every listed node).

## 6. Emitter template (pytest; to be aligned with LangGraph's own tests on install)

```python
def test_graph_<instance_id>() -> None:
    """<outcome> under <reading>: <deciding rule id> (<document>, <section>, read <date>): "<quoted text>"."""
    trace: list[str] = []
    labels = {<node>: iter([<labels by visit>]), ...}

    class State(TypedDict):
        <node>: str                              # one key per node, default reducer

    def make(name):
        def node(state):
            trace.append(name)
            return {name: next(labels[name], "")}
        return node

    g = StateGraph(State)
    g.add_node("<node>", make("<node>"))         # one line per node
    g.add_edge(START, "<entry>")
    g.add_edge("<a>", "<b>")                     # normal edges, list-form joins
    g.add_conditional_edges("<src>", lambda s: s["<src>"], {<label>: "<target or END>"})
    g.compile().invoke({}, {"recursion_limit": <B>})
    assert <expected_check>                      # trace as multisets per super-step
```
