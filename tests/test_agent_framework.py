"""S_AgentFramework on instances without the engine, and the Agent Framework adapter on the installed engine (the
engine tests are skipped when agent_framework is not installed)."""
import importlib.util
import unittest

from orchestra.adapter import InstanceChooser, PrefixChooser
from orchestra.classify import CONFORMS, SENSITIVE, classify
from orchestra.frameworks.agent_framework_spec import AgentFrameworkSpec
from orchestra.model import ALL, ANY, DEFAULT, Bounds, Edge, Instance, Workflow, label

HAVE_AF = importlib.util.find_spec("agent_framework") is not None
FAM = AgentFrameworkSpec()
B = Bounds(rounds=6, visits=2)


def fan(dst, srcs):
    return [Edge(s, dst, None, "f") for s in srcs]


# z completes before a's two occurrences in superstep 2, so b's message reaches the fan-in first
DOUBLE = Workflow.make(["s", "x", "y", "z", "a", "b", "t"],
                       [Edge("s", "x"), Edge("s", "y"), Edge("s", "z"), Edge("x", "a"), Edge("y", "a"),
                        Edge("z", "b")] + fan("t", ["a", "b"]),
                       [("a", DEFAULT, ANY), ("t", "f", ALL)], ["s"])
SWITCH = Workflow.make(["r", "a", "b", "t"], [Edge("r", "a", label("A")), Edge("r", "b", label("B"))]
                       + fan("t", ["a", "b"]), [("t", "f", ALL)], ["r"], [("r", ("A", "B"))])


def inst(w, order, answers=None):
    keys = [tuple(k.split("#")) for k in order]
    keys = [(n, int(v)) for n, v in keys]
    ans = {k: None for k in keys}
    ans.update(answers or {})
    return Instance.make("1.26.0", w, ans, keys)


class AgentFrameworkSpecTests(unittest.TestCase):
    def test_family(self):
        FAM.check()
        self.assertEqual([str(r) for r in FAM.readings()], ["R(F-eager)", "R(F-batch)"])

    def test_eager_and_batch_differ_when_the_other_source_comes_first(self):
        i = inst(DOUBLE, ["s#1", "x#1", "y#1", "z#1", "b#1", "a#1", "a#2", "t#1"])
        runs = {str(r): sr.word for r, sr in FAM.run_all(i, B).items()}
        self.assertEqual(runs["R(F-eager)"].end.value, (("t", ("a",)),))
        self.assertIsNone(runs["R(F-batch)"].end.value)
        self.assertEqual(runs["R(F-batch)"].events[-1].cause[2], (("t", ("a", "a", "b")),))

    def test_switch_leaves_a_stranded_message(self):
        i = inst(SWITCH, ["r#1", "a#1"], {("r", 1): "A"})
        for sr in FAM.run_all(i, B).values():
            self.assertEqual((str(sr.word), sr.word.end.value),
                             ("[r#1] [a#1] complete:(('t', ('a',)),)", (("t", ("a",)),)))


@unittest.skipUnless(HAVE_AF, "agent_framework is not installed")
class AgentFrameworkEngineTests(unittest.TestCase):
    def test_validity(self):
        from orchestra.frameworks.agent_framework import AgentFrameworkAdapter
        ad = AgentFrameworkAdapter()
        self.assertIsNone(ad.validity(DOUBLE))
        two_entries = Workflow.make(["a", "b", "t"], [Edge("a", "t"), Edge("b", "t")], [("t", DEFAULT, ANY)])
        self.assertTrue(ad.validity(two_entries).startswith("AF1"))
        cond_fan = Workflow.make(["r", "a", "t"], [Edge("r", "a", label("A")), Edge("r", "t", label("A"), "f"),
                                                   Edge("a", "t", None, "f")], [], ["r"], [("r", ("A", "B"))])
        self.assertTrue(ad.validity(cond_fan).startswith("AF4"))

    def test_engine_is_eager(self):
        from orchestra.frameworks.agent_framework import AgentFrameworkAdapter
        i = inst(DOUBLE, ["s#1", "x#1", "y#1", "z#1", "b#1", "a#1", "a#2", "t#1"])
        run = AgentFrameworkAdapter().run(DOUBLE, InstanceChooser(i), B)
        o = classify(run.word, FAM, FAM.run_all(run.instance("1.26.0", DOUBLE), B), True)
        self.assertEqual((o.kind, o.allowed), (SENSITIVE, ("R(F-eager)",)))
        self.assertEqual(run.word.end.value, (("t", ("a",)),))

    def test_switch_on_engine(self):
        from orchestra.frameworks.agent_framework import AgentFrameworkAdapter
        run = AgentFrameworkAdapter().run(SWITCH, PrefixChooser([]), B)
        o = classify(run.word, FAM, FAM.run_all(run.instance("1.26.0", SWITCH), B), True)
        self.assertEqual((str(run.word), o.kind), ("[r#1] [a#1] complete:(('t', ('a',)),)", CONFORMS))

    def test_superstep_bound(self):
        from orchestra.frameworks.agent_framework import AgentFrameworkAdapter
        loop = Workflow.make(["r"], [Edge("r", "r", label("again"))], [], ["r"], [("r", ("again", "done"))])
        run = AgentFrameworkAdapter().run(loop, PrefixChooser([]), Bounds(rounds=6, visits=None))
        self.assertEqual((len(run.word.events), run.word.end.kind), (6, "bound"))


if __name__ == "__main__":
    unittest.main()
