"""Renaming check on the real engine (docs/model.md §3a): for each workflow of a sample, the set of engine words over
all answers and orders must equal, after renaming back, the set for a renamed copy whose new names permute the
lexicographic order of the nodes. Run before any reduced enumeration is trusted.

    python renaming.py <version tag> <n sample> <out.txt>"""
import os
import random
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from orchestra import runner
from orchestra.explore import explore
from orchestra.frameworks.graphflow import GraphFlowAdapter, labelled_space
from orchestra.model import Bounds

from docs_examples import DOCS


def words(ad, w, b):
    """The set of engine words of a workflow over all answers and orders, and whether the exploration was
    complete."""
    out, complete = set(), True
    for run, st in explore(ad, w, b, cap=20000, isolate=True):
        if run is None:
            if st == "truncated":
                complete = False
            else:
                out.add(("status", st[:60]))
        else:
            out.add(run.word)
    return out, complete


def check(args):
    """The renaming check of one workflow: compares its words with those of a random renaming, renamed back.
    Returns (id, True if equal / False if not / None if an exploration was truncated, number of words, renaming)."""
    ad, wid, w, b, seed = args
    rnd = random.Random(seed)
    perm = list(w.nodes)
    rnd.shuffle(perm)
    m = {n: f"x{j}" for j, n in enumerate(perm)}
    inv = {v: k for k, v in m.items()}
    a, ca = words(ad, w, b)
    w2 = w.rename(m)
    b2, cb = words(ad, w2, b)
    bb = {x.rename(inv) if not isinstance(x, tuple) else x for x in b2}
    # a truncated exploration covers a name-dependent part of the tree (the depth-first order follows the engine's
    # list order): such a pair is inconclusive, not a difference
    return wid, (a == bb) if (ca and cb) else None, len(a), m


if __name__ == "__main__":
    tag, n, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    runner.configure(hash_seed="0", preload=["orchestra", "autogen_agentchat.teams"])
    ad, b = GraphFlowAdapter(tag), Bounds(rounds=6)
    rnd = random.Random(1)
    pool = [(gid, w) for gid, w, reach in labelled_space(any_variants=True) if reach]
    sample = rnd.sample(pool, n)
    sample = [(g, w) for g, w in sample if ad.validity(w) is None] + \
             [(k, w) for k, w in DOCS.items() if ad.validity(w) is None]
    with ThreadPoolExecutor(16) as ex:
        res = list(ex.map(check, [(ad, g, w, b, i) for i, (g, w) in enumerate(sample)]))
    bad = [r for r in res if r[1] is False]
    inc = [r for r in res if r[1] is None]
    with open(out, "w") as f:
        f.write(f"version {tag}; workflows checked {len(res)} (valid of a random sample of {n} from the labelled "
                f"default+any spaces, plus the valid documentation examples); B=6; all answers and orders\n")
        f.write(f"words equal up to renaming: {len(res) - len(bad) - len(inc)}; different: {len(bad)}; "
                f"inconclusive (an exploration hit the 20,000-run cap): {len(inc)}\n")
        for wid, ok, nw, m in res:
            f.write(f"{'OK ' if ok else ('BAD' if ok is False else 'INC')} {wid} words={nw} map={m}\n")
    print(open(out).readline(), end="")
    print(open(out).readlines()[1], end="")
