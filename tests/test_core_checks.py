"""Tests of the core checks (enumeration of the full W, isolation, bounds, attribution, replay,
emitter, hooks)."""
import itertools
import tempfile
import os
import random
import socket
import subprocess
import time
import unittest

from orchestra.adapter import InstanceChooser, MissingChoice
from orchestra.classify import (CONFORMS, CRASH, DIVERGES, EARLY_STOP, EXTRA_RUN, MISSING_RUN, ORDER, SPEC_DEFECT,
                                TOOL_ERROR, UNRESOLVED, classify)
from orchestra.emit import emit
from orchestra.enumerate import EnumStats, Space, _raw, _reachable, canonical, enumerate_space, isomorphic, \
    renaming_check
from orchestra.explore import check_run, explore, replay
from orchestra.minimise import key_of, minimise
from orchestra.model import ANY, Bounds, Edge, End, Event, Instance, Occ, Word, Workflow, kw, label, not_kw
from orchestra.report import Scope, Table
from orchestra.runner import CRASH as W_CRASH, OK, TIMEOUT, run_isolated
from orchestra.spec import DOCUMENTED, SILENT, Decision, Rule, SpecFamily, SpecRun

from .fixtures.cr_spec import CRFixture
from .fixtures.gf_spec import GFFixture
from .fixtures.graphs import CR_FLOWS, GF_DOCS, issue_6716
from .fixtures.toy import ToyAdapter
from .helpers import F, cr_instance, cr_word, gf_instance, gf_word

GF = GFFixture()


# --- module-level helpers (workers are started by a forkserver: everything they run must be picklable) --------

def _udp():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.sendto(b"x", ("127.0.0.1", 9))


def _dns():
    socket.getaddrinfo("example.org", 80)


def _spawn():
    subprocess.run(["true"])


def _system():
    os.system("true")


def _unix_ok():
    a, b = socket.socketpair()
    a.send(b"x")
    return b.recv(1)


def _child_survives(path):
    # forks a grandchild that would write a file after 2 s; the worker hangs; the timeout must kill both
    pid = os.fork()
    if pid == 0:
        time.sleep(2)
        open(path, "w").write("alive")
        os._exit(0)
    time.sleep(30)


class SleepyFamily(GFFixture):
    """A family whose interpreter sleeps longer than the timeout."""
    def interpret(self, reading, instance, bounds):
        """Sleeps 30 s, longer than the test's timeout."""
        time.sleep(30)


class Isolation(unittest.TestCase):
    """Network and process creation are blocked in workers, and timeouts kill the worker's process group."""
    def test_blocked_operations(self):
        for fn in (_udp, _dns, _spawn, _system):
            with self.subTest(fn.__name__):
                r = run_isolated(fn, timeout=20)
                self.assertEqual(r.status, W_CRASH)
                self.assertIn("blocked by orchestra", r.error)
        self.assertEqual(run_isolated(_unix_ok, timeout=20).value, b"x")  # local sockets keep working

    def test_timeout_kills_the_process_group(self):
        path = os.path.join(tempfile.gettempdir(), f"orchestra-test-{os.getpid()}")
        r = run_isolated(_child_survives, path, timeout=0.5)
        self.assertEqual(r.status, TIMEOUT)
        time.sleep(3)
        self.assertFalse(os.path.exists(path))

    def test_specification_runs_isolated_with_timeout(self):
        ad = ToyAdapter()
        w = GF_DOCS["ug_sequential"]
        run, _ = next(explore(ad, w, Bounds(), isolate=False))
        c = check_run(ad, SleepyFamily(), w, run, Bounds(), isolate=True, timeout=1)
        self.assertEqual(c.outcome.kind, SPEC_DEFECT)


