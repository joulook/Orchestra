import asyncio
from collections import Counter

import pytest
from agent_framework import FunctionExecutor, WorkflowBuilder, WorkflowContext

ANSWERS = {('r', 1): 'A'}  # (executor, visit) -> label of a router; plain executors send None
ORDER = [('r', 1), ('a', 1)]  # the completion order the test forces
EXPECTED = [{('r', ('<input>',)): 1}, {('a', ('r',)): 1}]  # per superstep: (executor, sorted senders of what it received) -> runs
STRANDED = [('t', ('a',))]  # (target, sorted senders) of the messages left in fan-in buffers at the end
END = 'complete'


async def _settle() -> None:
    """Lets every runnable task run until it waits (the executors only wait at their gates)."""
    for _ in range(200):
        await asyncio.sleep(0)


@pytest.mark.asyncio
async def test_agent_framework_switch_stranded() -> None:
    """conforms: every reading allows the engine's word; the test pins it"""
    visits, pending, gates, trace = {}, [], {}, []

    def make(name):
        async def body(msg: object, ctx: WorkflowContext) -> None:
            toks = msg if isinstance(msg, list) else [msg]
            if not all(isinstance(t, tuple) for t in toks):
                toks = [("<input>", 0, None, -1)]
            step = max(t[3] for t in toks) + 1
            v = visits[name] = visits.get(name, 0) + 1
            trace.append((step, name, tuple(sorted(t[0] for t in toks))))
            gates[(name, v)] = asyncio.Event()
            pending.append((name, v))
            await gates[(name, v)].wait()
            await ctx.send_message((name, v, ANSWERS.get((name, v)), step))
        return FunctionExecutor(body, id=name, input=object, output=object)

    ex = {n: make(n) for n in ['r', 'a', 'b', 't']}
    builder = WorkflowBuilder(start_executor=ex['r'])
    builder.add_edge(ex["r"], ex["a"], condition=lambda m: m[2] == 'A')
    builder.add_edge(ex["r"], ex["b"], condition=lambda m: m[2] == 'B')
    builder.add_fan_in_edges([ex['a'], ex['b']], ex["t"])
    workflow = builder.build()
    task = asyncio.ensure_future(workflow.run(("<input>", 0, None, -1)))
    for key in ORDER:
        await _settle()
        assert key in pending, f"{key} is not waiting; waiting: {pending}"
        pending.remove(key)
        gates[key].set()
    await _settle()
    if END == "complete":
        await asyncio.wait_for(task, 10)
    else:
        assert not task.done(), "the run ended where the expected word is cut by the bound"
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    got = [Counter((n, s) for k, n, s in trace if k == step) for step in range(len(EXPECTED))]
    assert got == [Counter(r) for r in EXPECTED]
    if END == "complete":
        assert not any(k >= len(EXPECTED) for k, _, _ in trace)
        # the fan-in buffers are not public; the engine keeps them in its runner's edge runners
        left = sorted((r._edges[0].target_id, tuple(sorted(m.data[0] for ms in r._buffer.values() for m in ms)))
                      for r in workflow._runner._edge_runners if getattr(r, "_buffer", None))
        assert left == STRANDED
