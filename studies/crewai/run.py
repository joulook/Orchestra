"""CrewAI study driver (run with the python of the venv that has crewai installed, HOME and TMPDIR set to scratch
directories, under a network namespace without network):

    python run.py <space> <B> <V> <cap> <out.jsonl> [threads] [--shard=k/n] [--count]

space: docs (the documentation examples and the contract's check flows), k3 (3 methods, up to 6 edges), k4e4 (4
methods, up to 4 edges); the generated spaces as in space.py."""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SPACES = {"k3": (3, 6), "k4e4": (4, 4), "k4e5": (4, 5)}


def items_of(space):
    """(id, workflow, meta) for every workflow of a space."""
    if space == "docs":
        from flows import CHECKS, DOCS
        return [(n, w, {}) for n, w in {**DOCS, **CHECKS}.items()]
    from space import space as gen, wid
    k, me = SPACES[space]
    return [(wid(w), w, {}) for w, _ in gen(k, me)]


if __name__ == "__main__":
    flags = {a.split("=", 1)[0]: (a.split("=", 1) + [""])[1] for a in sys.argv[1:] if a.startswith("--")}
    sys.argv = [a for a in sys.argv if not a.startswith("--")]
    space, B, V, cap, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    threads = int(sys.argv[6]) if len(sys.argv) > 6 else 16
    from orchestra import runner
    runner.configure(hash_seed="0", preload=["orchestra.frameworks.crewai", "crewai.flow.flow"])
    import crewai
    import crewai.flow.runtime as rt
    from orchestra.campaign import run_campaign
    from orchestra.frameworks.crewai import CrewAIAdapter
    from orchestra.frameworks.crewai_spec import CrewAIFlowSpec
    from orchestra.model import Bounds
    items = items_of(space)
    ids = [i[0] for i in items]
    assert len(set(ids)) == len(ids), "duplicate workflow ids"
    header = {"tag": "1.15.47", "space": space, "crewai": crewai.__version__,
              "runtime_md5": hashlib.md5(open(rt.__file__, "rb").read()).hexdigest(), "hash_seed": runner.HASH_SEED,
              "orders": "all", "host": __import__("socket").gethostname(), "threads": threads,
              "space_size": len(items)}
    if "--shard" in flags:
        k, n = map(int, flags["--shard"].split("/"))
        items = [it for i, it in enumerate(items) if i % n == k]
        header["shard"] = f"{k}/{n}"
    header["workflows"] = len(items)
    if "--count" in flags:
        print(json.dumps(header))
        raise SystemExit(0)
    keep = (lambda wid: True) if space == "docs" else (lambda wid: False)
    run_campaign(CrewAIAdapter(), CrewAIFlowSpec(), items, Bounds(rounds=B, visits=V), out, cap=cap,
                 threads=threads, header=header, keep_instances=keep)
