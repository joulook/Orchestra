"""Workflows of W for the agent-framework study: the docstring examples that are in the fragment (DOCS) and small
workflows aimed at the contract's rules and engine shapes (CHECKS)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from orchestra.model import ALL, ANY, Edge, Workflow, label  # noqa: E402


def W(nodes, edges, rules=(), entry=(), labels=()):
    """A workflow from edge tuples (src, dst[, cond[, group]])."""
    return Workflow.make(nodes, [Edge(*e) for e in edges], rules, entry, labels)


def fan(dst, srcs, g="all"):
    """The edges of an explicit 'all' group g from srcs into dst."""
    return [(s, dst, None, g) for s in srcs]


DOCS = {
    # add_edge example (_workflow_builder.py): two processors in sequence
    "doc_chain": W("ab", [("a", "b")]),
    # add_fan_out_edges + add_fan_in_edges examples, made reachable: a start that fans out to two producers
    "doc_fan_in": W(["s", "p1", "p2", "agg"], [("s", "p1"), ("s", "p2")] + fan("agg", ["p1", "p2"]),
                    rules=[("agg", "all", ALL)]),
    # add_switch_case_edge_group example: one case or the default
    "doc_switch": W(["r", "x", "y"], [("r", "x", label("A")), ("r", "y", label("other"))],
                    labels={"r": ("A", "other")}),
}

CHECKS = {
    # two single edges into one target in one superstep (AF-5: one invocation per message)
    "any_join": W(["s", "a", "b", "t"], [("s", "a"), ("s", "b"), ("a", "t"), ("b", "t")],
                  rules=[("t", None, ANY)]),
    # a switch before a fan-in: one source never sends (stranded message at the end)
    "switch_fan_in": W(["r", "a", "b", "t"], [("r", "a", label("A")), ("r", "b", label("B"))]
                       + fan("t", ["a", "b"]), rules=[("t", "all", ALL)], labels={"r": ("A", "B")}),
    # a source that runs twice in the superstep of the other source (shape S2 of the contract)
    "double_source": W(["s", "x", "y", "z", "a", "b", "t"],
                       [("s", "x"), ("s", "y"), ("s", "z"), ("x", "a"), ("y", "a"), ("z", "b")]
                       + fan("t", ["a", "b"]),
                       rules=[("a", None, ANY), ("t", "all", ALL)]),
    # sources in different supersteps (the buffer carries a message across a superstep)
    "skewed_fan_in": W(["s", "a", "m", "b", "t"], [("s", "a"), ("s", "m"), ("m", "b")] + fan("t", ["a", "b"]),
                       rules=[("t", "all", ALL)]),
    # a fan-in in a loop: the target routes back to the start
    "loop_fan_in": W(["s", "a", "b", "t"], [("s", "a"), ("s", "b"), ("t", "s", label("go"))] + fan("t", ["a", "b"]),
                     rules=[("t", "all", ALL)], entry=["s"], labels={"t": ("go", "stop")}),
    # a self loop on a router
    "self_loop": W(["r", "d"], [("r", "r", label("again")), ("r", "d", label("done"))], entry=["r"],
                   labels={"r": ("again", "done")}),
    # a fan-in and a single edge into one target (an 'all' group OR an edge)
    "mixed_join": W(["s", "a", "b", "c", "t"], [("s", "a"), ("s", "b"), ("s", "c"), ("c", "t")]
                    + fan("t", ["a", "b"]), rules=[("t", "all", ALL)]),
}
