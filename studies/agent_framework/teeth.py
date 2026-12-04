"""Teeth check of an emitted test: emits the test of a stored minimal case (minimal_cases.py writes <case>.pkl) with
the expected word of another reading, and runs it with run_emitted.py's runner. A test that pins the engine's
reading must fail when its expectation is another reading's word.

    python teeth.py <case.pkl> <reading, e.g. R(F-batch)> <out dir>"""
import os
import pickle
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from orchestra.emit import emit  # noqa: E402
from orchestra.frameworks.agent_framework_spec import AgentFrameworkSpec  # noqa: E402
from orchestra.model import Bounds  # noqa: E402

if __name__ == "__main__":
    path, rname, out = sys.argv[1], sys.argv[2], sys.argv[3]
    d = pickle.load(open(path, "rb"))
    fam = AgentFrameworkSpec()
    rd = next(r for r in fam.readings() if str(r) == rname)
    word = fam.run(rd, d["instance"], Bounds(rounds=d["B"], visits=d["V"])).word
    name = os.path.basename(path)[:-4] + "_" + rname[2:-1].replace("-", "_").lower()
    test, _ = emit("agent_framework", name, f"{name}: expectation of {rname}", d["instance"], word, d["B"], True)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, f"test_teeth_{name}.py"), "w") as f:
        f.write(test)
    print(f"expected word ({rname}): {word}; causes {[e.cause for e in word.events[1:]]}; end value {word.end.value}")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_emitted.py"), out],
                   check=False)
