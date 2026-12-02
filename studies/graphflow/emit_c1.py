"""Finds, minimises and emits the regression test for a GF-8 divergence (node activation ignored) on the installed
engine; the expected word is the reading's. Run with the venv of the engine under test:

    python emit_c1.py <version tag> <out dir>"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from orchestra import runner
from orchestra.emit import emit
from orchestra.explore import check_run, explore, replay
from orchestra.frameworks.graphflow import GraphFlowAdapter
from orchestra.frameworks.graphflow_spec import GraphFlowSpec
from orchestra.minimise import minimise
from orchestra.model import ANY, DEFAULT, Bounds, Edge, Instance, Workflow, kw, not_kw
from orchestra.report import instance_report

CASES = {
    # 6716 with the remedy of #6643 (activation="any" on the re-entered node)
    "issue6716_any": Workflow.make(["generator", "web_surfer", "reviewer", "summary"],
                                   [Edge("generator", "web_surfer"), Edge("web_surfer", "reviewer"),
                                    Edge("reviewer", "summary", kw("APPROVE")),
                                    Edge("reviewer", "web_surfer", not_kw("APPROVE"))],
                                   [("web_surfer", DEFAULT, ANY)], entry="generator"),
}

if __name__ == "__main__":
    tag, out = sys.argv[1], sys.argv[2]
    runner.configure(hash_seed="0", preload=["orchestra", "autogen_agentchat.teams"])
    ad, fam, b = GraphFlowAdapter(tag), GraphFlowSpec(), Bounds(rounds=6)
    for name, w in CASES.items():
        found = None
        for run, st in explore(ad, w, b, family=fam):
            if run is None:
                continue
            c = check_run(ad, fam, w, run, b)
            if c.outcome.kind.startswith("diverges"):
                found = c
                break
        if found is None:
            print(name, "no divergence on", tag)
            continue
        m = minimise(ad, fam, found, b)
        again = replay(ad, fam, m.instance, b)
        reading = m.checked.outcome.attributions[0].reading
        rd = next(rr for rr in fam.readings() if str(rr) == reading)
        # the reading runs past the engine's word: extend the instance with the first alphabet answer for every
        # occurrence it reaches that the engine never ran, until its word is complete or bounded
        inst = m.instance
        for _ in range(50):
            sr = fam.run(rd, inst, b)
            if sr.word.end.kind != "undefined":
                break
            ans = dict(inst.answers)
            order = list(inst.order)
            for e in sr.word.events:
                for o in e.round:
                    if o.key not in ans:
                        ans[o.key] = ad.alphabet(inst.workflow, o.node)[0]
                        order.append(o.key)
            inst = Instance.make(inst.version, inst.workflow, ans, order)
        spec_word = sr.word
        att = m.checked.outcome.attributions[0]
        doc = (f"{m.checked.outcome.short()} under {reading}: {att.violation}; deciding rules "
               f"{', '.join(r for r, _ in att.rules)}. "
               + "; ".join(f"{r}: {fam.rules[r].citation}" for r, s in att.rules if s != 'documented'))
        src, disp = emit("graphflow", name, doc.replace('"""', "'"), inst, spec_word, b.rounds, True)
        with open(os.path.join(out, f"test_emitted_{name}.py"), "w") as f:
            f.write(src)
        with open(os.path.join(out, f"emitted_{name}.txt"), "w") as f:
            f.write(f"engine {tag}\nminimisation steps: {m.steps}\nreplay_ok: {m.replay_ok}\n"
                    f"{instance_report(m.checked, fam)}\nexpected (reading) word: {spec_word}\n")
        print(name, m.checked.outcome.short(), "replay_ok", m.replay_ok, "steps", m.steps)
