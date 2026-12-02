# Smoke code, not part of the package (docs/contracts/graphflow.md, Section 8.1).
# The GraphFlow documentation examples, built as the documentation
# builds them, with AssistantAgent and one ReplayChatCompletionClient per agent instead of a model client
# (no model call; sockets blocked). Prints, per example, the rounds (speaker-selection steps) and the end state.
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfsmoke as G  # blocks sockets on import
from autogen_agentchat.agents import AssistantAgent, MessageFilterAgent, MessageFilterConfig, PerSourceFilter
from autogen_agentchat.conditions import MaxMessageTermination
from autogen_agentchat.teams import DiGraphBuilder
from autogen_ext.models.replay import ReplayChatCompletionClient


def agent(name, replies):
    """An AssistantAgent with a replay model client that returns `replies` in turn."""
    return AssistantAgent(name, model_client=ReplayChatCompletionClient(list(replies)), system_message="stub")


async def run(title, builder, participants, **kw):
    """Runs one team and prints its rounds and end state."""
    ctl = G.Ctl(lambda ri, occs: ({}, []))
    try:
        fl = G.Flow.__new__(G.Flow)
        fl._ctl = ctl
        G.Flow.__init__(fl, participants=participants, graph=builder.build(), **kw)
        res = await asyncio.wait_for(fl.run(task="task"), 30)
        end = res.stop_reason
    except Exception as e:  # noqa: BLE001
        end = f"EXCEPTION {type(e).__name__}: {e}"
    rounds = [r["speakers"] for r in ctl.rounds]
    print(f"{title}: rounds={rounds} end={end!r}")


