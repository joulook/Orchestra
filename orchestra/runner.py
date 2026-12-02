"""Worker runner: a run in its own process, with a timeout, and with network and process creation blocked at the
Python level.

What the package enforces in the worker (and nothing more). Network: for sockets of the families AF_INET and AF_INET6, the
methods connect, connect_ex, send, sendall, sendto and sendmsg of socket.socket raise, and socket.create_connection
raises, and so do socket.getaddrinfo, gethostbyname, gethostbyname_ex and gethostbyaddr (name lookups); this covers
sockets created in the worker and sockets inherited from the parent, as long as they are socket.socket objects. New programs: subprocess.Popen, os.system, os.popen, os.posix_spawn, os.posix_spawnp and the
os.exec* functions raise, so a run cannot start another program. os.fork is NOT blocked: a forked child keeps the
patches (it is the same interpreter) and belongs to the worker's process group, which is killed on timeout. Not
covered: C extensions that call the operating system directly, and sockets that are not socket.socket instances. Complete isolation from the
network needs an operating-system mechanism outside the package, for example starting the whole run inside a
network namespace without interfaces (`unshare -rn`).

Workers are started with the "forkserver" context (a fresh, single-threaded server process forks each worker; plain
fork is unsafe once the parent has threads), so the function and its arguments must be picklable (module-level
functions and classes). The server is started with PYTHONHASHSEED=HASH_SEED (default "0", as in the smoke runs), so
engines that iterate over sets of strings replay identically across sessions; reports record the seed
(report.Scope.hash_seed). Modules listed in PRELOAD (default: orchestra; adapters add their framework) are imported
once in the server instead of in every worker. Each worker makes itself the leader of a new process group; on timeout the whole group is
killed, children included. The result travels back pickled through a pipe.
"""
from __future__ import annotations

import multiprocessing as mp
import os
import socket
import subprocess
import traceback
from dataclasses import dataclass
from typing import Any, Callable

OK, TIMEOUT, CRASH = "ok", "timeout", "crash"
INET = (socket.AF_INET, socket.AF_INET6)


@dataclass
class WorkerResult:
    """The result of a worker: status (ok, timeout or crash), the function's return value, or the error text."""
    status: str
    value: Any = None
    error: str = ""


class Blocked(RuntimeError):
    """Raised in a worker by a blocked network or process-creation call."""
    pass


def _deny(what):
    """A replacement for a blocked function: raises Blocked whatever it is called with."""
    def f(*a, **k):
        raise Blocked(f"{what} blocked by orchestra")
    return f


def _guard(name, orig):
    """A replacement for a socket method that raises Blocked for internet sockets and passes others through (a
    worker still talks to its parent over a pipe or Unix socket)."""
    def f(self, *a, **k):
        if self.family in INET:
            raise Blocked(f"network blocked by orchestra (socket.{name})")
        return orig(self, *a, **k)
    return f


def block_network_and_processes() -> None:
    """Installs the blocking described in the module docstring in the current process."""
    for name in ("connect", "connect_ex", "send", "sendall", "sendto", "sendmsg"):
        setattr(socket.socket, name, _guard(name, getattr(socket.socket, name)))
    socket.create_connection = _deny("network (socket.create_connection)")
    for name in ("getaddrinfo", "gethostbyname", "gethostbyname_ex", "gethostbyaddr"):
        setattr(socket, name, _deny(f"network (socket.{name})"))
    subprocess.Popen.__init__ = _deny("process creation (subprocess.Popen)")
    for name in ("system", "popen", "posix_spawn", "posix_spawnp", "execv", "execve", "execl", "execle", "execlp",
                 "execlpe", "execvp", "execvpe"):
        if hasattr(os, name):
            setattr(os, name, _deny(f"process creation (os.{name})"))



def _child(conn, fn, args, kwargs):
    """The worker's body: new process group, blocking, the call, and its result sent back through the pipe."""
    try:
        os.setpgrp()
        block_network_and_processes()
        conn.send(WorkerResult(OK, fn(*args, **kwargs)))
    except BaseException:  # noqa: BLE001
        try:
            conn.send(WorkerResult(CRASH, None, traceback.format_exc(limit=8)[-2000:]))
        except Exception:  # noqa: BLE001
            pass
    finally:
        conn.close()


CONTEXT = "forkserver"
HASH_SEED = "0"
PRELOAD = ["orchestra"]
_started = False


def configure(hash_seed: str = "0", preload: list | None = None) -> None:
    """Sets the hash seed and the preloaded modules; must be called before the first run of the session."""
    global HASH_SEED, PRELOAD
    if _started:
        raise RuntimeError("the worker server is already running")
    HASH_SEED = hash_seed
    if preload is not None:
        PRELOAD = list(preload)


def _context():
    """The multiprocessing context; on first use it fixes the hash seed and the preloaded modules of the server."""
    global _started
    ctx = mp.get_context(CONTEXT)
    if not _started:
        os.environ["PYTHONHASHSEED"] = HASH_SEED  # inherited by the forkserver process
        if CONTEXT == "forkserver":
            ctx.set_forkserver_preload(PRELOAD)
        _started = True
    return ctx


def run_isolated(fn: Callable, *args, timeout: float = 60.0, **kwargs) -> WorkerResult:
    """Runs fn(*args, **kwargs) in a fresh worker process with the blocking installed, and returns its result,
    TIMEOUT after `timeout` seconds (the worker's process group is killed), or CRASH with the traceback."""
    ctx = _context()
    parent, child = ctx.Pipe(duplex=False)
    p = ctx.Process(target=_child, args=(child, fn, args, kwargs), daemon=False)
    p.start()
    child.close()
    try:
        # no result within the timeout is a TIMEOUT; a closed pipe without a result is a CRASH (the worker died)
        if parent.poll(timeout):
            try:
                res = parent.recv()
            except EOFError:
                res = WorkerResult(CRASH, None, f"worker exited with code {p.exitcode} without a result")
        else:
            res = WorkerResult(TIMEOUT, None, f"timeout after {timeout} s")
    finally:
        if p.is_alive():
            try:
                os.killpg(p.pid, 9)
            except (ProcessLookupError, PermissionError):
                p.kill()
        p.join(5)
        parent.close()
    return res


def run_inline(fn: Callable, *args, **kwargs) -> WorkerResult:
    """Same contract without a process and without the blocking (tests of pure-Python adapters, debugging)."""
    try:
        return WorkerResult(OK, fn(*args, **kwargs))
    except BaseException:  # noqa: BLE001
        return WorkerResult(CRASH, None, traceback.format_exc(limit=8)[-2000:])
