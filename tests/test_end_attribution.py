"""END attribution keeps the activation rules behind the end state; END divergence classes."""
import unittest

from orchestra.classify import DIVERGES, DIVERGES_RES, EXTRA_RUN, UNRESOLVED, classify
from orchestra.frameworks.graphflow_spec import GraphFlowSpec
from orchestra.model import ALL, Bounds, Edge, End, Event, Instance, Occ, Word, Workflow
from orchestra.spec import DOCUMENTED, RESOLUTION, Decision, Rule, SpecFamily, SpecRun


class EndBasis(unittest.TestCase):
    """The readiness rules behind an end state take part in its attribution."""
    def test_resolution_behind_end_is_not_documented(self):
        class Fam(SpecFamily):
            framework = "t"
            rules = {"D": Rule("D", DOCUMENTED, "c"), "R": Rule("R", RESOLUTION, "c")}
            dimensions = {}

            def interpret(self, reading, instance, bounds):
                w = Word((Event("kickoff", (Occ("p", 1),)),), End("complete"))
                return SpecRun(w, [{"p": Decision(1, ("D",))}, {"p": Decision(0, ("D", "R")),
                                                                 "END": Decision(0, ("D",), ("D", "R"))}])
        fam = Fam()
        inst = Instance.make("t", Workflow.make(["p"], []), {}, [])
        eng = Word((Event("kickoff", (Occ("p", 1),)),), End("bound"))
        o = classify(eng, fam, fam.run_all(inst, Bounds()), False)
        self.assertEqual((o.kind, o.cls), (DIVERGES_RES, EXTRA_RUN))
        self.assertEqual({r for r, _ in o.attributions[0].rules}, {"D", "R"})


def firings_workflow():
    """The workflow of the firings case (comment below), with its explicit groups."""
    # S > P; P > P if "cP", E if "cE"; Q > E; P's incoming edges in two explicit groups ({P>P}, {S>P}), both "all";
    # entry S, so Q (a source) does not start under E-entry
    es = [Edge("P", "P", ("kw", "cP"), "g1"), Edge("S", "P", None, "g2"), Edge("P", "E", ("kw", "cE")),
          Edge("Q", "E", None)]
    return Workflow.make(["S", "P", "Q", "E"], es, [("P", "g1", ALL), ("P", "g2", ALL)], ("S",))


class Firings(unittest.TestCase):
    """The firings case: an "all" group satisfied after one parent fired twice and the other never."""
    ans = {("S", 1): frozenset(), ("P", 1): frozenset({"cP", "cE"}), ("P", 2): frozenset({"cE"}),
           ("E", 1): frozenset()}

    def run_case(self, rounds, end, B):
        """The outcome of the engine word `rounds` with end state `end` at bound B."""
        w = firings_workflow()
        order = [(o[0], o[1]) for r in rounds for o in r]
        inst = Instance.make("t", w, {k: v for k, v in self.ans.items() if k in order}, order)
        word = Word.of_rounds([tuple(Occ(n, v, self.ans[(n, v)]) for n, v in r) for r in rounds], End(end))
        fam = GraphFlowSpec()
        return classify(word, fam, fam.run_all(inst, Bounds(rounds=B)), False)

    def test_e_runs_with_q_never_run_diverges_on_gf6(self):
        o = self.run_case([[("S", 1)], [("P", 1)], [("P", 2)], [("E", 1)]], "complete", 4)
        self.assertEqual((o.kind, o.cls), (DIVERGES, EXTRA_RUN))
        a = o.attributions[0]
        self.assertEqual((a.violation_kind, a.node), ("count", "E"))
        self.assertIn("GF-6", {r for r, _ in a.rules})

    def test_same_prefix_cut_at_the_bound_is_not_documented(self):
        # at B = 3 the engine is cut with E ready; the readings that agree longest complete: END, whose readiness
        # depends on P's credit (GF-9, silent): unresolved, class extra run
        o = self.run_case([[("S", 1)], [("P", 1)], [("P", 2)]], "bound", 3)
        self.assertEqual((o.kind, o.cls), (UNRESOLVED, EXTRA_RUN))
        self.assertIn("GF-9", {r for a in o.attributions for r, _ in a.rules})


if __name__ == "__main__":
    unittest.main()