class FullW(unittest.TestCase):
    """Enumeration of the full W: explicit groups, labels, truth tables, zero-edge workflows, rejections."""
    def test_group_cases(self):
        # an explicit group named after its target keeps its set bit (GF-8 precedence), through canonicalisation
        a = Workflow.make(["a", "b"], [Edge("a", "b", None, "b")])
        u = Workflow.make(["a", "b"], [Edge("a", "b")])
        self.assertNotEqual(a, u)
        self.assertNotEqual(canonical(a)[1], canonical(u)[1])
        self.assertFalse(isomorphic(a, u))
        self.assertEqual(canonical(a)[0].edges[0].group, "n1")  # still explicit, named after its target
        # default self loop next to a user group named like a synthetic name
        b = Workflow.make(["c", "a", "b"], [Edge("c", "c", kw("k")), Edge("a", "c", None, "g0"),
                                            Edge("b", "c", None, "g0"), Edge("a", "b")], [("c", "g0", ANY)])
        cb, _ = canonical(b)
        self.assertTrue(isomorphic(b, cb))
        # mixed default and explicit groups; renaming a node to the name of a group keeps the group explicit
        c = Workflow.make(["x", "y", "z"], [Edge("x", "z"), Edge("y", "z", None, "y")])
        c2 = c.rename({"x": "p", "y": "q", "z": "y"})
        self.assertEqual(len(c2.groups("y")), 2)
        self.assertTrue(isomorphic(c, c2))
        self.assertEqual(canonical(c)[1], canonical(c2)[1])
        # two explicit groups "y" and "y~1" into z; z renamed to y: still two groups, neither the target-named one
        d = Workflow.make(["x", "w", "z"], [Edge("x", "z", None, "y"), Edge("w", "z", None, "y~1")],
                          [("z", "y", ANY)])
        d2 = d.rename({"x": "x", "w": "w", "z": "y"})
        self.assertEqual(len(d2.groups("y")), 2)
        self.assertNotIn("y", d2.groups("y"))
        self.assertTrue(isomorphic(d, d2))
        self.assertEqual(canonical(d)[1], canonical(d2)[1])

    def test_sampled_pairs_with_labels_and_truth_tables(self):
        tt = ("tt", ("c", "d"), frozenset([frozenset(), frozenset({"c", "d"})]))
        space = Space(nodes=3, conds=(None, kw("c"), not_kw("c"), tt, label("go")), max_edges=3,
                      node_rules=("all", ANY), explicit_groups=True, entry="single",
                      label_sets=(("go", "stop"),))
        rnd = random.Random(5)
        ws = []
        for w in _raw(space):
            if _reachable(w) and rnd.random() < 0.002:
                ws.append(w)
            if len(ws) >= 150:
                break
        # add renamed copies so that isomorphic pairs occur
        ws += [w.rename(dict(zip(w.nodes, rnd.sample(list(w.nodes), len(w.nodes))))) for w in ws[:40]]
        encs = [canonical(w)[1] for w in ws]
        pos = 0
        for i, j in itertools.combinations(range(len(ws)), 2):
            same = isomorphic(ws[i], ws[j])
            pos += same
            self.assertEqual(encs[i] == encs[j], same, (ws[i], ws[j]))
        self.assertGreaterEqual(pos, 40)

    def test_zero_edge_workflows_included_and_rejections_by_identity(self):
        st = EnumStats()
        ws = list(enumerate_space(Space(nodes=2), lambda w: "no edges" if not w.edges else None, st))
        self.assertEqual(st.rejected, 1)
        self.assertEqual(st.rejected_ids[0][1], "no edges")
        self.assertEqual(st.rejected_ids[0][0], canonical(Workflow.make(["a", "b"], []))[1])


def _loop():
    return Workflow.make(["a"], [Edge("a", "a", kw("c"))], entry="a")


