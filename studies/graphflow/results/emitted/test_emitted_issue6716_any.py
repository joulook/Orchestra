import pytest
from collections import Counter
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import DiGraphBuilder, GraphFlow
from autogen_ext.models.replay import ReplayChatCompletionClient


@pytest.mark.asyncio
async def test_graphflow_issue6716_any() -> None:
    """diverges (resolution) / early stop under R(C-group, E-all, G-own, M-once): P(web_surfer, 1): web_surfer occurs 1 times in round 1 by the reading, 0 times in the engine (first differing visit 1); deciding rules GF-3, GF-4, GF-5, GF-6, GF-8. GF-8: AutoGen API reference autogen_agentchat.teams (stable = 0.7.5), read 2026-12-01, GraphFlow (activation='all'/'any'), DiGraphNode.activation, add_node vs DiGraphEdge.activation_condition: node activation for groups of unset edges"""
    agents = {
        "generator": AssistantAgent("generator", model_client=ReplayChatCompletionClient(['.'])),
        "web_surfer": AssistantAgent("web_surfer", model_client=ReplayChatCompletionClient(['.', '.', '.'])),
        "reviewer": AssistantAgent("reviewer", model_client=ReplayChatCompletionClient(['.', '.'])),
        "summary": AssistantAgent("summary", model_client=ReplayChatCompletionClient(['.'])),
    }
    builder = DiGraphBuilder()
    builder.add_node(agents["generator"])
    builder.add_node(agents["web_surfer"], activation="any")
    builder.add_node(agents["reviewer"])
    builder.add_node(agents["summary"])
    builder.add_edge(agents["generator"], agents["web_surfer"], condition=None)
    builder.add_edge(agents["reviewer"], agents["summary"], condition='APPROVE')
    builder.add_edge(agents["reviewer"], agents["web_surfer"], condition=lambda m: frozenset(k for k in ['APPROVE'] if k in m.to_model_text()) in {frozenset([])})
    builder.add_edge(agents["web_surfer"], agents["reviewer"], condition=None)
    builder.set_entry_point(agents["generator"])
    flow = GraphFlow(participants=builder.get_participants(), graph=builder.build(), max_turns=6)
    result = await flow.run(task="task")
    speakers = [m.source for m in result.messages if m.source != "user"]
    assert speakers == ['generator', 'web_surfer', 'reviewer', 'web_surfer', 'reviewer', 'web_surfer']
    assert 'Maximum number of turns' in (result.stop_reason or '')
