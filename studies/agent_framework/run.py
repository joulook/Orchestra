"""Agent Framework study driver (run with the python of a venv that has agent-framework-core installed, TMPDIR set to
a scratch directory, under a network namespace without network):

    python run.py <space> <B> <V> <cap> <out.jsonl> [threads] [--shard=k/n] [--count]

space: docs (the docstring examples and the check workflows of workflows.py), k3 (3 nodes, up to 6 edges), k4e4
(4 nodes, up to 4 edges), k5e6p (5 plain
nodes, up to 6 edges); the generated spaces as in space.py."""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SPACES = {"k3": (3, 6, True), "k4e4": (4, 4, True), "k5e6p": (5, 6, False)}


def items_of(space):
    """(id, workflow, meta) for every workflow of a space."""
    if space == "docs":
        from workflows import CHECKS, DOCS
        return [(n, w, {}) for n, w in {**DOCS, **CHECKS}.items()]
    from space import space as gen, wid
    k, me, routers = SPACES[space]
    return [(wid(w), w, {}) for w, _ in gen(k, me, routers)]


def engine_md5():
    """The md5 of the engine's runner and edge-runner sources, concatenated."""
    import agent_framework._workflows._edge_runner as er
    import agent_framework._workflows._runner as rn
    return hashlib.md5(open(rn.__file__, "rb").read() + open(er.__file__, "rb").read()).hexdigest()


if __name__ == "__main__":
    flags = {a.split("=", 1)[0]: (a.split("=", 1) + [""])[1] for a in sys.argv[1:] if a.startswith("--")}
    sys.argv = [a for a in sys.argv if not a.startswith("--")]
    space, B, V, cap, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    threads = int(sys.argv[6]) if len(sys.argv) > 6 else 16
    from orchestra import runner
    runner.configure(hash_seed="0", preload=["orchestra.frameworks.agent_framework", "agent_framework"])
    import agent_framework
    from orchestra.campaign import run_campaign
    from orchestra.frameworks.agent_framework import AgentFrameworkAdapter
    from orchestra.frameworks.agent_framework_spec import AgentFrameworkSpec
    from orchestra.model import Bounds
    items = items_of(space)
    ids = [i[0] for i in items]
    assert len(set(ids)) == len(ids), "duplicate workflow ids"
    header = {"tag": "1.26.0", "space": space, "agent_framework": agent_framework.__version__,
              "engine_md5": engine_md5(), "hash_seed": runner.HASH_SEED, "orders": "all",
              "host": __import__("socket").gethostname(), "threads": threads, "space_size": len(items)}
    if "--shard" in flags:
        k, n = map(int, flags["--shard"].split("/"))
        items = [it for i, it in enumerate(items) if i % n == k]
        header["shard"] = f"{k}/{n}"
    header["workflows"] = len(items)
    if "--count" in flags:
        print(json.dumps(header))
        raise SystemExit(0)
    keep = (lambda wid: True) if space == "docs" else (lambda wid: False)
    run_campaign(AgentFrameworkAdapter(), AgentFrameworkSpec(), items, Bounds(rounds=B, visits=V), out, cap=cap,
                 threads=threads, header=header, keep_instances=keep)