class BoundsTests(unittest.TestCase):
    """Round, event and visit bounds are enforced on both sides and checked."""
    def test_visit_bound_engine_and_spec(self):
        ad = ToyAdapter()
        b = Bounds(rounds=4, visits=1)
        runs = [r for r, st in explore(ad, _loop(), b, isolate=False)]
        self.assertTrue(all(o.visit <= 1 for r in runs for e in r.word.events for o in e.round))
        looping = [r for r in runs if r.answers[("a", 1)] == F({"c"})][0]
        self.assertEqual(looping.word.end.kind, "bound")
        c = check_run(ad, GF, _loop(), looping, b, isolate=False)
        self.assertEqual(c.outcome.kind, "bound exhausted")

    def test_unenforced_visit_bound_is_a_tool_error(self):
        class Lax(ToyAdapter):
            @staticmethod
            def over_visit_bound(visit, bounds):
                return False
        ad = Lax()
        b = Bounds(rounds=4, visits=1)
        run = [r for r, _ in explore(ad, _loop(), b, isolate=False) if r.answers[("a", 1)] == F({"c"})][0]
        self.assertEqual(check_run(ad, GF, _loop(), run, b, isolate=False).outcome.kind, TOOL_ERROR)

    def test_crewai_event_bound_checked_before(self):
        w = CR_FLOWS["router_sibling"]
        inst = cr_instance(w, ["s#1", "r#1", "p#1", "q#1", "g#1"], {("r", 1): "go"})
        run = CRFixture().run(CRFixture().readings()[0], inst, Bounds(rounds=3))
        self.assertEqual(run.word.end.kind, "bound")
        self.assertEqual(len(run.word.events), 3)
        run = CRFixture().run(CRFixture().readings()[0], inst, Bounds(rounds=50, visits=0))
        self.assertEqual((run.word.end.kind, len(run.word.events)), ("bound", 0))


class Classes(unittest.TestCase):
    """One planted engine behaviour per divergence class."""
    def outcome(self, ad, w, b=Bounds(rounds=8)):
        """The outcomes of every run of the workflow on the adapter."""
        out = []
        for r, st in explore(ad, w, b, isolate=False):
            if r is not None:
                out.append(check_run(ad, GF, w, r, b, isolate=False).outcome)
        return out

    def test_crash(self):
        o = self.outcome(ToyAdapter(crash_on="reviewer"), issue_6716("group"))
        self.assertTrue(any(x.cls == CRASH for x in o), [x.short() for x in o])

    def test_early_stop(self):
        o = self.outcome(ToyAdapter(stop_after=2), GF_DOCS["ug_sequential"].__class__.make(
            ["a", "b", "c"], [Edge("a", "b"), Edge("b", "c")]))
        self.assertEqual({(x.kind, x.cls) for x in o}, {(DIVERGES, EARLY_STOP)})

    def test_extra_run(self):
        w = Workflow.make(["a", "b", "c"], [Edge("a", "b"), Edge("b", "c")])
        o = self.outcome(ToyAdapter(extra="a"), w)
        self.assertTrue(any(x.cls == EXTRA_RUN for x in o), [x.short() for x in o])

    def test_missing_run(self):
        # node-level "any" ignored, but the run goes on elsewhere: a -> b (any, also from c), a -> c -> d
        w = Workflow.make(["a", "b", "c", "d", "e"], [Edge("a", "b"), Edge("e", "b"), Edge("a", "c"),
                                                    Edge("c", "d")], [("b", None, ANY)], entry="a")
        o = self.outcome(ToyAdapter(ignore_node_any=True), w)
        self.assertTrue(any(x.cls == MISSING_RUN for x in o), [x.short() for x in o])

    def test_order_of_rounds(self):
        w = Workflow.make(["a", "b", "c"], [Edge("a", "b"), Edge("b", "c")])
        o = self.outcome(ToyAdapter(swap_rounds=0), w)
        self.assertTrue(all(x.kind in (DIVERGES, UNRESOLVED) for x in o))
        cr = CRFixture()
        wf = CR_FLOWS["router_sibling"]
        ans = {("r", 1): "go"}
        inst = cr_instance(wf, ["s#1", "r#1", "p#1", "q#1", "g#1"], ans)
        word = cr_word([("kickoff", ["s#1"]), ("s#1", ["r#1", "p#1"]), ("r#1", ["g#1"]), ("p#1", ["q#1"]),
                        ("g#1", []), ("q#1", [])], "g#1", ans)
        x = classify(word, cr, cr.run_all(inst, Bounds(rounds=50)), True)
        self.assertEqual(x.cls, ORDER)


