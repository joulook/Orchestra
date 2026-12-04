"""Minimal instances of Agent Framework outcome classes: find, minimise, replay through the adapter on the engine and
emit a regression test that forces the instance's completion order.

    python minimal_cases.py <cases: file.json> <out dir> <B> <V>

The JSON file lists [name, space, workflow id, outcome kind, class] (from the campaign tables), optionally followed by
"as found" (no minimisation). The expected word of the test is the word of the first reading that allows the engine's
word for an instance that conforms or is interpretation-sensitive (a regression test of the engine's behaviour), and
the word of the first reading of R* otherwise. Writes <out>/<case>.pkl (the minimal instance), emitted_<case>.txt
(report, disposition) and
test_emitted_<case>.py."""
import json
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    """Finds, minimises, replays and emits each case."""
    from orchestra import runner
    runner.configure(hash_seed="0", preload=["orchestra.frameworks.agent_framework", "agent_framework"])
    from orchestra.emit import emit
    from orchestra.explore import check_run, explore, replay
    from orchestra.frameworks.agent_framework import AgentFrameworkAdapter
    from orchestra.frameworks.agent_framework_spec import AgentFrameworkSpec
    from orchestra.minimise import Minimal, minimise
    from orchestra.model import Bounds
    from orchestra.report import instance_report
    from run import items_of
    src, out, B, V = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    cases = json.load(open(src))
    ad, fam, b = AgentFrameworkAdapter(), AgentFrameworkSpec(), Bounds(rounds=B, visits=V)
    os.makedirs(out, exist_ok=True)
    spaces = {}
    for name, space, wid, kind, cls, *opts in cases:
        if space not in spaces:
            spaces[space] = {i: w for i, w, _ in items_of(space)}
        w = spaces[space][wid]
        hit = None
        for run, st in explore(ad, w, b, family=fam):
            if run is None:
                continue
            c = check_run(ad, fam, w, run, b)
            if c.outcome.kind == kind and (c.outcome.cls or "") == cls:
                hit = c
                break
        if hit is None:
            print(name, "not found")
            continue
        if "as found" in opts:
            m = Minimal(hit.instance, hit, ["none (taken as found)"], hit.outcome.short(), True)
        else:
            m = minimise(ad, fam, hit, b)
        again = replay(ad, fam, m.instance, b)  # a fresh worker, strict
        o = m.checked.outcome
        if o.kind == "interpretation-sensitive":
            rname = o.allowed[0]
            why = (f"{o.short()}: the engine's word is allowed by {', '.join(o.allowed)} only; the test pins it "
                   f"(silent rule AF-4s: {fam.rules['AF-4s'].citation})")
        elif not o.attributions:
            rname = o.allowed[0]
            why = f"{o.short()}: every reading allows the engine's word; the test pins it"
        else:
            att = o.attributions[0]
            rname = att.reading
            why = (f"{o.short()} under {att.reading}: {att.violation}; deciding rules "
                   f"{', '.join(r for r, _ in att.rules)}. "
                   + "; ".join(f"{r}: {fam.rules[r].citation}" for r, _ in att.rules))
        rd = next(r for r in fam.readings() if str(r) == rname)
        expected = fam.run(rd, m.instance, b).word
        test, disp = emit("agent_framework", name, why.replace('"""', "'"), m.instance, expected, b.rounds, True)
        with open(os.path.join(out, f"test_emitted_{name}.py"), "w") as f:
            f.write(test)
        with open(os.path.join(out, f"{name}.pkl"), "wb") as f:
            pickle.dump({"instance": m.instance, "B": B, "V": V, "space": space, "id": wid}, f)
        with open(os.path.join(out, f"emitted_{name}.txt"), "w") as f:
            f.write(f"case {name}: {space} {wid}; B={B} V={V}\nminimisation steps: {m.steps}\n"
                    f"replay (fresh worker, strict): {again.outcome.short()}, word {again.word}, equal to the found "
                    f"word: {again.word == m.checked.word}\nexpected word ({rname}): {expected}\n"
                    f"disposition: {disp}\n{instance_report(m.checked, fam)}\n")
        print(name, o.short(), "steps", len(m.steps), "replay", again.outcome.short(), again.word == m.checked.word,
              "|", disp)


if __name__ == "__main__":
    main()
