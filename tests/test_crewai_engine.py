"""The CrewAI Flow adapter on the installed engine (skipped when crewai is not installed)."""
import importlib.util
import os
import tempfile
import unittest

from orchestra.adapter import PrefixChooser
from orchestra.model import Bounds, DEFAULT, Edge, Workflow, label

HAVE_CREWAI = importlib.util.find_spec("crewai") is not None


@unittest.skipUnless(HAVE_CREWAI, "crewai is not installed")
class CrewAIEngine(unittest.TestCase):
    def setUp(self):
        # the engine writes a key file under HOME on first use; keep it out of the user's home
        self._home = os.environ.get("HOME")
        os.environ["HOME"] = tempfile.mkdtemp()

    def tearDown(self):
        if self._home is not None:
            os.environ["HOME"] = self._home

    def test_router_returned_label_only(self):
        from orchestra.frameworks.crewai import CrewAIAdapter
        w = Workflow.make(["s", "r", "t", "f"], [Edge("s", "r"), Edge("r", "t", label("ok")),
                                                 Edge("r", "f", label("ko"))], [], (), [("r", ("ok", "ko"))])
        run = CrewAIAdapter().run(w, PrefixChooser([]), Bounds(rounds=10, visits=2))
        self.assertEqual(str(run.word), "[s#1] [r#1] [t#1] [] complete:'t#1'")

    def test_or_listener_runs_once(self):
        # documentation: once per emission (CF-4); the engine runs the or_ listener once
        from orchestra.frameworks.crewai import CrewAIAdapter
        w = Workflow.make(["a", "b", "c"], [Edge("a", "c"), Edge("b", "c")], [("c", DEFAULT, "any")])
        run = CrewAIAdapter().run(w, PrefixChooser([]), Bounds(rounds=10, visits=2))
        self.assertEqual(sum(1 for e in run.word.events for o in e.round if o.node == "c"), 1)


    def test_event_bound_cuts_before_release(self):
        # B = 1: the kickoff is the only event; the start is not released (its completion would be event 2)
        from orchestra.frameworks.crewai import CrewAIAdapter
        w = Workflow.make(["s", "a"], [Edge("s", "a")])
        run = CrewAIAdapter().run(w, PrefixChooser([]), Bounds(rounds=1, visits=2))
        self.assertEqual((str(run.word), run.order), ("[s#1] bound", []))


if __name__ == "__main__":
    unittest.main()
