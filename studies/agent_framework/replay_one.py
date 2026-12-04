"""Replays one stored Agent Framework minimal instance (minimal_cases.py writes <case>.pkl) through the adapter on the
installed engine, in this process, strictly, and prints the engine's word and the outcome.

    PYTHONHASHSEED=0 unshare -rn <venv>/bin/python replay_one.py <case.pkl>"""
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from orchestra.explore import replay  # noqa: E402
from orchestra.frameworks.agent_framework import AgentFrameworkAdapter  # noqa: E402
from orchestra.frameworks.agent_framework_spec import AgentFrameworkSpec  # noqa: E402
from orchestra.model import Bounds  # noqa: E402

if __name__ == "__main__":
    d = pickle.load(open(sys.argv[1], "rb"))
    c = replay(AgentFrameworkAdapter(), AgentFrameworkSpec(), d["instance"], Bounds(rounds=d["B"], visits=d["V"]),
               isolate=False)
    a = c.outcome.attributions[0] if c.outcome.attributions else None
    print(f"{os.path.basename(sys.argv[1])[:-4]}: engine word {c.word}; outcome {c.outcome.short()}"
          + (f"; {a.violation}; rules {', '.join(r for r, _ in a.rules)}" if a else ""))