class Attribution(unittest.TestCase):
    """The counterfactual test, also jointly over several silent rules."""
    def test_counterfactual_end_includes_cancelled(self):
        class Fam(SpecFamily):
            framework = "t"
            rules = {"E": Rule("E", SILENT, "c", "d"), "D": Rule("D", DOCUMENTED, "c")}
            dimensions = {"d": ("x", "y")}

            def interpret(self, reading, instance, bounds):
                canc = frozenset({("q", 1)}) if reading.get("d") == "y" else frozenset()
                w = Word((Event("kickoff", (Occ("p", 1),)),), End("complete"), canc)
                return SpecRun(w, [{"p": Decision(1, ("D",)), "END": Decision(0, ("D", "E"))}])
        fam = Fam()
        inst = Instance.make("t", Workflow.make(["p"], []), {}, [])
        eng = Word((Event("kickoff", (Occ("p", 1),)),), End("complete"), frozenset({("z", 1)}))
        o = classify(eng, fam, fam.run_all(inst, Bounds()), True)
        self.assertEqual(o.kind, UNRESOLVED)  # E is active: the neighbour's cancelled set differs

    def test_joint_counterfactual(self):
        # the count differs only when both silent choices change: both rules count
        class Fam(SpecFamily):
            framework = "t"
            rules = {"S1": Rule("S1", SILENT, "c", "d1"), "S2": Rule("S2", SILENT, "c", "d2"),
                     "D": Rule("D", DOCUMENTED, "c")}
            dimensions = {"d1": ("a", "b"), "d2": ("a", "b")}

            def interpret(self, reading, instance, bounds):
                n = 2 if (reading.get("d1"), reading.get("d2")) == ("b", "b") else 1
                w = Word((Event("kickoff", (Occ("p", 1),) * 1), Event(("step", 0), tuple(
                    Occ("q", i + 1) for i in range(n)))), End("complete"))
                return SpecRun(w, [{"p": Decision(1, ("D",))}, {"q": Decision(n, ("D", "S1", "S2"))},
                                   {"END": Decision(0, ("D",))}])
        fam = Fam()
        inst = Instance.make("t", Workflow.make(["p", "q"], [Edge("p", "q")]), {}, [])
        eng = Word((Event("kickoff", (Occ("p", 1),)), Event(("step", 0), (Occ("q", 1),) * 0 + (
            Occ("q", 1), Occ("q", 2), Occ("q", 3)))), End("complete"))
        o = classify(eng, fam, fam.run_all(inst, Bounds()), False)
        self.assertEqual(o.kind, UNRESOLVED)
        a = [x for x in o.attributions if x.reading == "R(a, a)"][0]
        self.assertEqual({r for r, _ in a.rules}, {"D", "S1", "S2"})


class Replay(unittest.TestCase):
    """Strict replay, nondeterminism detection and the minimiser's key."""
    def test_missing_choice_is_a_tool_error(self):
        ad = ToyAdapter()
        w = issue_6716("group")
        run, _ = next(explore(ad, w, Bounds(rounds=8), isolate=False))
        inst = run.instance("1", w)
        short = Instance.make("1", w, dict(inst.answers[:2]), inst.order[:2])
        c = replay(ad, GF, short, Bounds(rounds=8), isolate=True)
        self.assertEqual(c.outcome.kind, TOOL_ERROR)
        self.assertIn("missing choice", c.outcome.detail)
        c = replay(ad, GF, short, Bounds(rounds=8), isolate=True, strict=False)
        self.assertGreater(c.defaulted, 0)
        c = replay(ad, GF, inst, Bounds(rounds=8), isolate=True)
        self.assertEqual((c.defaulted, c.word), (0, run.word))

    def test_nondeterministic_engine_detected(self):
        res = list(explore(Flaky(), Workflow.make(["s", "a", "b"], [Edge("s", "a"), Edge("s", "b")]),
                           Bounds(), isolate=False))
        self.assertTrue(res[-1][1].startswith("tool error: nondeterministic"), res[-1][1])

    def test_minimiser_key_keeps_the_predicate(self):
        ad = ToyAdapter(ignore_node_any=True)
        b = Bounds(rounds=8)
        base = issue_6716("any")
        w = Workflow.make(list(base.nodes) + ["extra"], list(base.edges) + [Edge("summary", "extra")],
                          base.rules, base.entry)
        found = next(c for r, _ in explore(ad, w, b, isolate=False)
                     for c in [check_run(ad, GF, w, r, b, isolate=False)] if c.outcome.kind.startswith("diverges"))
        m = minimise(ad, GF, found, b, isolate=True)
        self.assertEqual(key_of(m.checked.outcome), key_of(found.outcome))
        self.assertTrue(m.replay_ok)


