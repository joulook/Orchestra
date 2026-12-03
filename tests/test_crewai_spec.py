"""S_CrewAIFlow on hand-written engine words (no engine needed)."""
import unittest

from orchestra.classify import CONFORMS, DIVERGES, DIVERGES_RES, EARLY_STOP, MISSING_RUN, classify
from orchestra.frameworks.crewai_spec import CrewAIFlowSpec
from orchestra.model import ALL, ANY, DEFAULT, Bounds, Edge, Workflow, label

from .helpers import cr_instance, cr_word

FAM = CrewAIFlowSpec()
B = Bounds(rounds=10, visits=2)


def flow(nodes, edges, rules=(), labels=()):
    return Workflow.make(nodes, edges, [(n, DEFAULT, r) for n, r in rules], (), labels)


FL_OR = flow(["s", "m", "lg"], [Edge("s", "m"), Edge("s", "lg"), Edge("m", "lg")], [("lg", ANY)])
FANOUT_OR = flow(["s", "a", "b", "c"], [Edge("s", "a"), Edge("s", "b"), Edge("a", "c"), Edge("b", "c")], [("c", ANY)])
ROUTER = flow(["s", "r", "t", "f"], [Edge("s", "r"), Edge("r", "t", label("ok")), Edge("r", "f", label("ko"))],
              labels=[("r", ("ok", "ko"))])


class CrewAISpec(unittest.TestCase):
    def test_or_once_per_emission(self):
        # the engine runs the or_ listener once although both inputs emit (CF-4: once per emission)
        inst = cr_instance(FL_OR, ["s#1", "m#1", "lg#1"])
        word = cr_word([("kickoff", ["s#1"]), ("s#1", ["m#1", "lg#1"]), ("m#1", []), ("lg#1", [])], "lg#1")
        o = classify(word, FAM, FAM.run_all(inst, B), True)
        self.assertEqual((o.kind, o.cls), (DIVERGES, MISSING_RUN))
        self.assertIn("CF-4", {r for r, _ in o.attributions[0].rules})

    def test_cancelled_plain_listener(self):
        # b (a plain listener of s) is cancelled by the engine: CF-3 says it runs
        inst = cr_instance(FANOUT_OR, ["s#1", "a#1", "c#1"])
        word = cr_word([("kickoff", ["s#1"]), ("s#1", ["a#1", "b#1"]), ("a#1", ["c#1"]), ("c#1", [])], "c#1",
                       cancelled=["b#1"])
        o = classify(word, FAM, FAM.run_all(inst, B), True)
        self.assertEqual((o.kind, o.cls), (DIVERGES, EARLY_STOP))
        self.assertEqual({r for r, _ in o.attributions[0].rules}, {"CF-3"})

    def test_router_returned_label_only(self):
        inst = cr_instance(ROUTER, ["s#1", "r#1", "t#1"], {("r", 1): "ok"})
        word = cr_word([("kickoff", ["s#1"]), ("s#1", ["r#1"]), ("r#1", ["t#1"]), ("t#1", [])], "t#1",
                       {("r", 1): "ok"})
        o = classify(word, FAM, FAM.run_all(inst, B), True)
        self.assertEqual(o.kind, CONFORMS)

    def test_returned_label_listener_missing_is_documented(self):
        # the listener of the returned label does not run: CF-3 and CF-7 (documented); the resolution CF-7r (other
        # labels' listeners do not run) is not involved
        inst = cr_instance(ROUTER, ["s#1", "r#1"], {("r", 1): "ok"})
        word = cr_word([("kickoff", ["s#1"]), ("s#1", ["r#1"]), ("r#1", [])], "ok", {("r", 1): "ok"})
        o = classify(word, FAM, FAM.run_all(inst, B), True)
        self.assertEqual((o.kind, o.cls), (DIVERGES, MISSING_RUN))
        self.assertEqual({r for r, _ in o.attributions[0].rules}, {"CF-3", "CF-7"})

    def test_other_label_listener_running_is_resolution(self):
        # the engine runs the listener of the label the router did not return: CF-7r (resolution)
        inst = cr_instance(ROUTER, ["s#1", "r#1", "t#1", "f#1"], {("r", 1): "ok"})
        word = cr_word([("kickoff", ["s#1"]), ("s#1", ["r#1"]), ("r#1", ["t#1", "f#1"]), ("t#1", []), ("f#1", [])],
                       "f#1", {("r", 1): "ok"})
        o = classify(word, FAM, FAM.run_all(inst, B), True)
        self.assertEqual(o.kind, DIVERGES_RES)
        self.assertIn("CF-7r", {r for r, _ in o.attributions[0].rules})

    def test_bound_on_events(self):
        loop = flow(["s", "r", "x"], [Edge("s", "r"), Edge("x", "r"), Edge("r", "x", label("again"))], [("r", ANY)],
                    [("r", ("again", "done"))])
        ans = {("r", 1): "again", ("r", 2): "again"}
        inst = cr_instance(loop, ["s#1", "r#1", "x#1", "r#2"], ans)
        run = FAM.run(FAM.readings()[0], inst, Bounds(rounds=4, visits=5))
        self.assertEqual(run.word.end.kind, "bound")
        self.assertEqual(len(run.word.events), 4)


if __name__ == "__main__":
    unittest.main()
