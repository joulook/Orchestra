"""Writes a copy of an emitted CrewAI test in which method `a` is declared after method `b` (the swapped declaration
order of two routers), for checking that the test passes when the engine runs the router listener.

    python swap_decl.py <test.py> <a> <b> <out.py>"""
import re
import sys

src, a, b, out = sys.argv[1:5]
s = open(src).read()
# method blocks: decorator lines, the async def, and its body, up to the next decorator line or the end of the class
pat = re.compile(r"((?:        @[^\n]*\n)+        async def (\w+)\(self, arg=None\):\n(?:            [^\n]*\n)+)")
blocks = {m.group(2): m.group(1) for m in pat.finditer(s)}
assert a in blocks and b in blocks, (list(blocks))
s = s.replace(blocks[a], "", 1)
s = s.replace(blocks[b], blocks[b] + "\n" + blocks[a], 1)
s = s.replace(f"async def test_flow_", f"async def test_flow_swapped_", 1)
open(out, "w").write(s)