class Flaky(ToyAdapter):
    """A toy adapter whose alphabet changes between calls (a nondeterministic engine)."""
    calls = 0

    def alphabet(self, w, node):
        """Two answers on odd calls, one on even calls."""
        Flaky.calls += 1
        return [F(), F({"x"})] if Flaky.calls % 2 else [F()]


class Hooks(unittest.TestCase):
    """Renaming check, coverage, reading states and the O-drop diagnostic."""
    def test_renaming_check(self):
        ad = ToyAdapter()
        from orchestra.adapter import PrefixChooser

        def run(w):
            return ad.run(w, PrefixChooser([]), Bounds(rounds=8))
        self.assertEqual(renaming_check(GF_DOCS["ug_loop_summary"], lambda w: run(w).word), [])

        class ByName(ToyAdapter):
            def run(self, w, chooser, bounds):  # drops the lexicographically smallest node: name-dependent
                r = super().run(w, chooser, bounds)
                small = min(w.nodes)
                evs = tuple(Event(e.cause, tuple(o for o in e.round if o.node != small)) for e in r.word.events)
                return type(r)(Word(evs, r.word.end), r.answers, r.order)
        bn = ByName()
        bad = renaming_check(GF_DOCS["ug_loop_summary"],
                             lambda w: bn.run(w, PrefixChooser([]), Bounds(rounds=8)).word, perms=6)
        self.assertTrue(bad)

    def test_coverage_diagnostics_and_states(self):
        ad = ToyAdapter()
        w = issue_6716("group")
        b = Bounds(rounds=8)
        t = Table(Scope("toy", "1", "B=8", "6716 group", "truth vectors", [str(r) for r in GF.readings()]))
        for r, _ in explore(ad, w, b, isolate=False):
            t.add_checked("6716g", check_run(ad, GF, w, r, b, isolate=False))
        self.assertIn("rules fired", t.markdown())
        self.assertIn("o_drop", t.diagnostics)
        self.assertIsNone(SpecRun(Word((), End("complete")), []).state_at(0))
        self.assertEqual(SpecRun(Word((), End("complete")), [], states=["s0"]).state_at(0), "s0")

    def test_o_drop(self):
        from orchestra.diagnostics import o_drop
        w = issue_6716()
        word = gf_word([["generator"]], {})
        self.assertEqual(o_drop(w, word), 1)  # generator -> web_surfer taken, web_surfer never runs


class Emitter(unittest.TestCase):
    """The CrewAI template on a cycle."""
    def test_crewai_cycle_and_order_independent(self):
        w = Workflow.make(["x", "r", "s"], [Edge("s", "r"), Edge("x", "r"), Edge("r", "x", label("again"))],
                          [("r", None, ANY)], labels=[("r", ("again", "done"))])
        ans = {("r", 1): "again", ("r", 2): "done"}
        inst = cr_instance(w, ["s#1", "r#1", "x#1", "r#2"], ans)
        word = cr_word([("kickoff", ["s#1"]), ("s#1", ["r#1"]), ("r#1", ["x#1"]), ("x#1", ["r#2"]), ("r#2", [])],
                       "done", ans)
        src, _ = emit("crewai", "loop", "conforms", inst, word, 50, order_insensitive=True)
        compile(src, "<emitted>", "exec")
        self.assertIn("@listen('again')", src)
        self.assertIn("@router(or_('s', 'x'), emit=['again', 'done'])", src)
        self.assertIn("('r#1', 'x'): 1", src)  # x's round keyed by its cause, the router occurrence


if __name__ == "__main__":
    unittest.main()


