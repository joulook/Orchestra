"""Probes outside W (contract Section 7): S1, a fan-in buffer left by one run() is consumed by the next run() on the
same Workflow instance; S3, a fan-in source that completes without sending a message; and the code example of the
add_fan_in_edges docstring, run as written. Plain engine runs with ungated executors; prints what each target
received, and whether the example builds."""
import asyncio

from agent_framework import Case, Default, FunctionExecutor, WorkflowBuilder, WorkflowContext


def make(name, log, send=True):
    """An executor that records what it receives and forwards its own name (unless send is False)."""
    async def f(msg: object, ctx: WorkflowContext) -> None:
        log.append((name, msg))
        if send:
            await ctx.send_message(f"{name}:{msg if isinstance(msg, str) else 'list'}")
    return FunctionExecutor(f, id=name, input=object, output=object)


async def s1():
    """Switch to a or b, then fan-in [a, b] -> t; two run() calls on one instance with different branches."""
    log = []
    s, a, b, t = (make(n, log) for n in "sabt")
    wf = (WorkflowBuilder(start_executor=s)
          .add_switch_case_edge_group(s, [Case(condition=lambda m: m.endswith("A"), target=a), Default(target=b)])
          .add_fan_in_edges([a, b], t).build())
    r1 = await wf.run("A")
    n1 = len(log)
    r2 = await wf.run("B")
    print("S1 run 1:", log[:n1], r1.get_final_state())
    print("S1 run 2:", log[n1:], r2.get_final_state())


async def s3():
    """s -> a, s -> b; a completes without sending; fan-in [a, b] -> t."""
    log = []
    s, b, t = (make(n, log) for n in "sbt")
    a = make("a", log, send=False)
    wf = (WorkflowBuilder(start_executor=s).add_edge(s, a).add_edge(s, b).add_fan_in_edges([a, b], t).build())
    r = await wf.run("go")
    print("S3:", log, r.get_final_state())


def doc_fan_in_example():
    """The code example of the WorkflowBuilder.add_fan_in_edges docstring, taken from the installed package and run
    as written (its last line builds the workflow)."""
    import inspect
    import textwrap
    doc = inspect.getdoc(WorkflowBuilder.add_fan_in_edges)
    code = textwrap.dedent(doc.split(".. code-block:: python", 1)[1])
    try:
        exec(compile(code, "add_fan_in_edges docstring example", "exec"), {})
        print("docstring example: built")
    except Exception as e:  # noqa: BLE001
        print(f"docstring example: rejected: {type(e).__name__}: {e}")


asyncio.run(s1())
asyncio.run(s3())
doc_fan_in_example()
