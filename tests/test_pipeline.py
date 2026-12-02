"""Runner, exploration, minimiser, reports and emitter on the toy adapter (pure Python engine)."""
import socket
import time
import unittest

from orchestra.classify import CONFORMS, DIVERGES_RES, TOOL_ERROR
from orchestra.emit import emit
from orchestra.explore import check_run, explore, replay
from orchestra.minimise import minimise
from orchestra.model import ANY, Bounds, Edge, Workflow, kw, not_kw
from orchestra.report import Scope, Table, instance_report
from orchestra.runner import CRASH, OK, TIMEOUT, run_isolated

from .fixtures.gf_spec import GFFixture
from .fixtures.graphs import CR_FLOWS, issue_6716
from .fixtures.toy import ToyAdapter
from .helpers import cr_instance, cr_word

GF = GFFixture()


def _sleep(s):
    time.sleep(s)
    return "late"


def _connect():
    socket.create_connection(("127.0.0.1", 9))


def _raise():
    raise ValueError("boom")


class Runner(unittest.TestCase):
    """Worker results: ok, timeout, crash, blocked sockets."""
    def test_ok_timeout_crash_sockets(self):
        self.assertEqual(run_isolated(sum, [1, 2]).value, 3)
        self.assertEqual(run_isolated(_sleep, 5, timeout=0.5).status, TIMEOUT)
        r = run_isolated(_raise)
        self.assertEqual(r.status, CRASH)
        self.assertIn("boom", r.error)
        r = run_isolated(_connect)
        self.assertEqual(r.status, CRASH)
        self.assertIn("blocked by orchestra", r.error)


class Pipeline(unittest.TestCase):
    """Exploration, minimisation, replay and reports on the toy engine."""
    def test_explore_conforming_engine(self):
        ad = ToyAdapter()
        w = issue_6716("group")
        runs = list(explore(ad, w, Bounds(rounds=8), isolate=True))
        self.assertTrue(all(st == OK for _, st in runs))
        outcomes = {check_run(ad, GF, w, r, Bounds(rounds=8)).outcome.kind for r, _ in runs}
        # the toy engine implements C-node/M-once/G-own: every instance is allowed by at least that reading
        self.assertTrue(outcomes <= {CONFORMS, "interpretation-sensitive", "bound exhausted"}, outcomes)

    def test_planted_bug_minimised_and_replayed(self):
        ad = ToyAdapter(ignore_node_any=True)
        b = Bounds(rounds=8)
        # 6716 "any" plus an extra node hanging off the summary: the minimiser should drop it
        base = issue_6716("any")
        w = Workflow.make(list(base.nodes) + ["extra"], list(base.edges) + [Edge("summary", "extra")],
                          base.rules, base.entry)
        found = None
        for r, st in explore(ad, w, b, isolate=False):
            c = check_run(ad, GF, w, r, b)
            if c.outcome.kind == DIVERGES_RES:
                found = c
                break
        self.assertIsNotNone(found)
        m = minimise(ad, GF, found, b, isolate=True)
        self.assertTrue(m.replay_ok)
        self.assertLess(len(m.instance.workflow.nodes), len(w.nodes))
        self.assertEqual(m.checked.outcome.kind, DIVERGES_RES)
        rep = instance_report(m.checked, GF)
        self.assertIn("GF-8", rep)

    def test_forcing_failure_is_tool_error(self):
        ad = ToyAdapter(scramble=True)
        w = Workflow.make(["s", "a", "b"], [Edge("s", "a"), Edge("s", "b")])
        kinds = {check_run(ad, GF, w, r, Bounds()).outcome.kind for r, _ in explore(ad, w, Bounds(), isolate=False)}
        self.assertIn(TOOL_ERROR, kinds)

    def test_engine_crash_reported(self):
        # engine exceptions come back as the end state "crash" (adapter contract), not as worker failures
        ad = ToyAdapter(crash_on="reviewer")
        res = list(explore(ad, issue_6716("group"), Bounds(), isolate=True))
        self.assertTrue(all(st == OK for _, st in res))
        self.assertTrue(all(r.word.end.kind == "crash" for r, _ in res))

    def test_table_scope_lines(self):
        ad = ToyAdapter()
        w = issue_6716("group")
        b = Bounds(rounds=8)
        t = Table(Scope(ad.framework, ad.version, "B=8", "issue 6716 group", "truth vectors",
                        [str(r) for r in GF.readings()], ad.restrictions))
        for r, _ in explore(ad, w, b, isolate=False):
            t.add("6716g", check_run(ad, GF, w, r, b).outcome)
        md = t.markdown()
        self.assertIn("W: synchronous steps", md)
        self.assertIn("readings (16)", md)
        self.assertIn("per workflow", md)
        self.assertIn("framework\tversion", t.tsv())


class Emitter(unittest.TestCase):
    """Both emitter templates produce code that compiles."""
    def test_graphflow_template_compiles(self):
        ad = ToyAdapter()
        w = issue_6716("group")
        r, _ = next(explore(ad, w, Bounds(rounds=8), isolate=False))
        inst = r.instance("0.7.5", w)
        src, disp = emit("graphflow", "6716_group", "conforms", inst, r.word, 8, order_insensitive=True)
        self.assertEqual(disp, "emitted")
        compile(src, "<emitted>", "exec")
        self.assertIn('activation_group="loop"', src)
        none, disp = emit("graphflow", "x", "", inst, r.word, 8, order_insensitive=False)
        self.assertIsNone(none)
        self.assertIn("not emitted", disp)

    def test_crewai_template_compiles(self):
        ans = {("r", 1): "go"}
        inst = cr_instance(CR_FLOWS["router_sibling"], ["s#1", "r#1", "p#1", "q#1", "g#1"], ans)
        word = cr_word([("kickoff", ["s#1"]), ("s#1", ["r#1", "p#1"]), ("r#1", ["g#1"]), ("p#1", ["q#1"]),
                        ("q#1", []), ("g#1", [])], "g#1", ans)
        src, disp = emit("crewai", "router_sibling", "conforms", inst, word, 50, order_insensitive=True)
        compile(src, "<emitted>", "exec")
        self.assertIn("@router('s', emit=['go', 'stop'])", src)
        self.assertIn("@listen('go')", src)


if __name__ == "__main__":
    unittest.main()
