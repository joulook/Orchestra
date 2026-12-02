import pytest
from collections import Counter
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import DiGraphBuilder, GraphFlow
from autogen_ext.models.replay import ReplayChatCompletionClient


@pytest.mark.asyncio
async def test_graphflow_gf6_explicit_groups_default_self_loop() -> None:
    """diverges (resolution) / extra run under R(C-group, E-all, G-own, M-once): P(Q, 3): Q occurs 0 times in round 3 by the reading, 1 times in the engine (first differing visit 1); deciding rules GF-3, GF-4, GF-5, GF-6, GF-5a. GF-5a: AutoGen API reference autogen_agentchat.teams (stable = 0.7.5), read 2026-12-01, DiGraphEdge.activation_group vs GraphFlow ('Loops are permitted'): literal"""
    agents = {
        "S": AssistantAgent("S", model_client=ReplayChatCompletionClient(['.'])),
        "P": AssistantAgent("P", model_client=ReplayChatCompletionClient(['cP cQ', 'cQ'])),
        "Q": AssistantAgent("Q", model_client=ReplayChatCompletionClient(['.'])),
        "E": AssistantAgent("E", model_client=ReplayChatCompletionClient(['.'])),
    }
    builder = DiGraphBuilder()
    builder.add_node(agents["S"])
    builder.add_node(agents["P"])
    builder.add_node(agents["Q"])
    builder.add_node(agents["E"])
    builder.add_edge(agents["P"], agents["P"], condition='cP')
    builder.add_edge(agents["P"], agents["Q"], condition='cQ')
    builder.add_edge(agents["Q"], agents["E"], condition='cE')
    builder.add_edge(agents["Q"], agents["Q"], condition='cQ')
    builder.add_edge(agents["S"], agents["P"], condition=None, activation_group="g2", activation_condition="all")
    builder.set_entry_point(agents["S"])
    flow = GraphFlow(participants=builder.get_participants(), graph=builder.build(), max_turns=4)
    result = await flow.run(task="task")
    speakers = [m.source for m in result.messages if m.source != "user"]
    assert speakers == ['S', 'P', 'P']
    assert 'Digraph execution is complete' in (result.stop_reason or '')
