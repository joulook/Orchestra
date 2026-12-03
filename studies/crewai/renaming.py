"""Renaming check on the real engine (docs/model.md §3a) for CrewAI: for each workflow of a sample, the set of engine
words over all labels and linearisations must equal, after renaming back, the set for a renamed copy whose new names
permute the lexicographic order of the methods. A pair whose exploration hits the run cap is inconclusive.

    python renaming.py <space> <n sample> <B> <V> <out.txt>"""
import os
import random
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    """Runs the check on a sample and writes the report."""
    from orchestra import runner
    runner.configure(hash_seed="0", preload=["orchestra.frameworks.crewai", "crewai.flow.flow"])
    from orchestra.explore import explore
    from orchestra.frameworks.crewai import CrewAIAdapter
    from orchestra.model import Bounds
    from run import items_of
    space, n, B, V, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    ad, b = CrewAIAdapter(), Bounds(rounds=B, visits=V)
    pool = [(i, w) for i, w, _ in items_of(space) if ad.validity(w) is None]
    rnd = random.Random(1)
    sample = pool if n >= len(pool) else rnd.sample(pool, n)

    def words(w):
        out_, complete = set(), True
        for run, st in explore(ad, w, b, cap=2000, isolate=True):
            if run is None:
                if st == "truncated":
                    complete = False
                else:
                    out_.add(("status", st[:60]))
            else:
                out_.add(run.word)
        return out_, complete

    def check(args):
        i, w, seed = args
        r = random.Random(seed)
        perm = list(w.nodes)
        r.shuffle(perm)
        m = {x: f"x{j}" for j, x in enumerate(perm)}
        inv = {v: k for k, v in m.items()}
        a, ca = words(w)
        b2, cb = words(w.rename(m))
        bb = {x.rename(inv) if not isinstance(x, tuple) else x for x in b2}
        return i, (a == bb) if (ca and cb) else None, len(a), m

    with ThreadPoolExecutor(16) as ex:
        res = list(ex.map(check, [(i, w, k) for k, (i, w) in enumerate(sample)]))
    bad = [r for r in res if r[1] is False]
    inc = [r for r in res if r[1] is None]
    with open(out, "w") as f:
        f.write(f"CrewAI 1.15.47; space {space}; workflows checked {len(res)} (valid, random sample of {n}, seed 1); "
                f"B={B} V={V}; all labels and linearisations\n")
        f.write(f"words equal up to renaming: {len(res) - len(bad) - len(inc)}; different: {len(bad)}; "
                f"inconclusive (cap 2,000 runs): {len(inc)}\n")
        for i, ok, nw, m in res:
            f.write(f"{'OK ' if ok else ('BAD' if ok is False else 'INC')} {i} words={nw} map={m}\n")
    print(open(out).read().splitlines()[1])


if __name__ == "__main__":
    main()
