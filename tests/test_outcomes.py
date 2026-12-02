"""One test per outcome of docs/model.md §4."""
import unittest

from orchestra.classify import (BOUND, CONFORMS, DIVERGES, DIVERGES_RES, EXTRA_RUN, REJECTED, SENSITIVE,
                                SPEC_DEFECT, TOOL_ERROR, UNRESOLVED, classify)
from orchestra.enumerate import EnumStats, Space, enumerate_space
from orchestra.model import Bounds, Edge, End, Workflow
from orchestra.report import Scope, Table
from orchestra.spec import SpecFamily

from .fixtures.gf_spec import GFFixture
from .fixtures.graphs import GF_DOCS, issue_6716
from .fixtures.toy import ToyAdapter
from .helpers import F, gf_instance, gf_word

GF = GFFixture()


def outcome(w, rounds, answers, end="complete", bounds=Bounds(rounds=20), inst_rounds=None):
    """The outcome of a step-structured engine word against the GraphFlow fixture."""
    inst = gf_instance(w, inst_rounds or rounds, answers)
    return classify(gf_word(rounds, answers, end), GF, GF.run_all(inst, bounds), erase_order=False)


class Outcomes(unittest.TestCase):
    """One test per outcome."""
    def test_conforms(self):
        self.assertEqual(outcome(issue_6716(), [["generator"]], {}).kind, CONFORMS)

    def test_interpretation_sensitive(self):
        o = outcome(GF_DOCS["ug_ex3_mixed_groups"], [["A", "B", "C"], ["D", "D"]], {})
        self.assertEqual(o.kind, SENSITIVE)
        self.assertEqual(len(o.allowed), 8)  # the M-per-group half of the 16 readings

    def test_diverges_documented(self):
        # writer -> reviewer; the engine runs reviewer a second time with no new edge into it: every reading
        # computes 0; deciding rules GF-3, GF-5, GF-6 documented; GF-9 is silent but the counterfactual credit
        # reading computes the same count, so it does not count.
        o = outcome(GF_DOCS["ug_sequential"], [["writer"], ["reviewer"], ["reviewer"]], {},
                    inst_rounds=[["writer"], ["reviewer"], ["reviewer"]])
        self.assertEqual((o.kind, o.cls), (DIVERGES, EXTRA_RUN))
        a = o.attributions[0]
        self.assertEqual({r for r, _ in a.rules}, {"GF-3", "GF-5", "GF-6"})
        self.assertIn("GF-9", a.dropped)

    def test_diverges_resolution(self):
        o = outcome(issue_6716("any"), [["generator"]], {})
        self.assertEqual(o.kind, DIVERGES_RES)

    def test_unresolved_mixed_status(self):
        # D three times in one step: M-once computes 1, M-per-group 2; GF-10 (silent) is active in the
        # counterfactual test, so the documented rules deciding with it do not make this a divergence.
        o = outcome(GF_DOCS["ug_ex3_mixed_groups"], [["A", "B", "C"], ["D", "D", "D"]], {})
        self.assertEqual(o.kind, UNRESOLVED)
        self.assertTrue(all(any(r == "GF-10" for r, _ in a.rules) for a in o.attributions))

    def test_bound_exhausted(self):
        rounds = [["generator"], ["reviewer"], ["generator"], ["reviewer"]]
        o = outcome(GF_DOCS["ug_loop_summary"], rounds, {}, end="bound", bounds=Bounds(rounds=4))
        self.assertEqual(o.kind, BOUND)

    def test_tool_error_order_only(self):
        # the forced order was C1 then C2, the engine word shows C2 first
        w = GF_DOCS["ug_ex2_groups_any"]
        ans = {("B", 1): F({"PROCESS"}), ("C1", 1): F({"C1_COMPLETE"}), ("C2", 1): F({"C2_COMPLETE"}),
               ("B", 2): F({"DONE"})}
        o = outcome(w, [["A"], ["B"], ["C2", "C1"], ["B"], ["E"]], ans,
                    inst_rounds=[["A"], ["B"], ["C1", "C2"], ["B"], ["E"]])
        self.assertEqual(o.kind, TOOL_ERROR)

    def test_spec_defect(self):
        class Broken(GFFixture):
            def interpret(self, reading, instance, bounds):
                raise ZeroDivisionError("bug in the interpreter")
        b = Broken()
        inst = gf_instance(issue_6716(), [["generator"]], {})
        o = classify(gf_word([["generator"]], {}), b, b.run_all(inst, Bounds()), False)
        self.assertEqual(o.kind, SPEC_DEFECT)

    def test_rejected(self):
        ad = ToyAdapter()
        cyc = Workflow.make(["a", "b"], [Edge("a", "b"), Edge("b", "a")])
        self.assertEqual(ad.validity(cyc), "no start node")
        st = EnumStats()
        back = lambda w: "two-cycle" if any(x.src == e.dst and x.dst == e.src for e in w.edges for x in w.edges) \
            else ad.validity(w)
        list(enumerate_space(Space(nodes=2, reachable=False, entry="single"), back, st))
        self.assertGreater(st.rejected, 0)
        self.assertIn("two-cycle", st.rejections)
        t = Table(Scope("toy", "1", "B=4", "nodes=2", "keywords", ["R"]))
        t.reject("no start node")
        self.assertIn(REJECTED, t.markdown())


if __name__ == "__main__":
    unittest.main()
