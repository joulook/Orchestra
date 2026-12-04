"""Renaming check on the real engine (docs/model.md Section 3a) for Agent Framework: for each workflow of a sample,
the set of engine words over all answers and completion orders must equal, after renaming back, the set for a renamed
copy whose new names permute the lexicographic order of the nodes. A pair whose exploration hits the run cap is
inconclusive.

    python renaming.py <space> <n sample> <B> <V> <out.txt> [threads]"""
import os
import random
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def rename_word(word, m):
    """An Agent Framework word with its nodes renamed: occurrences, the (node, senders) lists in the causes, and the
    stranded buffers in the end value. Comparable as a set element and as the comparator compares rounds (as
    multisets, visit numbers erased): rounds and causes are put in sorted form, visits set to 0."""
    from orchestra.model import End, Event, Occ, Word

    def deliv(ds):
        return tuple(sorted((m.get(n, n), tuple(sorted(m.get(s, s) for s in ss))) for n, ss in ds))
    evs = []
    for e in word.events:
        cause = e.cause if not isinstance(e.cause, tuple) else (e.cause[0], e.cause[1], deliv(e.cause[2]))
        evs.append(Event(cause, tuple(sorted((Occ(m[o.node], 0, o.answer) for o in e.round), key=repr))))
    val = word.end.value
    if val is not None:
        val = deliv(val)
    return Word(tuple(evs), End(word.end.kind, val), word.cancelled)


def main():
    """Runs the check on a sample and writes the report."""
    from orchestra import runner
    runner.configure(hash_seed="0", preload=["orchestra.frameworks.agent_framework", "agent_framework"])
    from orchestra.explore import explore
    from orchestra.frameworks.agent_framework import AgentFrameworkAdapter
    from orchestra.model import Bounds
    from run import items_of
    space, n, B, V, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    threads = int(sys.argv[6]) if len(sys.argv) > 6 else 16
    ad, b = AgentFrameworkAdapter(), Bounds(rounds=B, visits=V)
    pool = [(i, w) for i, w, _ in items_of(space) if ad.validity(w) is None]
    rnd = random.Random(1)
    sample = pool if n >= len(pool) else rnd.sample(pool, n)

    def words(w, back):
        out_, complete = set(), True
        for run, st in explore(ad, w, b, cap=2000, isolate=True):
            if run is None:
                if st == "truncated":
                    complete = False
                else:
                    out_.add(("status", st[:60]))
            else:
                out_.add(rename_word(run.word, back))
        return out_, complete

    def check(args):
        i, w, seed = args
        r = random.Random(seed)
        perm = list(w.nodes)
        r.shuffle(perm)
        m = {x: f"x{j}" for j, x in enumerate(perm)}
        inv = {v: k for k, v in m.items()}
        a, ca = words(w, {x: x for x in w.nodes})
        b2, cb = words(w.rename(m), inv)
        return i, (a == b2) if (ca and cb) else None, len(a), m

    with ThreadPoolExecutor(threads) as ex:
        res = list(ex.map(check, [(i, w, k) for k, (i, w) in enumerate(sample)]))
    bad = [r for r in res if r[1] is False]
    inc = [r for r in res if r[1] is None]
    with open(out, "w") as f:
        f.write(f"Agent Framework 1.26.0; space {space}; workflows checked {len(res)} (valid, random sample of {n}, "
                f"seed 1); B={B} V={V}; all answers and completion orders\n")
        f.write(f"words equal up to renaming: {len(res) - len(bad) - len(inc)}; different: {len(bad)}; "
                f"inconclusive (cap 2,000 runs): {len(inc)}\n")
        for i, ok, nw, m in res:
            f.write(f"{'OK ' if ok else ('BAD' if ok is False else 'INC')} {i} words={nw} map={m}\n")
    print(open(out).read().splitlines()[1])


if __name__ == "__main__":
    main()
