"""Stub model: the answers come from a Chooser, the completion order is forced by gates. No model is ever called.

`Gates` is the asyncio forcing mechanism of the contracts: each stub occurrence registers and awaits its own event;
the driver releases one occurrence at a time. `quiescent` is the loop-quiescence check of the CrewAI contract
(empty ready queue, no timers, no task waiting on a future chained from a thread, arrivals unchanged).
"""
from __future__ import annotations

import asyncio

from .adapter import Chooser


class AnswerBook:
    """Visit counting and answers for stub agents."""

    def __init__(self, chooser: Chooser, alphabet_of):
        self.chooser, self.alphabet_of = chooser, alphabet_of
        self.visits: dict = {}
        self.used: dict = {}

    def next(self, node: str):
        """Counts a new visit of `node` and asks the chooser for its answer; returns ((node, visit), answer)."""
        v = self.visits.get(node, 0) + 1
        self.visits[node] = v
        a = self.chooser.answer(node, v, list(self.alphabet_of(node)))
        self.used[(node, v)] = a
        return (node, v), a


class Gates:
    """Per-occurrence asyncio events by which the driver releases stub occurrences one at a time, in the chosen
    order. Records arrivals, releases and occurrences cancelled while waiting."""
    def __init__(self):
        self.events: dict = {}
        self.pending: list = []
        self.arrivals = 0
        self.released: list = []
        self.cancelled: list = []

    def arrive(self, key) -> asyncio.Event:
        """Registers an occurrence at its gate and returns the event it waits on."""
        ev = asyncio.Event()
        self.events[key] = ev
        self.pending.append(key)
        self.arrivals += 1
        return ev

    async def wait(self, key) -> None:
        """Waits until the occurrence is released; a cancellation is recorded and re-raised."""
        try:
            await self.events[key].wait()
        except asyncio.CancelledError:
            self.cancelled.append(key)
            raise

    def release(self, key) -> None:
        """Releases a pending occurrence."""
        self.pending.remove(key)
        self.released.append(key)
        self.events[key].set()


def _chained(w) -> bool:
    """Whether future w (or a future it gathers) waits on a future chained from a thread (run_in_executor)."""
    if w.done():
        return False
    if any("_chain_future" in repr(cb) for cb in (w._callbacks or [])):
        return True
    return any(_chained(c) for c in getattr(w, "_children", []) if not isinstance(c, asyncio.Task))


def _thread_wait(loop) -> bool:
    """Whether a task other than the caller waits on a thread."""
    me = asyncio.current_task()
    return any(t is not me and not t.done() and t._fut_waiter is not None and _chained(t._fut_waiter)
               for t in asyncio.all_tasks(loop))


async def quiescent(gates: Gates, done, quiet: int = 3, max_checks: int = 10000) -> bool:
    """Waits until the loop is quiescent (see module doc); False if max_checks is exceeded. Uses private asyncio
    attributes of CPython 3.13 (loop._ready, loop._scheduled, Task._fut_waiter)."""
    loop = asyncio.get_running_loop()
    q, last, n = 0, None, 0
    while q < quiet:
        thread = _thread_wait(loop)
        await asyncio.sleep(0.0005 if thread else 0)
        n += 1
        if n > max_checks:
            return False
        # quiescent: `quiet` consecutive checks with nothing ready or scheduled, no task waiting on a thread, and no
        # change in pending gates, arrivals or completion
        state = (len(gates.pending), gates.arrivals, done())
        idle = not loop._ready and not thread and not loop._scheduled
        q = q + 1 if (idle and state == last) else 0
        last = state
    return True
