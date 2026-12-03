"""The enumerated CrewAI space: k methods, each a plain method or a router; the i-th router (in name order) declares
the labels ("go<i>", "stop<i>"), so no two routers share a label (a label listener listens to the label string, CF-7,
whichever router returns it). Isomorphism is decided with the role labels ("go", "stop") on every router; the concrete
labels are then given by the routers' order in the canonical form. Edges out of
a plain method are unconditional (@listen(method)), edges out of a router carry one of its labels (@listen(label));
a method with two or more inputs listens to or_ or and_ over them; at most `max_edges` edges, no self edge, every
cycle passes through a router label (loops as the documentation shows them: through a router's branch), at least one
start, every method reachable from a start. One workflow per isomorphism class (orchestra.enumerate.canonical)."""
import itertools

from orchestra.enumerate import canonical
from orchestra.model import ALL, ANY, DEFAULT, Edge, Workflow, label

def labels(i):
    """The labels of the i-th router."""
    return (f"go{i}", f"stop{i}")


def _cycles_through_label(w):
    plain = {n: [e.dst for e in w.outgoing(n) if e.cond is None] for n in w.nodes}
    # a cycle of unconditional edges only is forbidden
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
    seen, todo = set(w.starts()), list(w.starts())
    while todo:
        n = todo.pop()
        for e in w.outgoing(n):
            if e.dst not in seen:
                seen.add(e.dst)
                todo.append(e.dst)
    return seen == set(w.nodes)


def space(k: int, max_edges: int):
    """Yields (workflow, canonical encoding), one per isomorphism class; counts in space.stats."""
    names = [f"m{i}" for i in range(k)]
    pairs = [(a, b) for a in names for b in names if a != b]
    seen = set()
    stats = {"raw": 0, "filtered": 0, "classes": 0}
    for routers in itertools.product((False, True), repeat=k):
        rlist = [n for n, r in zip(names, routers) if r]
        rset = set(rlist)
        for m in range(1, max_edges + 1):
            for es in itertools.combinations(pairs, m):
                opts = [[None] if a not in rset else [label(l) for l in ("go", "stop")] for a, _ in es]
                for conds in itertools.product(*opts):
                    edges = [Edge(a, b, c) for (a, b), c in zip(es, conds)]
                    multi = [n for n in names if sum(1 for e in edges if e.dst == n) >= 2]
                    for rs in itertools.product((ALL, ANY), repeat=len(multi)):
                        stats["raw"] += 1
                        w = Workflow.make(names, edges, [(n, DEFAULT, r) for n, r in zip(multi, rs)], (),
                                          [(n, ("go", "stop")) for n in rlist])
                        if not w.sources() or not _reachable(w) or not _cycles_through_label(w):
                            stats["filtered"] += 1
                            continue
                        cw, enc = canonical(w)
                        if enc in seen:
                            continue
                        seen.add(enc)
                        stats["classes"] += 1
                        yield concrete(cw), enc
    space.stats = stats


def concrete(w):
    """Gives the i-th router of the canonical form the labels go<i>/stop<i> (edges follow their source router)."""
    rl = [r for r, _ in w.labels]
    idx = {r: i for i, r in enumerate(sorted(rl))}
    es = [Edge(e.src, e.dst, label(f"{e.cond[1]}{idx[e.src]}") if e.cond else None, e.group) for e in w.edges]
    return Workflow.make(w.nodes, es, w.rules, w.entry, [(r, labels(idx[r])) for r in rl])


def wid(w):
    """A readable id: per method its kind and trigger."""
    parts = []
    for n in w.nodes:
        ins = [(e.cond[1] if e.cond else e.src) for e in w.incoming(n)]
        kind = "R" if w.labels_of(n) else "M"
        trig = "start" if not ins else (ins[0] if len(ins) == 1 else
                                         ("and" if w.rule(n, DEFAULT) == ALL else "or") + "(" + ",".join(ins) + ")")
        parts.append(f"{n}:{kind}:{trig}")
    return ";".join(parts)


if __name__ == "__main__":
    import sys, time
    k, me = int(sys.argv[1]), int(sys.argv[2])
    t = time.time()
    n = sum(1 for _ in space(k, me))
    print(k, me, n, space.stats, round(time.time() - t, 1), "s")
