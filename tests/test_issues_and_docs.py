"""#6716/#7008 and the documentation examples of both frameworks against the reduced fixture specifications.
Engine words: GraphFlow 0.7.5 behaviour as observed on the engine (the issue graphs) and the
documentation-example runs (graphflow.md 8.1); CrewAI 1.15.47 words as recorded by the causal smoke runs
(crewai-flow.md Section 7)."""
import unittest

from orchestra.classify import CONFORMS, DIVERGES_RES, EARLY_STOP, SENSITIVE, classify
from orchestra.model import Bounds

from .fixtures.cr_spec import CRFixture
from .fixtures.gf_spec import GFFixture
from .fixtures.graphs import CR_FLOWS, GF_DOCS, issue_6716, issue_7008
from .helpers import F, cr_instance, cr_word, gf_instance, gf_word

GF, CR = GFFixture(), CRFixture()
B = Bounds(rounds=20)


def gf_outcome(w, rounds, answers, end="complete", bounds=B):
    """The outcome of a step-structured engine word against the GraphFlow fixture."""
    inst = gf_instance(w, rounds, answers)
    word = gf_word(rounds, answers, end)
    return classify(word, GF, GF.run_all(inst, bounds), erase_order=False)


class Issues(unittest.TestCase):
    """The graphs of microsoft/autogen#6716 and #7008."""
    def test_6716_default_conforms(self):
        # documented default: web_surfer waits for both parents; the flow stops after the generator
        o = gf_outcome(issue_6716(), [["generator"]], {})
        self.assertEqual(o.kind, CONFORMS)

    def test_6716_any_diverges_resolution(self):
        # 0.7.5 ignores node-level "any" (drop after generator); the decision rests on GF-8's resolution
        o = gf_outcome(issue_6716("any"), [["generator"]], {})
        self.assertEqual((o.kind, o.cls), (DIVERGES_RES, EARLY_STOP))
        self.assertTrue(all("GF-8" in dict(a.rules) for a in o.attributions))
        self.assertTrue(all("GF-9" not in dict(a.rules) for a in o.attributions))  # web_surfer had not run

    def test_6716_group_conforms(self):
        rounds = [["generator"], ["web_surfer"], ["reviewer"], ["web_surfer"], ["reviewer"], ["summary"]]
        o = gf_outcome(issue_6716("group"), rounds, {("reviewer", 2): F({"APPROVE"})})
        self.assertEqual(o.kind, CONFORMS, o)

    def test_7008(self):
        self.assertEqual(gf_outcome(issue_7008(), [["director"]], {}).kind, CONFORMS)
        o = gf_outcome(issue_7008("any"), [["director"]], {})
        self.assertEqual(o.kind, DIVERGES_RES)
        rounds = [["director"], ["writer"], ["retrieval"], ["writer"], ["director"], ["end"]]
        ans = {("writer", 2): F({"APPROVE"}), ("director", 2): F({"TERMINATE"})}
        self.assertEqual(gf_outcome(issue_7008("group"), rounds, ans).kind, CONFORMS)


class GraphFlowDocs(unittest.TestCase):
    """The GraphFlow documentation examples with their recorded engine words."""
    def test_examples(self):
        cases = {
            "ug_sequential": ([["writer"], ["reviewer"]], {}, CONFORMS),
            "ug_parallel_join": ([["writer"], ["editor1", "editor2"], ["final_reviewer"]], {}, CONFORMS),
            "ug_loop_summary": ([["generator"], ["reviewer"], ["generator"], ["reviewer"], ["summary"]],
                                {("reviewer", 2): F({"APPROVE"})}, CONFORMS),
            "ug_ex1_groups_all": ([["A"], ["B"], ["C"], ["B"], ["E"]],
                                  {("B", 1): F({"CONTINUE"}), ("B", 2): F({"STOP"})}, CONFORMS),
            "ug_ex2_groups_any": ([["A"], ["B"], ["C1", "C2"], ["B"], ["E"]],
                                  {("B", 1): F({"PROCESS"}), ("C1", 1): F({"C1_COMPLETE"}),
                                   ("C2", 1): F({"C2_COMPLETE"}), ("B", 2): F({"DONE"})}, CONFORMS),
            # D occurs twice in one step: allowed by M-per-group only
            "ug_ex3_mixed_groups": ([["A", "B", "C"], ["D", "D"]], {}, SENSITIVE),
            "ds_fanout": ([["A"], ["B", "C"]], {}, CONFORMS),
            "ds_branching": ([["A"], ["B"]], {("A", 1): F({"yes"})}, CONFORMS),
        }
        for name, (rounds, ans, want) in cases.items():
            with self.subTest(name):
                o = gf_outcome(GF_DOCS[name], rounds, ans)
                self.assertEqual(o.kind, want, (name, o))
        o = gf_outcome(GF_DOCS["ug_ex3_mixed_groups"], [["A", "B", "C"], ["D", "D"]], {})
        self.assertTrue(all("M-per-group" in r for r in o.allowed))


