"""Replays one stored CrewAI minimal instance (minimal_cases.py writes <case>.pkl) through the adapter on the installed
engine, in this process, strictly, and prints the engine's word and the outcome.

    HOME=<scratch> PYTHONHASHSEED=0 unshare -rn <venv-crewai>/bin/python replay_one.py <case.pkl>"""
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from orchestra.explore import replay
from orchestra.frameworks.crewai import CrewAIAdapter
from orchestra.frameworks.crewai_spec import CrewAIFlowSpec
from orchestra.model import Bounds

if __name__ == "__main__":
    d = pickle.load(open(sys.argv[1], "rb"))
    c = replay(CrewAIAdapter(), CrewAIFlowSpec(), d["instance"], Bounds(rounds=d["B"], visits=d["V"]), isolate=False)
    a = c.outcome.attributions[0] if c.outcome.attributions else None
    print(f"{os.path.basename(sys.argv[1])[:-4]}: engine word {c.word}; outcome {c.outcome.short()}"
          + (f"; {a.violation}; rules {', '.join(r for r, _ in a.rules)}" if a else ""))
