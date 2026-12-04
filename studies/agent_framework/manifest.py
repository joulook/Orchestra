"""Writes a manifest of Agent Framework campaign outputs: per file its md5, size, records, and the scope fields of its
header.

    python manifest.py <dir> <out.md>"""
import glob
import hashlib
import json
import os
import sys


def main():
    """Writes the manifest of the campaign files of a directory."""
    d, out = sys.argv[1], sys.argv[2]
    rows = ["| file | md5 | bytes | records | space | B | V | orders | agent_framework | engine runner md5 |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for f in sorted(glob.glob(os.path.join(d, "*.jsonl"))):
        data = open(f, "rb").read()
        lines = data.decode().split("\n")[:-1]
        head = json.loads(lines[0])
        hb = head.get("header", {})
        rows.append(f"| {os.path.basename(f)} | {hashlib.md5(data).hexdigest()} | {len(data)} | {len(lines) - 1} | "
                    f"{hb.get('space')} | {head['bounds'][0]} | {head['bounds'][1]} | {hb.get('orders')} | "
                    f"{hb.get('agent_framework')} | {hb.get('engine_md5', '')[:8]} |")
    with open(out, "w") as fh:
        fh.write("# Agent Framework campaign outputs\n\nOne JSON line per workflow after a header line (run.py). "
                 "Hosts are named "
                 "h1, ... as in the tables.\n\n" + "\n".join(rows) + "\n")


if __name__ == "__main__":
    main()
