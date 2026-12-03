"""Smoke: every flow of flows.py on the installed CrewAI, all labels and all linearisations; prints words and
outcomes. python smoke.py <B> <V> [names]"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    """Explores each flow and prints the outcomes."""
    from orchestra import runner
    runner.configure(hash_seed="0", preload=["orchestra.frameworks.crewai", "crewai.flow.flow"])
    from orchestra.explore import check_run, explore
    from orchestra.frameworks.crewai import CrewAIAdapter
    from orchestra.frameworks.crewai_spec import CrewAIFlowSpec
    from orchestra.model import Bounds
    from flows import CHECKS, DOCS
    B, V = int(sys.argv[1]), int(sys.argv[2])
    ad, fam, b = CrewAIAdapter(), CrewAIFlowSpec(), Bounds(rounds=B, visits=V)
    flows = {**DOCS, **CHECKS}
    for name in (sys.argv[3:] or flows):
        w = flows[name]
        why = ad.validity(w)
        if why:
            print(name, "REJECTED", why)
            continue
        outs, ex = Counter(), {}
        n = 0
        for run, st in explore(ad, w, b, cap=5000, family=fam):
            if run is None:
                print(name, "status", st)
                continue
            n += 1
            c = check_run(ad, fam, w, run, b)
            k = c.outcome.short()
            outs[k] += 1
            ex.setdefault(k, (str(run.word), run.detail[:160], c.outcome.attributions[:1], c.outcome.allowed[:3]))
        print(name, n, dict(outs))
        for k, (wd, det, att, al) in ex.items():
            print("   ", k, "|", wd, "|", det, "|", [(a.reading, a.violation, [r for r, _ in a.rules]) for a in att],
                  al)


if __name__ == "__main__":
    main()