class CrewAIFlows(unittest.TestCase):
    """The CrewAI documentation examples and check flows with their recorded words."""
    def check(self, name, order, events, value, answers=None):
        """The outcome of an event-structured engine word against the CrewAI fixture."""
        w = CR_FLOWS[name]
        inst = cr_instance(w, order, answers)
        word = cr_word(events, value, answers)
        return classify(word, CR, CR.run_all(inst, Bounds(rounds=50)), erase_order=True)

    def test_fl_and(self):
        o = self.check("fl_and", ["start_method#1", "second_method#1", "logger#1"],
                       [("kickoff", ["start_method#1"]), ("start_method#1", ["second_method#1"]),
                        ("second_method#1", []), (("start_method#1", "second_method#1"), ["logger#1"]),
                        ("logger#1", [])], "logger#1")
        self.assertEqual(o.kind, CONFORMS, o)

    def test_fl_router_both_labels(self):
        for lab, listener in (("success", "third_method"), ("failed", "fourth_method")):
            with self.subTest(lab):
                ans = {("second_method", 1): lab}
                o = self.check("fl_router", ["start_method#1", "second_method#1", f"{listener}#1"],
                               [("kickoff", ["start_method#1"]), ("start_method#1", ["second_method#1"]),
                                ("second_method#1", [f"{listener}#1"]), (f"{listener}#1", [])],
                               f"{listener}#1", ans)
                self.assertEqual(o.kind, CONFORMS, o)

    def test_fl_output(self):
        o = self.check("fl_output", ["first_method#1", "second_method#1"],
                       [("kickoff", ["first_method#1"]), ("first_method#1", ["second_method#1"]),
                        ("second_method#1", [])], "second_method#1")
        self.assertEqual(o.kind, CONFORMS, o)

    def test_and_label(self):
        # and_("go", m): caused by {the router occurrence that emitted go, m's completion}
        ans = {("r", 1): "go"}
        o = self.check("and_label", ["s#1", "r#1", "m#1", "j#1"],
                       [("kickoff", ["s#1"]), ("s#1", ["m#1", "r#1"]), ("r#1", []), ("m#1", []),
                        (("m#1", "r#1"), ["j#1"]), ("j#1", [])], "j#1", ans)
        self.assertEqual(o.kind, CONFORMS, o)

    def test_router_sibling(self):
        # the label listener g belongs to r's round although it starts after p's and q's completions
        ans = {("r", 1): "go"}
        o = self.check("router_sibling", ["s#1", "r#1", "p#1", "q#1", "g#1"],
                       [("kickoff", ["s#1"]), ("s#1", ["r#1", "p#1"]), ("r#1", ["g#1"]), ("p#1", ["q#1"]),
                        ("q#1", []), ("g#1", [])], "g#1", ans)
        self.assertEqual(o.kind, CONFORMS, o)
        # the same word with g attributed by arrival time (to q) does not conform
        bad = self.check("router_sibling", ["s#1", "r#1", "p#1", "q#1", "g#1"],
                         [("kickoff", ["s#1"]), ("s#1", ["r#1", "p#1"]), ("r#1", []), ("p#1", ["q#1"]),
                          ("q#1", ["g#1"]), ("g#1", [])], "g#1", ans)
        self.assertNotEqual(bad.kind, CONFORMS)


if __name__ == "__main__":
    unittest.main()
