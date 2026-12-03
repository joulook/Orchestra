"""Cross-check of the causal attribution on the documentation examples and check flows: for every run (all labels
and linearisations), the cause from the output token received as argument is compared with the cause from the
engine's triggering event id where both exist, label listeners without either cause are counted, and the causal
round is compared with the round that arrival time alone gives (what quiescence yields).

    python xcheck.py <B> <V> <out.txt>"""
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    """Runs the cross-check and writes the table."""
    from orchestra import runner
    runner.configure(hash_seed="0", preload=["orchestra.frameworks.crewai", "crewai.flow.flow"])
    from orchestra.explore import explore
    from orchestra.frameworks.crewai import CrewAIAdapter
    from orchestra.model import Bounds
    from flows import CHECKS, DOCS
    B, V, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    ad, b = CrewAIAdapter(), Bounds(rounds=B, visits=V)
    lines = ["| flow | runs | argument and triggering id both present | they differ | label listener without a cause "
             "| occurrences whose causal round differs from the arrival-time round | crash end states |",
             "|---|---|---|---|---|---|---|"]
    for name, w in {**DOCS, **CHECKS}.items():
        tot, runs, crashes = Counter(), 0, 0
        for run, st in explore(ad, w, b):
            if run is None:
                continue
            runs += 1
            crashes += run.word.end.kind == "crash"
            m = re.search(r"'arg_and_triggered_by': (\d+), 'arg_vs_triggered_by_differ': (\d+), "
                          r"'no_cause_for_label': (\d+)\}; arrival-time attribution differs for (\d+)", run.detail)
            for k, v in zip(("both", "differ", "nocause", "arrival"), m.groups()):
                tot[k] += int(v)
        lines.append(f"| {name} | {runs} | {tot['both']} | {tot['differ']} | {tot['nocause']} | {tot['arrival']} | "
                     f"{crashes} |")
    with open(out, "w") as f:
        f.write(f"CrewAI 1.15.47; B={B} V={V}; all labels and linearisations\n\n" + "\n".join(lines) + "\n")
    print(open(out).read())


if __name__ == "__main__":
    main()
