"""The comparator: first difference, violated predicate, order-only differences and renumbering."""
import unittest

from orchestra.compare import END, allows, first_difference, violated
from orchestra.model import End, Event, Occ, Word, KICKOFF

from .helpers import gf_word


class CompareTests(unittest.TestCase):
    """First difference and violated predicate on hand-made words."""
    def test_abc_bad_attribution_case(self):
        # rounds [A, B, C] (engine) and [B, A, D] (reading): the first differing place names A/B, whose
        # multiplicities agree; the violated predicate must be about C (C before D by name).
        e = gf_word([["S"], ["A", "B", "C"]], {})
        s = gf_word([["S"], ["B", "A", "D"]], {})
        k = first_difference(e, s, erase_order=False)
        self.assertEqual(k, 1)
        v = violated(e, s, k, erase_order=False)
        self.assertEqual((v.kind, v.node, v.engine_count, v.spec_count), ("count", "C", 1, 0))

    def test_order_only(self):
        e = gf_word([["S"], ["A", "B"]], {})
        s = gf_word([["S"], ["B", "A"]], {})
        self.assertEqual(violated(e, s, first_difference(e, s, False), False).kind, "order-only")
        # under the multiset switch there is no difference
        self.assertIsNone(first_difference(e, s, erase_order=True))
        self.assertTrue(allows(s, e, erase_order=True))
        self.assertFalse(allows(s, e, erase_order=False))

    def test_end_difference(self):
        e = gf_word([["S"]], {}, end="complete")
        s = gf_word([["S"]], {}, end="bound")
        self.assertEqual(first_difference(e, s, False), END)
        self.assertEqual(violated(e, s, END, False).kind, "end")

    def test_missing_round_and_visit_choice(self):
        e = gf_word([["S"], ["A"]], {})
        s = gf_word([["S"], ["A"], ["A", "A"]], {})
        v = violated(e, s, first_difference(e, s, False), False)
        self.assertEqual((v.kind, v.node, v.visit, v.engine_count, v.spec_count), ("count", "A", 2, 0, 2))

    def test_cause_difference(self):
        a = Word((Event(KICKOFF, (Occ("s", 1),)), Event(("s", 1), (Occ("x", 1),))), End("complete"))
        b = Word((Event(KICKOFF, (Occ("s", 1),)), Event(("t", 1), (Occ("x", 1),))), End("complete"))
        self.assertEqual(violated(a, b, 1, True).kind, "event-order")

    def test_value_and_cancelled_compared(self):
        a = Word((), End("complete", "x#1"))
        b = Word((), End("complete", "y#1"))
        self.assertFalse(allows(a, b, True))
        c = Word((), End("complete", "x#1"), frozenset({("z", 1)}))
        self.assertFalse(allows(a, c, True))


if __name__ == "__main__":
    unittest.main()


class Renumbering(unittest.TestCase):
    """Visit renumbering inside a round and forced answers are not count violations."""
    def test_equal_multiplicity_different_visits_is_not_a_count(self):
        from orchestra.model import End, Occ, Word
        e = Word.of_rounds([[Occ("A", 1)], [Occ("A", 2), Occ("B", 1)]], End("complete"))
        s = Word.of_rounds([[Occ("A", 1)], [Occ("A", 3), Occ("B", 1)]], End("complete"))
        v = violated(e, s, first_difference(e, s, False), False)
        self.assertEqual(v.kind, "order-only")
        # with the order erased, visit numbers inside a round are erased too: no difference
        self.assertIsNone(first_difference(e, s, True))

    def test_answer_mismatch(self):
        from orchestra.model import End, Occ, Word
        e = Word.of_rounds([[Occ("A", 1, "x")]], End("complete"))
        s = Word.of_rounds([[Occ("A", 1, "y")]], End("complete"))
        self.assertEqual(violated(e, s, first_difference(e, s, False), False).kind, "answer mismatch")
