"""CrewAI flows in W: the documentation examples of 'Flows' (docs v1.15.47: or_, and_, Router, Final Output) and the
hand-picked flows of the contract's order check (docs/contracts/crewai-flow.md Section 7)."""
from orchestra.model import ALL, ANY, DEFAULT, Edge, Workflow, label


def flow(nodes, edges, rules=(), labels=()):
    """A flow in the workflow model: rules (node, all/any) for multi-input methods, labels for routers."""
    return Workflow.make(nodes, edges, [(n, DEFAULT, r) for n, r in rules], (), labels)


S = "start_method"
DOCS = {
    "fl_or": flow([S, "second_method", "logger"],
                  [Edge(S, "second_method"), Edge(S, "logger"), Edge("second_method", "logger")],
                  [("logger", ANY)]),
    "fl_and": flow([S, "second_method", "logger"],
                   [Edge(S, "second_method"), Edge(S, "logger"), Edge("second_method", "logger")],
                   [("logger", ALL)]),
    "fl_router": flow([S, "second_method", "third_method", "fourth_method"],
                      [Edge(S, "second_method"), Edge("second_method", "third_method", label("success")),
                       Edge("second_method", "fourth_method", label("failed"))],
                      labels=[("second_method", ("success", "failed"))]),
    "fl_output": flow(["first_method", "second_method"], [Edge("first_method", "second_method")]),
}

CHECKS = {
    # two routers on one method; the first one's label a1 is listened to by a router x and by a plain method p (the
    # control). The methods are declared in node order: r1 before r2, and in the second flow r2 before r1
    "two_routers_router_listener": flow(["s", "r1", "r2", "x", "p"],
                                        [Edge("s", "r1"), Edge("s", "r2"), Edge("r1", "x", label("a1")),
                                         Edge("r1", "p", label("a1"))],
                                        labels=[("r1", ("a1", "b1")), ("r2", ("a2", "b2")), ("x", ("a3", "b3"))]),
    "two_routers_router_listener_swapped": flow(["s", "r2", "r1", "x", "p"],
                                                [Edge("s", "r1"), Edge("s", "r2"), Edge("r1", "x", label("a1")),
                                                 Edge("r1", "p", label("a1"))],
                                                labels=[("r1", ("a1", "b1")), ("r2", ("a2", "b2")),
                                                        ("x", ("a3", "b3"))]),
    "two_starts_or": flow(["a", "b", "c"], [Edge("a", "c"), Edge("b", "c")], [("c", ANY)]),
    "two_starts_and": flow(["a", "b", "c"], [Edge("a", "c"), Edge("b", "c")], [("c", ALL)]),
    "fanout_and": flow(["s", "a", "b", "c"], [Edge("s", "a"), Edge("s", "b"), Edge("a", "c"), Edge("b", "c")],
                       [("c", ALL)]),
    "fanout_or": flow(["s", "a", "b", "c"], [Edge("s", "a"), Edge("s", "b"), Edge("a", "c"), Edge("b", "c")],
                      [("c", ANY)]),
    "fanout_or_shared": flow(["s", "a", "b", "c", "d"],
                             [Edge("s", "a"), Edge("s", "b"), Edge("a", "c"), Edge("b", "c"), Edge("a", "d")],
                             [("c", ANY)]),
    "router_sibling": flow(["s", "r", "p", "q", "g", "h"],
                           [Edge("s", "r"), Edge("s", "p"), Edge("p", "q"), Edge("r", "g", label("go")),
                            Edge("r", "h", label("stop"))], labels=[("r", ("go", "stop"))]),
    "and_label": flow(["s", "r", "m", "j", "h"],
                      [Edge("s", "r"), Edge("s", "m"), Edge("r", "j", label("go")), Edge("m", "j"),
                       Edge("r", "h", label("stop"))], [("j", ALL)], labels=[("r", ("go", "stop"))]),
    "router_loop": flow(["s", "r", "x", "e"],
                        [Edge("s", "r"), Edge("x", "r"), Edge("r", "x", label("again")),
                         Edge("r", "e", label("done"))], [("r", ANY)], labels=[("r", ("again", "done"))]),
    "router_loop_and": flow(["s", "r", "x", "y", "j", "e"],
                            [Edge("s", "r"), Edge("x", "r"), Edge("r", "x", label("again")),
                             Edge("r", "y", label("again")), Edge("x", "j"), Edge("y", "j"),
                             Edge("r", "e", label("done"))], [("r", ANY), ("j", ALL)],
                            labels=[("r", ("again", "done"))]),
}
