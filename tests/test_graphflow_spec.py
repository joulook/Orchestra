"""S_GraphFlow (orchestra/frameworks/graphflow_spec.py) and the framework-free parts of A_GraphFlow."""
import importlib.util
import unittest

from orchestra.classify import CONFORMS, DIVERGES_RES, SENSITIVE, classify
from orchestra.frameworks.graphflow import alphabet, labelled_space, o_drop_pending
from orchestra.frameworks.graphflow_spec import GraphFlowSpec
from orchestra.model import ANY, Bounds, Edge, Workflow, kw

from .fixtures.graphs import GF_DOCS, issue_6716, issue_7008
from .helpers import F, gf_instance, gf_word

S = GraphFlowSpec()
B = Bounds(rounds=20)


def outcome(w, rounds, answers, end="complete"):
    """The outcome of a step-structured engine word against the GraphFlow family."""
    inst = gf_instance(w, rounds, answers)
    return classify(gf_word(rounds, answers, end), S, S.run_all(inst, B), erase_order=False)


class Family(unittest.TestCase):
    """The family R of the GraphFlow contract on the issue graphs and documentation examples."""
    def test_static(self):
        S.check()
        self.assertEqual(len(S.readings()), 24)

    def test_issue_graphs(self):
        self.assertEqual(outcome(issue_6716(), [["generator"]], {}).kind, CONFORMS)
        self.assertEqual(outcome(issue_6716("any"), [["generator"]], {}).kind, DIVERGES_RES)
        self.assertEqual(outcome(issue_7008("any"), [["director"]], {}).kind, DIVERGES_RES)
        rounds = [["generator"], ["web_surfer"], ["reviewer"], ["web_surfer"], ["reviewer"], ["summary"]]
        o = outcome(issue_6716("group"), rounds, {("reviewer", 2): F({"APPROVE"})})
        # C-sticky keeps generator's credit in web_surfer's default group: with M-per-group, web_surfer would run
        # twice in round 3; every other combination allows the word
        self.assertEqual(o.kind, SENSITIVE)
        self.assertEqual(len(o.allowed), 20)

    def test_docs(self):
        self.assertEqual(outcome(GF_DOCS["ug_ex3_mixed_groups"], [["A", "B", "C"], ["D", "D"]], {}).kind, SENSITIVE)
        self.assertEqual(outcome(GF_DOCS["ug_parallel_join"], [["writer"], ["editor1", "editor2"],
                                                                ["final_reviewer"]], {}).kind, CONFORMS)

    def test_self_loop_literal(self):
        # S -> P, P -> P if cP, P -> E if cE: P's default group {S->P, P->P} ("all", GF-5a literal): P never runs
        w = Workflow.make(["S", "P", "E"], [Edge("S", "P"), Edge("P", "P", kw("cP")), Edge("P", "E", kw("cE"))],
                          entry="S")
        self.assertEqual(outcome(w, [["S"]], {}).kind, CONFORMS)
        o = outcome(w, [["S"], ["P"]], {("P", 1): F({"cE"})}, end="complete")
        self.assertIn(o.kind, ("diverges (resolution)",))  # P running contradicts the literal resolution only
        self.assertTrue(any("GF-5a" in a.rules[i][0] for a in o.attributions for i in range(len(a.rules))))

    def test_sticky_reading(self):
        # C-sticky keeps credit: a join node that ran once runs again when one parent fires again
        w = Workflow.make(["S", "A", "J"], [Edge("S", "A"), Edge("S", "J"), Edge("A", "J"),
                                            Edge("A", "A", kw("x"), "loop")], entry="S")
        inst = gf_instance(w, [["S"], ["A"], ["J", "A"], ["J"]], {("A", 1): F({"x"})})
        words = {r.get("credit"): S.run(r, inst, B).word for r in S.readings()
                 if r.get("mult") == "M-once" and r.get("entry") == "E-entry" and r.get("msg") == "G-own"}
        self.assertNotEqual(words["C-node"], words["C-sticky"])

    def test_states_and_coverage(self):
        inst = gf_instance(issue_6716("group"), [["generator"]], {})
        r = S.run(S.readings()[0], inst, B)
        self.assertIsNotNone(r.state_at(0))
        self.assertIn("GF-2", r.coverage())


class AdapterPure(unittest.TestCase):
    """The parts of the GraphFlow adapter that do not need the engine."""
    def test_labelled_space_counts(self):
        ws = list(labelled_space())
        self.assertEqual(len(ws), 3375)
        self.assertEqual(sum(r for _, _, r in ws), 2760)
        self.assertEqual(sum(1 for _ in labelled_space(True)), 3375 + 8996)

    def test_alphabet_overlapping_keywords(self):
        w = Workflow.make(["a", "b", "c"], [Edge("a", "b", kw("go")), Edge("a", "c", kw("go_on"))])
        al = alphabet(w, "a")
        self.assertEqual(al, [F(), F({"go"}), F({"go", "go_on"})])  # "go_on" alone is not realizable

    def test_o_drop_pending(self):
        w = issue_6716()
        self.assertEqual(o_drop_pending(w, gf_word([["generator"]], {})), frozenset({"web_surfer"}))


@unittest.skipUnless(importlib.util.find_spec("autogen_agentchat"), "autogen-agentchat not installed")
class RealEngine(unittest.TestCase):
    """The adapter on the installed engine (skipped without autogen-agentchat)."""
    def test_6716_any_on_installed_engine(self):
        from orchestra.explore import check_run, explore
        from orchestra.frameworks.graphflow import GraphFlowAdapter
        import autogen_agentchat
        ad = GraphFlowAdapter(autogen_agentchat.__version__)
        w = issue_6716("any")
        kinds = {check_run(ad, S, w, r, Bounds(rounds=6), isolate=False).outcome.kind
                 for r, _ in explore(ad, w, Bounds(rounds=6), isolate=False)}
        self.assertTrue(kinds)


if __name__ == "__main__":
    unittest.main()
