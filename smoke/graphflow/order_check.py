# Smoke code, not part of the package. Order-erasure check for GraphFlow (docs/contracts/graphflow.md).
# For every workflow W of a space, every answer choice per occurrence (from the validated alphabet) and every
# release order of the responses inside every round (forced by gating the stubs), run the real engine with
# no pruning. Check: for every run rho, the run with the same answers per occurrence and identity release order
# in every round (it is enumerated too) has the same order-erased word and end state. A failed lookup or a
# different erased word/end is a witness that the continuation depends on the order inside a round.
# Also counted: runs whose engine speaker order (inside rounds) differs from the identity-order run.
import asyncio, itertools, json, os, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfsmoke as G


def explore(spec, bound, max_runs):
    """Runs every answer choice and release order of a spec and checks order erasure (module comment)."""
    v = G.validity(spec, bound)
    if v:
        return {"rejected": v}
    _, graph = G.build(spec, None, bound)
    alpha = G.alphabet(spec, graph)
    loop = asyncio.new_event_loop()
    prefix, runs, complete = [], [], True
    while True:
        pos = [0]
        arities = []

        def choose(ri, occs):
            opts = [sorted(alpha[o[0]].values()) for o in occs]
            combos = list(itertools.product(*opts))
            orders = G.release_orders(occs)
            ar = len(combos) * len(orders)
            idx = prefix[pos[0]] if pos[0] < len(prefix) else 0
            pos[0] += 1
            arities.append(ar)
            combo, order = combos[idx % len(combos)], orders[idx // len(combos)]
            return {occs[i]: combo[i] for i in range(len(occs))}, order

        ctl, end = loop.run_until_complete(G.run_once(spec, bound, choose))
        ident = all(r["release"] == r["occs"] for r in ctl.rounds)
        runs.append((G.assignment(ctl), G.erased(ctl), end, G.ordered(ctl), ident))
        pr = (prefix + [0] * len(arities))[: len(arities)]
        while pr and pr[-1] + 1 >= arities[len(pr) - 1]:
            pr.pop()
        if not pr:
            break
        pr[-1] += 1
        prefix = pr
        if len(runs) >= max_runs:
            complete = False
            break
    loop.close()
    index = {}
    for (a, e, end, o, ident) in runs:
        if ident:
            index[a] = (e, end, o)
    dep, ordiff, multi, ends = [], 0, 0, {}
    for (a, e, end, o, ident) in runs:
        ends[end.split(":")[0]] = ends.get(end.split(":")[0], 0) + 1
        if any(len(r) > 1 for r in e):
            multi += 1
        ref = index.get(a)
        if ref is None or ref[0] != e or ref[1] != end:
            if len(dep) < 5:
                dep.append({"run": [list(map(list, r)) for r in e], "end": end,
                            "identity": None if ref is None else [list(map(list, r)) for r in ref[0]],
                            "identity_end": None if ref is None else ref[1]})
            else:
                dep.append(1)
        elif ref[2] != o:
            ordiff += 1
    return {"runs": len(runs), "complete": complete, "multi_runs": multi, "ends": ends,
            "dependent": len(dep), "examples": [d for d in dep if d != 1], "speaker_order_differs": ordiff,
            "alphabet": {n: sorted(alpha[n].values()) for n in alpha}}


def work(item):
    """Explores one (name, spec, bound, max_runs) item and times it."""
    name, spec, bound, max_runs = item
    t = time.time()
    r = explore(spec, bound, max_runs)
    r["name"], r["secs"] = name, round(time.time() - t, 2)
    return r


def four_node_space(any_variants=False):
    """S (entry), P, Q, leaf E; each of S, P, Q has out-edges to a subset of {P, Q, E}, all conditional
    (substring keyword c<T>) or all unconditional; kept if E is reachable from S."""
    T = ["P", "Q", "E"]
    opts = [()]
    for k in range(1, 4):
        for sub in itertools.combinations(T, k):
            opts.append((sub, False))
            opts.append((sub, True))
    for o in itertools.product(opts, repeat=3):
        edges = []
        for src, op in zip(["S", "P", "Q"], o):
            if op == ():
                continue
            sub, cond = op
            for t in sub:
                edges.append((src, t, ("str", "c" + t) if cond else None, None, None))
        reach, todo = {"S"}, ["S"]
        while todo:
            x = todo.pop()
            for (s, t, *_ ) in edges:
                if s == x and t not in reach:
                    reach.add(t); todo.append(t)
        if "E" not in reach:
            continue
        name = ";".join(f"{s}>{t}{'?' if c else ''}" for (s, t, c, *_ ) in edges)
        base = {"nodes": ["S", "P", "Q", "E"], "entry": "S", "edges": edges}
        if not any_variants:
            yield name, base
            continue
        indeg = {n: sum(1 for e in edges if e[1] == n) for n in base["nodes"]}
        cand = [n for n in base["nodes"] if indeg[n] >= 2]
        for k in range(1, len(cand) + 1):
            for sub in itertools.combinations(cand, k):
                yield name + "|any:" + ",".join(sub), dict(base, act={n: "any" for n in sub})


def four_node_group_space():
    """Explicit activation groups: for each default 4-node workflow and each node t with >= 2 incoming edges, split
    t's incoming edges into two nonempty groups g1, g2 (unordered partition) with conditions in {all, any}^2;
    one such node per workflow; the other edges keep their default group."""
    for name, base in four_node_space():
        edges = base["edges"]
        for t in base["nodes"]:
            inc = [i for i, e in enumerate(edges) if e[1] == t]
            if len(inc) < 2:
                continue
            seen = set()
            for mask in range(1, 2 ** len(inc) - 1):
                g1 = frozenset(i for k, i in enumerate(inc) if mask >> k & 1)
                g2 = frozenset(inc) - g1
                key = frozenset([g1, g2])
                if key in seen:
                    continue
                seen.add(key)
                for c1 in ("all", "any"):
                    for c2 in ("all", "any"):
                        ne = []
                        for i, (s_, t_, c, g, ac) in enumerate(edges):
                            if i in g1:
                                ne.append((s_, t_, c, "g1", c1))
                            elif i in g2:
                                ne.append((s_, t_, c, "g2", c2))
                            else:
                                ne.append((s_, t_, c, g, ac))
                        gname = ",".join(f"{edges[i][0]}" for i in sorted(g1))
                        yield f"{name}|groups:{t}:{gname}={c1}/{c2}", dict(base, edges=ne)


if __name__ == "__main__":
    space, bound, max_runs, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    if space == "docs":
        import doc_specs
        items = [(n, s, bound, max_runs) for n, s in doc_specs.SPECS.items()]
    elif space == "four-groups":
        items = [(n, s, bound, max_runs) for n, s in four_node_group_space()]
    else:
        items = [(n, s, bound, max_runs) for n, s in four_node_space(space == "four-any")]
    t = time.time()
    with Pool(int(os.environ.get("NPROC", "14"))) as p, open(out, "w") as f:
        for r in p.imap_unordered(work, items, chunksize=4):
            f.write(json.dumps(r, default=str) + "\n")
    print("done", len(items), "items in", round(time.time() - t), "s ->", out)
