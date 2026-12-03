"""Minimal instances of CrewAI divergence classes: find, minimise, replay through the adapter on the engine, decide
whether the expected word is the same for every linearisation of the same answers, and emit a regression test if so.

    python minimal_cases.py <cases: docs | file.json> <out dir> <B> <V>

docs: the documentation-example cases below. A JSON file: a list of [name, space, workflow id, outcome kind, class]
(from the campaign tables), optionally followed by "as found" (no minimisation). Writes <out>/<case>.pkl (the minimal instance), emitted_<case>.txt (report, disposition)
and, when emitted, test_emitted_<case>.py. If the expected word depends on the linearisation but the expected
number of runs per method does not, the test checks those counts only."""
import json
import os
from collections import Counter
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

DOC_CASES = [
    ["or_once_per_emission", "docs", "fl_or", "diverges", "missing run"],
    ["cancelled_plain_listener", "docs", "fanout_or", "diverges", "early stop"],
    # kept as found (no minimisation), so that the plain listener p on the same label stays as a control
    ["router_listener_last_router_only", "docs", "two_routers_router_listener", "diverges", "missing run", "as found"],
]


def complete_expectation(fam, ad, reading, inst, b):
    """The reading's word with the instance extended past the engine: every occurrence the reading starts that the
    instance does not define gets the first declared label (a router) and completes after the instance's own
    completions, in event order, until the reading's word ends without an undefined or unfinished state. Returns the
    extended instance and the word."""
    from orchestra.model import Instance
    for _ in range(50):
        sw = fam.run(reading, inst, b)
        if sw.word.end.kind not in ("undefined", "unfinished"):
            return inst, sw.word
        ans, order = dict(inst.answers), list(inst.order)
        new = [o for e in sw.word.events for o in e.round if o.key not in order]
        if not new:
            return inst, sw.word
        for o in new:
            if o.key not in ans:
                ans[o.key] = ad.alphabet(inst.workflow, o.node)[0] if inst.workflow.labels_of(o.node) else o.answer
            order.append(o.key)
        inst = Instance.make(inst.version, inst.workflow, ans, order)
    raise RuntimeError("the reading's word does not complete")


def erased(word):
    """The word with the linearisation erased: per event its cause and its round as a multiset; cancelled; end kind."""
    return (frozenset((repr(e.cause), tuple(sorted((o.node, repr(o.answer)) for o in e.round))) for e in word.events),
            word.cancelled, word.end.kind)


def main():
    """Finds, minimises, replays and emits each case."""
    from orchestra import runner
    runner.configure(hash_seed="0", preload=["orchestra.frameworks.crewai", "crewai.flow.flow"])
    from orchestra.emit import emit
    from orchestra.explore import check_run, explore, replay
    from orchestra.frameworks.crewai import CrewAIAdapter
    from orchestra.frameworks.crewai_spec import CrewAIFlowSpec
    from orchestra.minimise import minimise
    from orchestra.model import Bounds, End, Instance, Word
    from orchestra.report import instance_report
    from run import items_of
    src, out, B, V = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    cases = DOC_CASES if src == "docs" else json.load(open(src))
    ad, fam, b = CrewAIAdapter(), CrewAIFlowSpec(), Bounds(rounds=B, visits=V)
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
            if c.outcome.kind == kind and c.outcome.cls == cls:
                hit = c
                break
        if hit is None:
            print(name, "not found")
            continue
        if "as found" in opts:
            from orchestra.minimise import Minimal
            m = Minimal(hit.instance, hit, ["none (taken as found)"], hit.outcome.short(), True)
        else:
            m = minimise(ad, fam, hit, b)
        again = replay(ad, fam, m.instance, b)  # a fresh worker, strict
        att = m.checked.outcome.attributions[0]
        rd = next(r for r in fam.readings() if str(r) == att.reading)
        # every linearisation of the same answers, on the engine and under the reading of R*
        mw = m.instance.workflow
        answers = {k: v for k, v in m.instance.answers if mw.labels_of(k[0])}
        eng, spec_words, values, counts = set(), set(), set(), set()
        for run, st in explore(ad, mw, b, family=fam):
            if run is None:
                continue
            if {k: v for k, v in run.answers.items() if mw.labels_of(k[0])} != answers:
                continue
            eng.add(erased(run.word))
            sw = fam.run(rd, run.instance(ad.version, mw), b).word
            spec_words.add(erased(sw))
            values.add(repr(sw.end.value))
            counts.add((tuple(sorted(Counter(o.node for e in sw.events for o in e.round).items())), sw.end.kind))
        insensitive = len(eng) == 1 and len(spec_words) == 1
        ext, sw = complete_expectation(fam, ad, rd, m.instance, b)
        # the final output names the last completion; when the expectation completes occurrences the engine never
        # ran, their place in the completion order is not known, so the output is not asserted
        fixed = len(values) == 1 and ext == m.instance
        expected = Word(sw.events, End(sw.end.kind, sw.end.value if fixed else None), sw.cancelled)
        doc = (f"{m.checked.outcome.short()} under {att.reading}: {att.violation}; deciding rules "
               f"{', '.join(r for r, _ in att.rules)}. "
               + "; ".join(f"{r}: {fam.rules[r].citation}" for r, _ in att.rules))
        test, disp = emit("crewai", name, doc.replace('"""', "'"), ext, expected, b.rounds, insensitive,
                          counts_insensitive=len(counts) == 1)
        if test:
            with open(os.path.join(out, f"test_emitted_{name}.py"), "w") as f:
                f.write(test)
        with open(os.path.join(out, f"{name}.pkl"), "wb") as f:
            pickle.dump({"instance": m.instance, "B": B, "V": V, "space": space, "id": wid}, f)
        with open(os.path.join(out, f"emitted_{name}.txt"), "w") as f:
            f.write(f"case {name}: {space} {wid}; B={B} V={V}\nminimisation steps: {m.steps}\n"
                    f"replay (fresh worker, strict): {again.outcome.short()}, word {again.word}, equal to the found "
                    f"word: {again.word == m.checked.word}\n"
                    f"engine words over the linearisations of these answers (erased): {len(eng)}; reading words: "
                    f"{len(spec_words)}; final values under the reading: {sorted(values)}\n"
                    f"disposition: {disp}\n{instance_report(m.checked, fam)}\nexpected (reading) word: {expected}\n")
        print(name, m.checked.outcome.short(), "steps", m.steps, "replay", again.outcome.short(),
              again.word == m.checked.word, "|", disp)


if __name__ == "__main__":
    main()