def _c1(variant):
    """The precedence cases of the GraphFlow fix C1 on A -> B -> C, B -> D, C -> D."""
    e = {"default": (None, None, []), "any": (None, None, [("D", None, ANY)]),
         "join": ("join", "join", [("D", None, ANY)]), "named": ("D", "D", [("D", None, ANY)]),
         "mixed": (None, "D", [("D", None, ANY)])}[variant]
    g_bd, g_cd, rules = e
    return Workflow.make(["A", "B", "C", "D"], [Edge("A", "B"), Edge("B", "C"), Edge("B", "D", None, g_bd),
                                                Edge("C", "D", None, g_cd)], rules)


class Precedence(unittest.TestCase):
    """GF-8 precedence of explicit groups over the node activation."""
    def spec_word(self, w):
        """The word of the first reading on a fixed instance of w."""
        rounds = [["A"], ["B"], ["C", "D"], ["D"]]
        inst = gf_instance(w, rounds, {})
        r = GF.run(GF.readings()[0], inst, Bounds(rounds=8))  # resolutions are shared by all readings
        return [[o.node for o in rr] for rr in r.word.rounds()]

    def test_c1_cases(self):
        self.assertEqual(self.spec_word(_c1("default")), [["A"], ["B"], ["C"], ["D"]])          # D once
        self.assertEqual(self.spec_word(_c1("any")), [["A"], ["B"], ["C", "D"], ["D"]])        # D twice
        self.assertEqual(self.spec_word(_c1("join")), [["A"], ["B"], ["C"], ["D"]])            # explicit: once
        self.assertEqual(self.spec_word(_c1("named")), [["A"], ["B"], ["C"], ["D"]])           # explicit "D": once
        # a default edge and an explicit group "D" into D: one group (GF-5), explicit precedence: once, after C
        self.assertEqual(self.spec_word(_c1("mixed")), [["A"], ["B"], ["C"], ["D"]])

    def test_c1_cases_distinct_and_emitted(self):
        encs = {canonical(_c1(v))[1] for v in ("default", "any", "join", "named", "mixed")}
        self.assertEqual(len(encs), 5)
        ad = ToyAdapter()
        w = canonical(_c1("named"))[0]
        run, _ = next(explore(ad, w, Bounds(rounds=8), isolate=False))
        src, _ = emit("graphflow", "c1_named", "", run.instance("1", w), run.word, 8, True)
        compile(src, "<emitted>", "exec")
        self.assertIn('activation="any"', src)
        self.assertEqual(src.count("activation_group="), 2)

    def test_toy_engine_follows_precedence(self):
        ad = ToyAdapter()
        run, _ = next(explore(ad, _c1("mixed"), Bounds(rounds=8), isolate=False))
        self.assertEqual([[o.node for o in r] for r in run.word.rounds()], [["A"], ["B"], ["C"], ["D"]])


class VisitMultiplicity(unittest.TestCase):
    """The visit bound with several occurrences of a node in one round."""
    def test_two_groups_at_v1(self):
        # two satisfied groups into t: M-per-group would emit [t#1, t#2]; at V=1 the reading cuts before the round
        w = Workflow.make(["a", "b", "t"], [Edge("a", "t", None, "x"), Edge("b", "t", None, "y")])
        inst = gf_instance(w, [["a", "b"], ["t", "t"]], {})
        per_group = [r for r in GF.readings() if r.get("mult") == "M-per-group"][0]
        run = GF.run(per_group, inst, Bounds(rounds=8, visits=1))
        self.assertEqual(([[o.node for o in r] for r in run.word.rounds()], run.word.end.kind), ([["a", "b"]], "bound"))
        run = GF.run(per_group, inst, Bounds(rounds=8, visits=2))
        self.assertEqual([[o.node for o in r] for r in run.word.rounds()], [["a", "b"], ["t", "t"]])

    def test_spec_side_bound_validated(self):
        class Unbounded(GFFixture):
            def interpret(self, reading, instance, bounds):
                return GFFixture.interpret(self, reading, instance, Bounds(rounds=bounds.rounds))
        ad = ToyAdapter()
        w = Workflow.make(["a", "b", "t"], [Edge("a", "t", None, "x"), Edge("b", "t", None, "y")])
        run, _ = next(explore(ad, w, Bounds(rounds=8, visits=1), isolate=False))
        c = check_run(ad, UnboundedFamily(), w, run, Bounds(rounds=8, visits=1), isolate=False)
        self.assertEqual(c.outcome.kind, SPEC_DEFECT)
        self.assertIn("did not enforce the bound", c.outcome.detail)


