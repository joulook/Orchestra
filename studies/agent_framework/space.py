"""The enumerated agent-framework space: k nodes, each a plain executor or a router with the labels ("go", "stop");
the entry is n0 before canonicalisation. Edges join distinct nodes (no self edge), at most `max_edges` of them. A
node with two or more incoming edges takes every split of them into one fan-in (an explicit "all" group of at least
two unconditional edges) and single edges ("any"). An edge out of a router that is not in a fan-in carries one of
its labels; every other edge is unconditional. Kept: every node reachable from the entry, every cycle passes through
a router label. One workflow per isomorphism class (orchestra.enumerate.canonical)."""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from orchestra.enumerate import canonical  # noqa: E402
from orchestra.model import ANY, DEFAULT, Edge, Workflow, label  # noqa: E402

LABELS = ("go", "stop")


def _cycles_through_label(w):
    """Whether every cycle of w passes through an edge with a label condition."""
    plain = {n: [e.dst for e in w.outgoing(n) if e.cond is None] for n in w.nodes}
    state = {}

    def dfs(n):
        state[n] = 1
        for m in plain[n]:
            if state.get(m) == 1 or (m not in state and not dfs(m)):
                return False
        state[n] = 2
        return True
    return all(n in state or dfs(n) for n in w.nodes)


def _reachable(w):
    """Whether every node is reachable from the entry."""
    seen, todo = set(w.starts()), list(w.starts())
    while todo:
        n = todo.pop()
        for e in w.outgoing(n):
            if e.dst not in seen:
                seen.add(e.dst)
                todo.append(e.dst)
    return seen == set(w.nodes)


def _splits(srcs):
    """The fan-in choices for a node with incoming sources srcs: no fan-in, or a subset of at least two."""
    yield ()
    for m in range(2, len(srcs) + 1):
        yield from itertools.combinations(srcs, m)


def space(k: int, max_edges: int, routers_allowed: bool = True):
    """Yields (workflow, canonical encoding), one per isomorphism class; counts in space.stats. Without
    routers_allowed, every node is a plain executor (the space is then acyclic)."""
    names = [f"n{i}" for i in range(k)]
    pairs = [(a, b) for a in names for b in names if a != b]
    seen = set()
    stats = {"raw": 0, "filtered": 0, "classes": 0}
    for routers in itertools.product((False, True) if routers_allowed else (False,), repeat=k):
        rset = {n for n, r in zip(names, routers) if r}
        for m in range(1, max_edges + 1):
            for es in itertools.combinations(pairs, m):
                into = {n: [a for a, b in es if b == n] for n in names}
                multi = [n for n in names if len(into[n]) >= 2]
                for fans in itertools.product(*(list(_splits(into[n])) for n in multi)):
                    fan = {(a, n) for n, f in zip(multi, fans) for a in f}
                    opts = [[None] if a not in rset or (a, b) in fan else [label(l) for l in LABELS] for a, b in es]
                    for conds in itertools.product(*opts):
                        stats["raw"] += 1
                        edges = [Edge(a, b, c, "f" if (a, b) in fan else None) for (a, b), c in zip(es, conds)]
                        anyn = [n for n in names if sum(1 for e in edges if e.dst == n and e.group is None) >= 2]
                        w = Workflow.make(names, edges, [(n, DEFAULT, ANY) for n in anyn], ["n0"],
                                          [(n, LABELS) for n in sorted(rset)])
                        if not _reachable(w) or not _cycles_through_label(w):
                            stats["filtered"] += 1
                            continue
                        cw, enc = canonical(w)
                        if enc in seen:
                            continue
                        seen.add(enc)
                        stats["classes"] += 1
                        yield cw, enc
    space.stats = stats


def wid(w):
    """A readable id: per node its kind and its inputs (single edges, then the fan-in in brackets)."""
    parts = []
    for n in w.nodes:
        kind = "R" if w.labels_of(n) else "M"
        single = [e.src + (f"/{e.cond[1]}" if e.cond else "") for e in w.incoming(n) if e.group is None]
        fan = [e.src for e in w.incoming(n) if e.group is not None]
        ins = ",".join(single + (["[" + ",".join(fan) + "]"] if fan else []))
        parts.append(f"{n}:{kind}:{'entry' if n in w.entry else ''}{'+' if n in w.entry and ins else ''}{ins}")
    return ";".join(parts)


if __name__ == "__main__":
    import sys
    import time
    k, me = int(sys.argv[1]), int(sys.argv[2])
    plain = len(sys.argv) > 3 and sys.argv[3] == "plain"
    t = time.time()
    n = sum(1 for _ in space(k, me, not plain))
    print(k, me, n, space.stats, round(time.time() - t, 1), "s")
