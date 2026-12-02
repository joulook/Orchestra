"""Minimal instances of the divergence classes found in the GraphFlow study: find, minimise, replay through the
adapter on the engine, and emit a regression test per class; then replay the same instances on other versions.

    python minimal_cases.py find <version tag> <out dir>      # cases whose `found` version is the tag
    python minimal_cases.py replay <version tag> <out dir>    # every stored case on this version

Run with the python of the venv of the version. `find` writes <out>/<case>.pkl (the minimal instance), the emitted
test and a report; `replay` appends the engine's word and outcome per case to <out>/replay-<tag>.txt. Replays are
strict on the version the instance was found on; on other versions occurrences beyond the instance take the first
alphabet answer (counted as defaulted)."""
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# name: (space, workflow id, version found on, B, outcome kind, node of the violated predicate[, engine word: the
# instance is taken as found, without minimisation])
CASES = {
    "gf6_explicit_groups_as_found": ("groups", "S>P,Q;P>P?,E?;Q>E?|groups:P:P=all/all", "075", 4, "diverges", "E",
                                     "[S#1] [P#1, Q#1] [P#2] [E#1] complete"),
    "gf6_explicit_groups": ("groups", "S>P,Q;P>P?,E?;Q>E?|groups:P:P=all/all", "075", 4, "diverges", "E"),
    "gf6_explicit_groups_default_self_loop": ("groups", "S>P;P>P?,Q?;Q>Q?,E?|groups:P:P=all/all", "075", 4,
                                              "diverges (resolution)", "Q"),
    "gf6_any_self_loop": ("any", "S>P;P>P?,E?;Q>E|any:P", "c1", 6, "diverges", "E"),
    "gf5a_any_self_loop_default_group": ("any", "S>P;P>P?,Q?;Q>Q?|any:P", "c1", 6, "diverges (resolution)", "Q"),
}


def workflow(space, wid):
    """The workflow with id `wid` of a space ("default", "any" or "groups")."""
    from orchestra.frameworks.graphflow import labelled_space
    if space == "groups":
        from run import group_space
        return dict((g, w) for g, w, _ in group_space())[wid]
    return dict((g, w) for g, w, _ in labelled_space(space == "any"))[wid]


def reading_word(fam, ad, reading, inst, b):
    """The reading's word on the instance, extended past the engine's word: occurrences the instance does not
    define get the first alphabet answer and are appended to the order, until the reading no longer reaches an
    undefined answer (at most 50 extensions). Returns (extended instance, word)."""
    from orchestra.model import Instance
    rd = next(rr for rr in fam.readings() if str(rr) == reading)
    for _ in range(50):
        sr = fam.run(rd, inst, b)
        if sr.word.end.kind != "undefined":
            return inst, sr.word
        ans, order = dict(inst.answers), list(inst.order)
        for e in sr.word.events:
            for o in e.round:
                if o.key not in ans:
                    ans[o.key] = ad.alphabet(inst.workflow, o.node)[0]
                    order.append(o.key)
        inst = Instance.make(inst.version, inst.workflow, ans, order)
    raise RuntimeError("reading word not complete")


def main():
    """Command line: see the module docstring."""
    from orchestra import runner
    from orchestra.emit import emit
    from orchestra.explore import check_run, explore, replay
    from orchestra.frameworks.graphflow import GraphFlowAdapter
    from orchestra.frameworks.graphflow_spec import GraphFlowSpec
    from orchestra.minimise import minimise
    from orchestra.model import Bounds
    from orchestra.report import instance_report
    mode, tag, out = sys.argv[1:4]
    runner.configure(hash_seed="0", preload=["orchestra", "autogen_agentchat.teams"])
    ad, fam = GraphFlowAdapter(tag), GraphFlowSpec()
    os.makedirs(out, exist_ok=True)
    if mode == "find":
        for name, (space, wid, found, B, kind, node, *word) in CASES.items():
            if found != tag:
                continue
            b, w = Bounds(rounds=B), workflow(space, wid)
            hit = None
            for run, st in explore(ad, w, b, family=fam):
                if run is None:
                    continue
                c = check_run(ad, fam, w, run, b)
                a = c.outcome.attributions
                if c.outcome.kind == kind and a and a[0].violation_kind == "count" and a[0].node == node and \
                        (not word or str(c.word) == word[0]):
                    hit = c
                    break
            if hit is None:
                print(name, "not found on", tag)
                continue
            m = minimise(ad, fam, hit, b) if not word else None
            if m is None:
                from orchestra.minimise import Minimal
                m = Minimal(hit.instance, hit, ["none (taken as found)"], hit.outcome.short(), True)
            again = replay(ad, fam, m.instance, b)  # a fresh worker, strict
            att = m.checked.outcome.attributions[0]
            inst, spec_word = reading_word(fam, ad, att.reading, m.instance, b)
            doc = (f"{m.checked.outcome.short()} under {att.reading}: {att.violation}; deciding rules "
                   f"{', '.join(r for r, _ in att.rules)}. "
                   + "; ".join(f"{r}: {fam.rules[r].citation}" for r, s in att.rules if s != "documented"))
            src, _ = emit("graphflow", name, doc.replace('"""', "'"), inst, spec_word, b.rounds, True)
            with open(os.path.join(out, f"test_emitted_{name}.py"), "w") as f:
                f.write(src)
            with open(os.path.join(out, f"{name}.pkl"), "wb") as f:
                pickle.dump({"instance": m.instance, "B": B, "found": tag, "space": space, "id": wid}, f)
            with open(os.path.join(out, f"emitted_{name}.txt"), "w") as f:
                f.write(f"case {name}: {space} {wid}, found on {tag}, B={B}\nminimisation steps: {m.steps}\n"
                        f"replay (fresh worker, strict): {again.outcome.short()}, word {again.word}, "
                        f"equal to the found word: {again.word == m.checked.word}\n"
                        f"{instance_report(m.checked, fam)}\nexpected (reading) word: {spec_word}\n")
            print(name, m.checked.outcome.short(), "steps", m.steps, "replay", again.outcome.short(),
                  again.word == m.checked.word)
    else:
        lines = []
        for fn in sorted(os.listdir(out)):
            if not fn.endswith(".pkl"):
                continue
            d = pickle.load(open(os.path.join(out, fn), "rb"))
            c = replay(ad, fam, d["instance"], Bounds(rounds=d["B"]), strict=(d["found"] == tag))
            a = c.outcome.attributions[0] if c.outcome.attributions else None
            lines.append(f"{fn[:-4]} on {tag}: engine word {c.word}; outcome {c.outcome.short()}"
                         + (f"; {a.violation}; rules {', '.join(r for r, _ in a.rules)}" if a else "")
                         + f"; defaulted answers {c.defaulted}")
        with open(os.path.join(out, f"replay-{tag}.txt"), "w") as f:
            f.write("\n".join(lines) + "\n")
        print("\n".join(lines))


if __name__ == "__main__":
    main()
