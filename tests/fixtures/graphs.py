"""Workflows used by the tests: the #6716 and #7008 graphs (microsoft/autogen issues, as
reported there), the GraphFlow documentation examples (docs/contracts/graphflow.md Section 8.1), and the CrewAI
documentation examples and check flows (docs/contracts/crewai-flow.md Section 7) mapped onto W."""
from __future__ import annotations

from orchestra.model import ANY, Edge, Workflow, kw, label, not_kw

F = frozenset


def issue_6716(variant: str = "default") -> Workflow:
    """generator -> web_surfer -> reviewer; reviewer -> summary if APPROVE, reviewer -> web_surfer otherwise."""
    rules = [("web_surfer", None, ANY)] if variant == "any" else []
    back = Edge("reviewer", "web_surfer", not_kw("APPROVE"), "loop" if variant == "group" else None)
    return Workflow.make(["generator", "web_surfer", "reviewer", "summary"],
                         [Edge("generator", "web_surfer"), Edge("web_surfer", "reviewer"),
                          Edge("reviewer", "summary", kw("APPROVE")), back], rules, entry="generator")


def issue_7008(variant: str = "default") -> Workflow:
    """director -> writer unless TERMINATE, director -> end if TERMINATE; writer -> director if APPROVE,
    writer -> retrieval otherwise; retrieval -> writer."""
    rules = [("writer", None, ANY)] if variant == "any" else []
    back = Edge("retrieval", "writer", None, "loop" if variant == "group" else None)
    return Workflow.make(["director", "writer", "retrieval", "end"],
                         [Edge("director", "writer", not_kw("TERMINATE")), Edge("director", "end", kw("TERMINATE")),
                          Edge("writer", "director", kw("APPROVE")), Edge("writer", "retrieval", not_kw("APPROVE")),
                          back], rules, entry="director")


GF_DOCS = {
    "ug_sequential": Workflow.make(["writer", "reviewer"], [Edge("writer", "reviewer")]),
    "ug_parallel_join": Workflow.make(["writer", "editor1", "editor2", "final_reviewer"],
                                      [Edge("writer", "editor1"), Edge("writer", "editor2"),
                                       Edge("editor1", "final_reviewer"), Edge("editor2", "final_reviewer")]),
    "ug_loop_summary": Workflow.make(["generator", "reviewer", "summary"],
                                     [Edge("generator", "reviewer"), Edge("reviewer", "summary", kw("APPROVE")),
                                      Edge("reviewer", "generator", not_kw("APPROVE"))], entry="generator"),
    "ug_ex1_groups_all": Workflow.make(["A", "B", "C", "E"],
                                       [Edge("A", "B", None, "initial"), Edge("B", "C", kw("CONTINUE")),
                                        Edge("C", "B", None, "feedback"), Edge("B", "E", kw("STOP"))]),
    "ug_ex2_groups_any": Workflow.make(["A", "B", "C1", "C2", "E"],
                                       [Edge("A", "B"), Edge("B", "C1", kw("PROCESS")), Edge("B", "C2", kw("PROCESS")),
                                        Edge("B", "E", kw("DONE")),
                                        Edge("C1", "B", kw("C1_COMPLETE"), "loop_back_group"),
                                        Edge("C2", "B", kw("C2_COMPLETE"), "loop_back_group")],
                                       [("B", "loop_back_group", ANY)]),
    "ug_ex3_mixed_groups": Workflow.make(["A", "B", "C", "D"],
                                         [Edge("A", "D", None, "critical"), Edge("B", "D", None, "critical"),
                                          Edge("C", "D", None, "optional")], [("D", "optional", ANY)]),
    "ds_fanout": Workflow.make(["A", "B", "C"], [Edge("A", "B"), Edge("A", "C")]),
    "ds_branching": Workflow.make(["A", "B", "C"], [Edge("A", "B", kw("yes")), Edge("A", "C", not_kw("yes"))]),
}


def cr(nodes, edges, labels=()):
    """A CrewAI-style workflow: nodes, edges and router labels."""
    return Workflow.make(nodes, edges, labels=labels)


CR_FLOWS = {
    "fl_and": cr(["start_method", "second_method", "logger"],
                 [Edge("start_method", "second_method"), Edge("start_method", "logger"),
                  Edge("second_method", "logger")]),
    "fl_router": cr(["start_method", "second_method", "third_method", "fourth_method"],
                    [Edge("start_method", "second_method"), Edge("second_method", "third_method", label("success")),
                     Edge("second_method", "fourth_method", label("failed"))],
                    [("second_method", ("success", "failed"))]),
    "fl_output": cr(["first_method", "second_method"], [Edge("first_method", "second_method")]),
    "and_label": cr(["s", "r", "m", "j", "h"],
                    [Edge("s", "r"), Edge("s", "m"), Edge("r", "j", label("go")), Edge("m", "j"),
                     Edge("r", "h", label("stop"))], [("r", ("go", "stop"))]),
    "router_sibling": cr(["s", "r", "p", "q", "g", "h"],
                         [Edge("s", "r"), Edge("s", "p"), Edge("p", "q"), Edge("r", "g", label("go")),
                          Edge("r", "h", label("stop"))], [("r", ("go", "stop"))]),
}
