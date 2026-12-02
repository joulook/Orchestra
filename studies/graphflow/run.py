"""GraphFlow study driver (run with the python of a venv that has autogen-agentchat installed, PYTHONPATH = the
repository root):

    python run.py <version tag> <space> <B> <cap> <out.jsonl> [threads] [orders: all|identity] [--shard=k/n] [--skip=f,...] [--ids=f]

space: default | any (labelled 4-node spaces), groups (explicit-group space: one node with
>= 2 incoming edges split into two named groups, rules in {all, any}^2), docs (the documentation examples).

--shard=k/n keeps the workflows whose position in the space's enumeration is k modulo n (0 <= k < n); --skip=f,... drops
the workflows with a complete record (a line that parses) in any of the given files; --count prints the header with the
number of workflows left and exits; --ids=f keeps only the workflow ids listed in f (one per line), to re-explore part
of a space. Shard and skip are recorded in the header, so a run split across hosts is merged by id
(every id of the space exactly once)."""
import itertools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from orchestra import runner
from orchestra.campaign import run_campaign
from orchestra.frameworks.graphflow import GraphFlowAdapter, labelled_space
from orchestra.frameworks.graphflow_spec import GraphFlowSpec
from orchestra.model import ANY, ALL, Bounds, Edge, Workflow

from docs_examples import DOCS


def group_space():
    """The explicit-group space: for every graph of the default space with E reachable and every node with two
    or more incoming edges, each split of those edges into two named groups g1, g2 with rules in {all, any}^2."""
    for gid, w, reach in labelled_space():
        if not reach:
            continue
        for t in w.nodes:
            inc = list(w.incoming(t))
            if len(inc) < 2:
                continue
            seen = set()
            for mask in range(1, 2 ** len(inc) - 1):
                g1 = frozenset(i for i in range(len(inc)) if mask >> i & 1)
                key = frozenset([g1, frozenset(range(len(inc))) - g1])
                if key in seen:
                    continue
                seen.add(key)
                for r1, r2 in itertools.product((ALL, ANY), repeat=2):
                    es = [e for e in w.edges if e.dst != t] + [
                        Edge(e.src, e.dst, e.cond, "g1" if i in g1 else "g2") for i, e in enumerate(inc)]
                    rules = [(t, "g1", r1), (t, "g2", r2)]
                    name = ",".join(inc[i].src for i in sorted(g1))
                    yield f"{gid}|groups:{t}:{name}={r1}/{r2}", Workflow.make(w.nodes, es, rules, w.entry), True


def present_ids(paths):
    """The ids of the workflows with a complete record in the given campaign files."""
    ids = set()
    for p in paths:
        with open(p) as f:
            for line in f:
                if not line.endswith("\n"):
                    continue  # a partial last line is not a record
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if "id" in r:
                    ids.add(r["id"])
    return ids


if __name__ == "__main__":
    flags = {a.split("=", 1)[0]: (a.split("=", 1) + [""])[1] for a in sys.argv[1:] if a.startswith("--")}
    sys.argv = [a for a in sys.argv if not a.startswith("--")]
    tag, space, B, cap, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    threads = int(sys.argv[6]) if len(sys.argv) > 6 else 16
    orders = sys.argv[7] if len(sys.argv) > 7 else "all"
    runner.configure(hash_seed="0", preload=["orchestra", "autogen_agentchat.teams"])
    import autogen_agentchat
    import autogen_agentchat.teams._group_chat._graph._digraph_group_chat as dg
    import hashlib
    header = {"tag": tag, "space": space, "autogen_agentchat": autogen_agentchat.__version__,
              "dg_md5": hashlib.md5(open(dg.__file__, "rb").read()).hexdigest(), "hash_seed": runner.HASH_SEED,
              "orders": orders, "host": __import__("socket").gethostname(),
              "cpus": sorted(os.sched_getaffinity(0)).__len__(), "threads": threads}
    if space in ("default", "any"):
        items = [(gid, w, {"reach": reach}) for gid, w, reach in labelled_space(space == "any")]
    elif space == "groups":
        items = [(gid, w, {"reach": True}) for gid, w, _ in group_space()]
    elif space == "docs":
        items = [(name, w, {}) for name, w in DOCS.items()]
    else:
        raise SystemExit(space)
    ids = [it[0] for it in items]
    assert len(set(ids)) == len(ids), "duplicate workflow ids in the space"
    header["space_size"] = len(items)
    if "--ids" in flags:
        keep_ids = {line.rstrip("\n") for line in open(flags["--ids"]) if line.strip()}
        unknown = keep_ids - set(ids)
        assert not unknown, f"ids not in the space: {sorted(unknown)[:3]}"
        items = [it for it in items if it[0] in keep_ids]
        header["ids"] = {"file": flags["--ids"], "workflows": len(keep_ids)}
    if "--shard" in flags:
        k, n = map(int, flags["--shard"].split("/"))
        assert 0 <= k < n
        items = [it for i, it in enumerate(items) if i % n == k]
        header["shard"] = f"{k}/{n}"
    if "--skip" in flags:
        done = present_ids(flags["--skip"].split(","))
        before = len(items)
        items = [it for it in items if it[0] not in done]
        header["skip"] = {"files": flags["--skip"].split(","), "skipped": before - len(items)}
    header["workflows"] = len(items)
    if "--count" in flags:
        print(json.dumps(header))
        raise SystemExit(0)
    ad = GraphFlowAdapter(tag, orders=orders)
    keep = (lambda wid: True) if space == "docs" else (lambda wid: False)
    run_campaign(ad, GraphFlowSpec(), items, Bounds(rounds=B), out, cap=cap, threads=threads, header=header,
                 keep_instances=keep)
