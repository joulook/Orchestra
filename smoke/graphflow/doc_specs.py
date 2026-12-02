# Smoke code, not part of the package. The GraphFlow documentation examples as workflow specs
# (structure and conditions only; message filters and termination conditions dropped; agents become stubs).
# Sources: AutoGen 0.7.5 user guide "GraphFlow (Workflows)" (ug_*), GraphFlow API docstring (ds_*),
# DiGraphBuilder API docstring (bd_*). See docs/contracts/graphflow.md for the citations.
def E(s, t, c=None, g=None, ac=None):
    """An edge spec: (source, target, condition, activation group, activation condition)."""
    return (s, t, c, g, ac)

SPECS = {
    "ug_sequential": {"nodes": ["writer", "reviewer"], "edges": [E("writer", "reviewer")]},
    "ug_parallel_join": {"nodes": ["writer", "editor1", "editor2", "final_reviewer"],
                         "edges": [E("writer", "editor1"), E("writer", "editor2"),
                                   E("editor1", "final_reviewer"), E("editor2", "final_reviewer")]},
    "ug_filtering_graph": {"nodes": ["researcher", "analyst", "presenter"],
                           "edges": [E("researcher", "analyst"), E("analyst", "presenter")]},
    "ug_loop_summary": {"nodes": ["generator", "reviewer", "summary"], "entry": "generator",
                        "edges": [E("generator", "reviewer"), E("reviewer", "summary", ("in", "APPROVE")),
                                  E("reviewer", "generator", ("notin", "APPROVE"))]},
    "ug_ex1_groups_all": {"nodes": ["A", "B", "C", "E"],
                          "edges": [E("A", "B", None, "initial"), E("B", "C", ("str", "CONTINUE")),
                                    E("C", "B", None, "feedback"), E("B", "E", ("str", "STOP"))]},
    "ug_ex2_groups_any": {"nodes": ["A", "B", "C1", "C2", "E"],
                          "edges": [E("A", "B"), E("B", "C1", ("str", "PROCESS")), E("B", "C2", ("str", "PROCESS")),
                                    E("B", "E", ("in", "DONE")),
                                    E("C1", "B", ("str", "C1_COMPLETE"), "loop_back_group", "any"),
                                    E("C2", "B", ("str", "C2_COMPLETE"), "loop_back_group", "any")]},
    "ug_ex3_mixed_groups": {"nodes": ["A", "B", "C", "D"],
                            "edges": [E("A", "D", None, "critical", "all"), E("B", "D", None, "critical", "all"),
                                      E("C", "D", None, "optional", "any")]},
    "ds_sequential": {"nodes": ["A", "B", "C"], "edges": [E("A", "B"), E("B", "C")]},
    "ds_fanout": {"nodes": ["A", "B", "C"], "edges": [E("A", "B"), E("A", "C")]},
    "ds_branching": {"nodes": ["A", "B", "C"], "edges": [E("A", "B", ("in", "yes")), E("A", "C", ("notin", "yes"))]},
    "ds_loop": {"nodes": ["A", "B", "C"], "entry": "A",
                "edges": [E("A", "B"), E("B", "C", ("in", "APPROVE")), E("B", "A", ("notin", "APPROVE"))]},
    "bd_conditional": {"nodes": ["A", "B", "C"], "edges": [E("A", "B", ("str", "keyword1")), E("A", "C", ("str", "keyword2"))]},
    "bd_custom_strings": {"nodes": ["A", "B", "C"], "edges": [E("A", "B", ("str", "big")), E("A", "C", ("str", "small"))]},
    "bd_loop": {"nodes": ["A", "B", "C"],
                "edges": [E("A", "B"), E("B", "A", ("in", "loop")), E("B", "C", ("notin", "loop"))]},
    "bd_multipath": {"nodes": ["A", "B", "C"], "edges": [E("A", "B"), E("B", "C"), E("C", "B", None, "loop_back")]},
    "bd_any_multipath": {"nodes": ["A", "B", "C1", "C2", "E"],
                         "edges": [E("A", "B"), E("B", "C1"), E("B", "C2"), E("B", "E", ("str", "exit")),
                                   E("C1", "B", None, "loop_back_group", "any"),
                                   E("C2", "B", None, "loop_back_group", "any")]},
}

# Controls (not documentation examples): two chains after a fan-out, so the engine order of round 3 can follow
# the arrival order of round 2.
CONTROLS = {
    "ctl_two_chains": {"nodes": ["S", "A", "B", "X", "Y"],
                       "edges": [E("S", "A"), E("S", "B"), E("A", "X"), E("B", "Y")]},
    "ctl_branch_pair": {"nodes": ["S", "A", "B", "X", "Y"],
                        "edges": [E("S", "A"), E("S", "B"), E("A", "X", ("str", "go")), E("B", "Y", ("str", "go"))]},
}
SPECS.update(CONTROLS)

