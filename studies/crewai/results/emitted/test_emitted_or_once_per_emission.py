import contextvars

import pytest
from collections import Counter
from crewai.flow.flow import Flow, and_, listen, or_, router, start


@pytest.mark.asyncio
async def test_flow_or_once_per_emission() -> None:
    """diverges / missing run under R(A-consume, T-quiescent): P(logger, 2): logger occurs 1 times in round 2 by the reading, 0 times in the engine (first differing visit 2); deciding rules CF-4, CF-12. CF-4: CrewAI docs 'Flows' (concepts/flows.md, v1.15.47), read 2026-12-01 'Conditional Logic: or' (prose; printed output with two 'Logger:' lines); CF-12: CrewAI docs 'Flows' (concepts/flows.md, v1.15.47), read 2026-12-01 '@listen()' and 'Conditional Logic: or': one run per completion or emission"""
    trace: list = []
    visits: dict = {}
    last: dict = {}           # method or label -> its latest completed (emitting) occurrence
    order: list = []          # completed occurrences in completion order
    current = contextvars.ContextVar("current", default=None)
    and_inputs = {}
    inputs = {'logger': ['second_method', 'start_method']}           # other listeners -> their inputs (methods or labels)
    routers = set()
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
        async def start_method(self, arg=None):
            v = visit('start_method', arg)
            return f"start_method#{v}"

        @start()
        async def second_method(self, arg=None):
            v = visit('second_method', arg)
            return f"second_method#{v}"

        @listen(or_('second_method', 'start_method'))
        async def logger(self, arg=None):
            v = visit('logger', arg)
            return f"logger#{v}"


    result = await F().kickoff_async()
    assert Counter(name for _, name in trace) == Counter({'logger': 2, 'second_method': 1, 'start_method': 1})  # runs per method; the rounds depend on the completion order
