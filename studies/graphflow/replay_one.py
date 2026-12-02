"""Replays one stored minimal instance (minimal_cases.py find writes <case>.pkl) through the adapter on the installed
engine, in this process, and prints the engine's word and the outcome.

    PYTHONHASHSEED=0 unshare -rn <venv>/bin/python replay_one.py <case.pkl> <version tag>

Strict on the version the instance was found on; on other versions occurrences beyond the instance take the first
alphabet answer (printed as defaulted)."""
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from orchestra.explore import replay
from orchestra.frameworks.graphflow import GraphFlowAdapter
from orchestra.frameworks.graphflow_spec import GraphFlowSpec
from orchestra.model import Bounds

if __name__ == "__main__":
    path, tag = sys.argv[1], sys.argv[2]
    d = pickle.load(open(path, "rb"))
    c = replay(GraphFlowAdapter(tag), GraphFlowSpec(), d["instance"], Bounds(rounds=d["B"]), isolate=False,
               strict=(tag == d["found"]))
    a = c.outcome.attributions[0] if c.outcome.attributions else None
    print(f"{os.path.basename(path)[:-4]} on {tag}: engine word {c.word}; outcome {c.outcome.short()}"
          + (f"; {a.violation}; rules {', '.join(r for r, _ in a.rules)}" if a else "")
          + f"; defaulted answers {c.defaulted}")
