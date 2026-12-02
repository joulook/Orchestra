"""Canonical form and isomorphism reduction of the enumeration."""
import itertools
import random
import unittest

from orchestra.enumerate import EnumStats, Space, canonical, enumerate_space, isomorphic, _raw, _reachable
from orchestra.model import ANY, Edge, Workflow, kw

from .fixtures.graphs import GF_DOCS, issue_6716, issue_7008


class Canonical(unittest.TestCase):
    """The canonical form is a complete invariant, and the reduction counts match brute force."""
    def test_invariant_under_renaming(self):
        rnd = random.Random(1)
        for w in [issue_6716("any"), issue_6716("group"), issue_7008("group"), *GF_DOCS.values()]:
            cw, enc = canonical(w)
            for _ in range(5):
                names = list(w.nodes)
                rnd.shuffle(names)
                w2 = w.rename(dict(zip(w.nodes, [f"z{n}" for n in names])))
                self.assertEqual(canonical(w2)[1], enc)
            self.assertTrue(isomorphic(w, cw))

    def test_distinguishes(self):
        a = issue_6716("default")
        b = issue_6716("any")
        c = issue_6716("group")
        encs = {canonical(x)[1] for x in (a, b, c)}
        self.assertEqual(len(encs), 3)

    def test_complete_invariant_on_small_space(self):
        # pairwise brute-force isomorphism agrees with equality of canonical forms
        space = Space(nodes=3, conds=(None, kw("c")), max_edges=3, node_rules=("all", ANY),
                      explicit_groups=True, entry="single")
        ws = [w for w in _raw(space) if _reachable(w)]
        rnd = random.Random(2)
        sample = rnd.sample(ws, 120)
        encs = [canonical(w)[1] for w in sample]
        for i, j in itertools.combinations(range(len(sample)), 2):
            self.assertEqual(encs[i] == encs[j], isomorphic(sample[i], sample[j]), (sample[i], sample[j]))

    def test_orbit_count_matches_brute_force(self):
        # classes found by canonical forms == classes found by grouping with the brute-force isomorphism test
        space = Space(nodes=3, conds=(None, kw("c")), max_edges=2, node_rules=("all", ANY), entry="single")
        ws = [w for w in _raw(space) if _reachable(w)]
        reps = []
        for w in ws:
            if not any(isomorphic(w, r) for r in reps):
                reps.append(w)
        self.assertEqual(len(reps), len({canonical(w)[1] for w in ws}))

    def test_reduction_counts(self):
        st = EnumStats()
        classes = list(enumerate_space(Space(nodes=3, conds=(None, kw("c")), max_edges=3), stats=st))
        self.assertEqual(len(classes), st.unique - st.rejected)
        self.assertGreater(st.raw, st.unique)
        self.assertEqual(st.duplicates, 0)
        self.assertLessEqual(st.raw, st.unique * 6)  # an orbit has at most 3! members
        # each class once: canonical forms are distinct and canonical forms are fixed points
        encs = [canonical(w)[1] for w in classes]
        self.assertEqual(len(encs), len(set(encs)))
        for w in classes[:50]:
            self.assertEqual(canonical(w)[0], w)


if __name__ == "__main__":
    unittest.main()
