import contextvars

import pytest
from collections import Counter
from crewai.flow.flow import Flow, and_, listen, or_, router, start


@pytest.mark.asyncio
async def test_flow_swapped_router_listener_last_router_only() -> None:
    """diverges / missing run under R(A-consume, T-quiescent): P(x, 2): x occurs 1 times in round 2 by the reading, 0 times in the engine (first differing visit 1); deciding rules CF-3, CF-7. CF-3: CrewAI docs 'Flows' (concepts/flows.md, v1.15.47), read 2026-12-01 '@listen()' ('When that method completes, the listener method will be triggered'; 'can access the output of the task it is listening to as an argument'); CF-7: CrewAI docs 'Flows' (concepts/flows.md, v1.15.47), read 2026-12-01 'Router' ('You can specify different routes based on the output of the method'; 'execute based on the returned value'); CrewAI docs 'Mastering Flow State Management' (guides/flows/mastering-flow-state.md, v1.15.47), read 2026-12-01 'State-Based Conditional Logic': the listeners of the returned label run (prose and printed output agree on this part)"""
    trace: list = []
    visits: dict = {}
    last: dict = {}           # method or label -> its latest completed (emitting) occurrence
    order: list = []          # completed occurrences in completion order
    current = contextvars.ContextVar("current", default=None)
    and_inputs = {}
    inputs = {'r1': ['s'], 'r2': ['s'], 'x': ['a1'], 'p': ['a1']}           # other listeners -> their inputs (methods or labels)
    routers = {'r1', 'x', 'r2'}
    unmatched = {n: [] for n in inputs}        # emissions of a listener's inputs not yet matched to a start
    and_pending = {n: [] for n in and_inputs}  # (input, emission) since an and_ listener's last start

    def visit(name, arg):
        # the round of an occurrence is keyed by its cause, matched as the contract says: an and_ listener to the
        # first point at which every input has emitted since its last start; another listener to an emission of
        # its inputs not yet matched (the token it received if it names one, else the latest); a start: the kickoff
        if name in and_inputs:
            seen, cause = {}, None
            for j, (i, o) in enumerate(and_pending[name]):
                seen[i] = o
                if all(x in seen for x in and_inputs[name]):
                    cause = tuple(sorted(seen[x] for x in and_inputs[name]))
                    del and_pending[name][: j + 1]
                    break
            if cause is None:
                cause = tuple(sorted(last.get(i, "?") for i in and_inputs[name]))
        elif name in inputs:
            pool = unmatched[name]
            if isinstance(arg, str) and arg in pool:
                pool.remove(arg)
                cause = arg
            elif pool:
                cause = pool.pop()
            else:
                cause = max((last[i] for i in inputs[name] if i in last), key=order.index, default="kickoff")
        else:
            cause = "kickoff"
        visits[name] = visits.get(name, 0) + 1
        occ = f"{name}#{visits[name]}"
        current.set(occ)
        trace.append((cause, name))
        return visits[name]

    class F(Flow):
        async def _execute_method(self, method_name, method, *args, **kwargs):
            result, fid = await Flow._execute_method(self, method_name, method, *args, **kwargs)
            occ = current.get()
            order.append(occ)
            emitted = [str(method_name)] + ([str(result)] if str(method_name) in routers else [])
            for x in emitted:
                last[x] = occ
                for t, ins in inputs.items():
                    if x in ins:
                        unmatched[t].append(occ)
                for t, ins in and_inputs.items():
                    if x in ins:
                        and_pending[t].append((x, occ))
            return result, fid

        @start()
        async def s(self, arg=None):
            v = visit('s', arg)
            return f"s#{v}"


        @router('s', emit=['a2', 'b2'])
        async def r2(self, arg=None):
            v = visit('r2', arg)
            return ['a2'][v - 1]

        @router('s', emit=['a1', 'b1'])
        async def r1(self, arg=None):
            v = visit('r1', arg)
            return ['a1'][v - 1]

        @router('a1', emit=['a3', 'b3'])
        async def x(self, arg=None):
            v = visit('x', arg)
            return ['a3'][v - 1]

        @listen('a1')
        async def p(self, arg=None):
            v = visit('p', arg)
            return f"p#{v}"


    result = await F().kickoff_async()
    assert Counter(trace) == Counter({('kickoff', 's'): 1, ('s#1', 'r1'): 1, ('s#1', 'r2'): 1, ('r1#1', 'p'): 1, ('r1#1', 'x'): 1})  # one multiset per round, keyed by its cause