async def main():
    """Runs every documentation example."""
    # user guide, Sequential Flow
    w, r = agent("writer", ["draft"]), agent("reviewer", ["review"])
    b = DiGraphBuilder(); b.add_node(w).add_node(r); b.add_edge(w, r)
    await run("ug_sequential", b, [w, r])
    # user guide, Parallel Flow with Join
    w, e1, e2, f = agent("writer", ["d"]), agent("editor1", ["g"]), agent("editor2", ["s"]), agent("final_reviewer", ["f"])
    b = DiGraphBuilder(); b.add_node(w).add_node(e1).add_node(e2).add_node(f)
    b.add_edge(w, e1); b.add_edge(w, e2); b.add_edge(e1, f); b.add_edge(e2, f)
    await run("ug_parallel_join", b, b.get_participants())
    # user guide, Message Filtering (outside the fragment; smoke only)
    re_, an, pr = agent("researcher", ["facts"]), agent("analyst", ["analysis"]), agent("presenter", ["slide"])
    fa = MessageFilterAgent(name="analyst", wrapped_agent=an, filter=MessageFilterConfig(per_source=[PerSourceFilter(source="researcher", position="last", count=1)]))
    fp = MessageFilterAgent(name="presenter", wrapped_agent=pr, filter=MessageFilterConfig(per_source=[PerSourceFilter(source="analyst", position="last", count=1)]))
    b = DiGraphBuilder(); b.add_node(re_).add_node(fa).add_node(fp); b.add_edge(re_, fa).add_edge(fa, fp)
    await run("ug_message_filtering", b, b.get_participants())
    # user guide, Conditional Loop + Filtered Summary
    g_, rv, sc = agent("generator", ["IDEAS-1", "IDEAS-2"]), agent("reviewer", ["needs work", "APPROVE"]), agent("summary", ["SUMMARY"])
    fs = MessageFilterAgent(name="summary", wrapped_agent=sc, filter=MessageFilterConfig(per_source=[PerSourceFilter(source="user", position="first", count=1), PerSourceFilter(source="reviewer", position="last", count=1)]))
    b = DiGraphBuilder(); b.add_node(g_).add_node(rv).add_node(fs)
    b.add_edge(g_, rv)
    b.add_edge(rv, fs, condition=lambda msg: "APPROVE" in msg.to_model_text())
    b.add_edge(rv, g_, condition=lambda msg: "APPROVE" not in msg.to_model_text())
    b.set_entry_point(g_)
    await run("ug_loop_summary", b, b.get_participants(), termination_condition=MaxMessageTermination(10))
    # user guide, Example 1 (activation groups, 'all')
    a, bb, c, e = agent("A", ["start"]), agent("B", ["CONTINUE", "STOP"]), agent("C", ["feedback"]), agent("E", ["final"])
    b = DiGraphBuilder(); b.add_node(a).add_node(bb).add_node(c).add_node(e)
    b.add_edge(a, bb, activation_group="initial"); b.add_edge(bb, c, condition="CONTINUE")
    b.add_edge(c, bb, activation_group="feedback"); b.add_edge(bb, e, condition="STOP")
    await run("ug_ex1_groups_all", b, [a, bb, c, e], termination_condition=MaxMessageTermination(10))
    # user guide, Example 2 (activation group 'any'), as documented (no termination condition), then with one
    for variant in ("as_documented", "with_MaxMessageTermination(20)"):
        a, bb = agent("A", ["go"]), agent("B", ["PROCESS", "DONE"])
        c1, c2, e = agent("C1", ["C1_COMPLETE"]), agent("C2", ["C2_COMPLETE"]), agent("E", ["end"])
        b = DiGraphBuilder(); b.add_node(a).add_node(bb).add_node(c1).add_node(c2).add_node(e)
        b.add_edge(a, bb); b.add_edge(bb, c1, condition="PROCESS"); b.add_edge(bb, c2, condition="PROCESS")
        b.add_edge(bb, e, condition=lambda msg: "DONE" in msg.to_model_text())
        b.add_edge(c1, bb, activation_group="loop_back_group", activation_condition="any", condition="C1_COMPLETE")
        b.add_edge(c2, bb, activation_group="loop_back_group", activation_condition="any", condition="C2_COMPLETE")
        kw = {} if variant == "as_documented" else {"termination_condition": MaxMessageTermination(20)}
        await run("ug_ex2_groups_any/" + variant, b, [a, bb, c1, c2, e], **kw)
    # user guide, Example 3 (mixed groups)
    a, bb, c, d = agent("A", ["a"]), agent("B", ["b"]), agent("C", ["c"]), agent("D", ["d1", "d2"])
    b = DiGraphBuilder(); b.add_node(a).add_node(bb).add_node(c).add_node(d)
    b.add_edge(a, d, activation_group="critical", activation_condition="all")
    b.add_edge(bb, d, activation_group="critical", activation_condition="all")
    b.add_edge(c, d, activation_group="optional", activation_condition="any")
    await run("ug_ex3_mixed_groups", b, [a, bb, c, d])
    # GraphFlow API docstring examples (MaxMessageTermination as documented)
    a, bb, c = agent("A", ["a"]), agent("B", ["b"]), agent("C", ["c"])
    b = DiGraphBuilder(); b.add_node(a).add_node(bb).add_node(c); b.add_edge(a, bb).add_edge(bb, c)
    await run("ds_sequential", b, [a, bb, c], termination_condition=MaxMessageTermination(5))
    a, bb, c = agent("A", ["a"]), agent("B", ["b"]), agent("C", ["c"])
    b = DiGraphBuilder(); b.add_node(a).add_node(bb).add_node(c); b.add_edge(a, bb).add_edge(a, c)
    await run("ds_fanout", b, [a, bb, c], termination_condition=MaxMessageTermination(5))
    try:  # as documented: AssistantAgent without a name
        AssistantAgent(model_client=ReplayChatCompletionClient(["yes"]), system_message="x")
        print("ds_branching/as_documented: constructed")
    except Exception as ex:  # noqa: BLE001
        print(f"ds_branching/as_documented: EXCEPTION {type(ex).__name__}: {ex}")
    for ans in ("yes", "no"):
        a, bb, c = agent("A", [ans]), agent("B", ["b"]), agent("C", ["c"])
        b = DiGraphBuilder(); b.add_node(a).add_node(bb).add_node(c)
        b.add_edge(a, bb, condition=lambda msg: "yes" in msg.to_model_text())
        b.add_edge(a, c, condition=lambda msg: "yes" not in msg.to_model_text())
        await run(f"ds_branching/named/A={ans}", b, [a, bb, c], termination_condition=MaxMessageTermination(5))
    a, bb, c = agent("A", ["a1", "a2"]), agent("B", ["revise", "APPROVE"]), agent("C", ["c"])
    b = DiGraphBuilder(); b.add_node(a).add_node(bb).add_node(c); b.add_edge(a, bb)
    b.add_edge(bb, c, condition=lambda msg: "APPROVE" in msg.to_model_text())
    b.add_edge(bb, a, condition=lambda msg: "APPROVE" not in msg.to_model_text())
    b.set_entry_point(a)
    await run("ds_loop/named", b, [a, bb, c], termination_condition=MaxMessageTermination(20))
    # DiGraphBuilder API docstring examples (written with GraphBuilder/Graph; DiGraphBuilder used here)
    import autogen_agentchat.teams as T
    print("names GraphBuilder/Graph exported by autogen_agentchat.teams:", hasattr(T, "GraphBuilder"), hasattr(T, "Graph"))
    a, bb, c = agent("A", ["keyword1"]), agent("B", ["b"]), agent("C", ["c"])
    b = DiGraphBuilder(); b.add_node(a).add_node(bb).add_node(c)
    b.add_edge(a, bb, condition="keyword1"); b.add_edge(a, c, condition="keyword2")
    await run("bd_conditional/A=keyword1", b, [a, bb, c])
    a, bb, c = agent("A", ["a", "loop"]), agent("B", ["loop", "x"]), agent("C", ["c"])
    b = DiGraphBuilder(); b.add_node(a).add_node(bb).add_node(c); b.add_edge(a, bb)
    b.add_edge(bb, a, condition=lambda msg: "loop" in msg.to_model_text())
    b.add_edge(bb, c, condition=lambda msg: "loop" not in msg.to_model_text())
    await run("bd_loop", b, [a, bb, c], termination_condition=MaxMessageTermination(10))
    a, bb, c = agent("A", ["a"]), agent("B", ["b"]), agent("C", ["c"])
    b = DiGraphBuilder(); b.add_node(a).add_node(bb).add_node(c)
    b.add_edge(a, bb); b.add_edge(bb, c); b.add_edge(c, bb, activation_group="loop_back")
    await run("bd_multipath", b, [a, bb, c], termination_condition=MaxMessageTermination(10))
    a, bb, c1, c2, e = agent("A", ["a"]), agent("B", ["b", "exit"]), agent("C1", ["c1"]), agent("C2", ["c2"]), agent("E", ["e"])
    b = DiGraphBuilder(); b.add_node(a).add_node(bb).add_node(c1).add_node(c2).add_node(e)
    b.add_edge(a, bb); b.add_edge(bb, c1); b.add_edge(bb, c2); b.add_edge(bb, e, condition="exit")
    b.add_edge(c1, bb, activation_group="loop_back_group", activation_condition="any")
    b.add_edge(c2, bb, activation_group="loop_back_group", activation_condition="any")
    await run("bd_any_multipath", b, [a, bb, c1, c2, e], termination_condition=MaxMessageTermination(10))


asyncio.run(main())