class UnboundedFamily(GFFixture):
    """A family that ignores the visit bound, so that the check of the specification side fires."""
    def interpret(self, reading, instance, bounds):
        """Interprets with the visit bound dropped."""
        return GFFixture.interpret(self, reading, instance, Bounds(rounds=bounds.rounds))


class EarlierRounds(unittest.TestCase):
    """A neighbour reading that differs before round k cannot show a silent rule idle."""
    def test_neighbour_differing_earlier_keeps_the_silent_rule(self):
        # reading x: [p] [q]; reading y: [p, z] [q]. Engine: [p] [q, q]. R* = {x} (first difference at round 1).
        # y computes the same count of q in round 1 but already differs in round 0: it cannot show S idle.
        class Fam(SpecFamily):
            framework = "t"
            rules = {"S": Rule("S", SILENT, "c", "d"), "D": Rule("D", DOCUMENTED, "c")}
            dimensions = {"d": ("x", "y")}

            def interpret(self, reading, instance, bounds):
                r0 = (Occ("p", 1),) + ((Occ("z", 1),) if reading.get("d") == "y" else ())
                w = Word((Event("kickoff", r0), Event(("step", 0), (Occ("q", 1),))), End("complete"))
                return SpecRun(w, [{"p": Decision(1, ("D",)), "z": Decision(len(r0) - 1, ("D", "S"))},
                                   {"q": Decision(1, ("D", "S"))}, {"END": Decision(0, ("D",))}])
        fam = Fam()
        inst = Instance.make("t", Workflow.make(["p", "q", "z"], [Edge("p", "q")]), {}, [])
        eng = Word((Event("kickoff", (Occ("p", 1),)), Event(("step", 0), (Occ("q", 1), Occ("q", 2)))),
                   End("complete"))
        o = classify(eng, fam, fam.run_all(inst, Bounds()), False)
        self.assertEqual(o.kind, UNRESOLVED)
        self.assertEqual([a.reading for a in o.attributions], ["R(x)"])
        self.assertIn(("S", "silent"), o.attributions[0].rules)


def _hash_and_seed():
    return hash("orchestra"), os.environ.get("PYTHONHASHSEED")


class Seed(unittest.TestCase):
    """Workers run with the fixed hash seed."""
    def test_workers_use_the_fixed_hash_seed(self):
        a = run_isolated(_hash_and_seed).value
        b = run_isolated(_hash_and_seed).value
        self.assertEqual(a, b)
        self.assertEqual(a[1], "0")
        self.assertIn("PYTHONHASHSEED=0", "\n".join(Scope("t", "1", "B", "s", "a", []).lines()))


class EmitterCause(unittest.TestCase):
    """The CrewAI template keys rounds by their cause."""
    def test_repeated_labels_and_start_router(self):
        # start router s (labels go/stop) and router r on x: both emit "go"; listener y on "go" runs twice,
        # once per emitting occurrence: two rounds, not one merged multiset
        w = Workflow.make(["s", "x", "y"], [Edge("s", "x", label("go")), Edge("s", "y", label("go")),
                                             Edge("x", "y", None)], [("y", None, ANY)],
                          labels=[("s", ("go", "stop"))])
        ans = {("s", 1): "go"}
        inst = cr_instance(w, ["s#1", "x#1", "y#1", "y#2"], ans)
        word = cr_word([("kickoff", ["s#1"]), ("s#1", ["x#1", "y#1"]), ("x#1", ["y#2"]), ("y#1", []), ("y#2", [])],
                       "y#2", ans)
        src, _ = emit("crewai", "rr", "", inst, word, 50, True)
        compile(src, "<emitted>", "exec")
        self.assertIn("@start()\n        @router(emit=['go', 'stop'])", src)
        self.assertIn("('s#1', 'y'): 1", src)
        self.assertIn("('x#1', 'y'): 1", src)
