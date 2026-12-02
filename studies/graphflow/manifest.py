"""Writes a manifest of campaign outputs: per file its md5, size, records, and the scope fields of its header.

    python manifest.py <dir> <out.md>"""
import glob
import hashlib
import json
import os
import sys


def main():
    """Writes the manifest of the campaign files of a directory."""
    d, out = sys.argv[1], sys.argv[2]
    rows = ["| file | md5 | bytes | records | tag | space | B | orders | engine | DiGraph md5 | parts / re-explored |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    for f in sorted(glob.glob(os.path.join(d, "*.jsonl"))):
        data = open(f, "rb").read()
        lines = data.decode().split("\n")[:-1]
        head = json.loads(lines[0])
        hb = head.get("header", {})
        extra = []
        if hb.get("split"):
            extra.append(f"{len(hb['split'])} parts merged by id: " +
                         ", ".join(f"{x['records']} ({x['shard']})" for x in hb["split"]))
        if hb.get("reexplored"):
            x = hb["reexplored"]
            extra.append(f"{x['workflows']} re-explored at {x['commit']}")
        rows.append(f"| {os.path.basename(f)} | {hashlib.md5(data).hexdigest()} | {len(data)} | {len(lines) - 1} | "
                    f"{hb.get('tag')} | {hb.get('space')} | {head.get('bounds', [None])[0]} | {hb.get('orders')} | "
                    f"{hb.get('autogen_agentchat')} | {hb.get('dg_md5', '')[:8]} | {'; '.join(extra)} |")
    with open(out, "w") as fh:
        fh.write("# Campaign outputs\n\nOne JSON line per workflow after a header line (run.py). Hosts are not "
                 "listed.\n\n" + "\n".join(rows) + "\n")


if __name__ == "__main__":
    main()
