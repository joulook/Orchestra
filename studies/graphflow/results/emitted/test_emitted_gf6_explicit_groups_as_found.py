import pytest
from collections import Counter
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import DiGraphBuilder, GraphFlow
from autogen_ext.models.replay import ReplayChatCompletionClient


@pytest.mark.asyncio
async def test_graphflow_gf6_explicit_groups_as_found() -> None:
    """diverges / extra run under R(C-group, E-all, G-own, M-once): P(E, 3): E occurs 0 times in round 3 by the reading, 1 times in the engine (first differing visit 1); deciding rules GF-3, GF-4, GF-5, GF-6. """
    agents = {
        "S": AssistantAgent("S", model_client=ReplayChatCompletionClient(['.'])),
        "P": AssistantAgent("P", model_client=ReplayChatCompletionClient(['cE cP', 'cE'])),
        "Q": AssistantAgent("Q", model_client=ReplayChatCompletionClient(['.'])),
        "E": AssistantAgent("E", model_client=ReplayChatCompletionClient(['.'])),
    }
    builder = DiGraphBuilder()
    builder.add_node(agents["S"])
    builder.add_node(agents["P"])
    builder.add_node(agents["Q"])
    builder.add_node(agents["E"])
    builder.add_edge(agents["P"], agents["E"], condition='cE')
    builder.add_edge(agents["P"], agents["P"], condition='cP', activation_group="g1", activation_condition="all")
    builder.add_edge(agents["Q"], agents["E"], condition='cE')
    builder.add_edge(agents["S"], agents["P"], condition=None, activation_group="g2", activation_condition="all")
    builder.add_edge(agents["S"], agents["Q"], condition=None)
    builder.set_entry_point(agents["S"])
    flow = GraphFlow(participants=builder.get_participants(), graph=builder.build(), max_turns=4)
    result = await flow.run(task="task")
    speakers = [m.source for m in result.messages if m.source != "user"]
    pos = 0
    assert Counter(speakers[pos:pos + 1]) == Counter(['S'])
    pos += 1
    assert Counter(speakers[pos:pos + 2]) == Counter(['P', 'Q'])
    pos += 2
    assert Counter(speakers[pos:pos + 1]) == Counter(['P'])
    pos += 1
    assert pos == len(speakers)
    assert 'Digraph execution is complete' in (result.stop_reason or '')
