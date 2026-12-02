"""Merge a run split across hosts (run.py --shard/--skip) into one file, checking that every workflow id of the space
appears exactly once and that every part ran the same engine, readings, bounds and release order.

    python merge.py <space: default|any|groups> <out.jsonl> <part.jsonl>[@host:workers] ...

@host:workers supplies the host and worker count of a part whose header lacks them (runs started before the header
recorded the host).

Run with the python of a venv that has autogen-agentchat installed (the space is enumerated to check the ids)."""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from orchestra.frameworks.graphflow import labelled_space

SAME = ("framework", "version", "bounds", "cap", "readings", "restrictions")
SAME_H = ("tag", "space", "autogen_agentchat", "dg_md5", "hash_seed", "orders")


def read_part(path):
    """Reads one part: (header, records by id, md5 of the file); a part must end with a complete line."""
    data = open(path, "rb").read()
    if not data.endswith(b"\n"):
        raise SystemExit(f"{path}: does not end with a newline (partial last record)")
    head, recs = None, []
    for i, line in enumerate(data.decode().split("\n")[:-1]):
        r = json.loads(line)  # an invalid line is an error, not skipped
        if "header" in r:
            if head is not None:
                raise SystemExit(f"{path}: two headers")
            head = r
        else:
            recs.append(r)
    return head, recs, hashlib.md5(data).hexdigest()


def main():
    """Merges the parts and checks them (module docstring)."""
    space, out, parts = sys.argv[1], sys.argv[2], sys.argv[3:]
    if space in ("default", "any"):
        ids = [gid for gid, _, _ in labelled_space(space == "any")]
    elif space == "groups":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from run import group_space
        ids = [gid for gid, _, _ in group_space()]
    else:
        raise SystemExit(space)
    pos = {g: i for i, g in enumerate(ids)}
    assert len(pos) == len(ids)
    heads, by_id, split = [], {}, []
    for arg in parts:
        p, _, given = arg.partition("@")
        head, recs, md5 = read_part(p)
        if given:
            host, workers = given.split(":")
            if head["header"].get("host", host) != host:
                raise SystemExit(f"{p}: header says host {head['header']['host']}, given {host}")
            head["header"].setdefault("host", host)
            head["header"].setdefault("threads", int(workers))
        heads.append(head)
        for k in SAME:
            assert head[k] == heads[0][k], (p, k)
        for k in SAME_H:
            assert head["header"].get(k) == heads[0]["header"].get(k), (p, k)
        for r in recs:
            if r["id"] not in pos:
                raise SystemExit(f"{p}: id not in the space: {r['id']}")
            if r["id"] in by_id:
                raise SystemExit(f"duplicate id {r['id']} in {p} and {by_id[r['id']][0]}")
            if "driver_error" in r or "worker_failure" in r:
                print(f"note: {p}: {r['id']} has a driver error or worker failure", file=sys.stderr)
            by_id[r["id"]] = (p, r)
        hb = head["header"]
        split.append({"file": os.path.basename(p), "md5": md5, "host": hb.get("host"), "threads": hb.get("threads"),
                      "shard": hb.get("shard", "-"), "records": len(recs)})
    missing = [g for g in ids if g not in by_id]
    if missing:
        raise SystemExit(f"{len(missing)} ids missing, first {missing[:3]}")
    assert len(by_id) == len(ids)
    head = dict(heads[0])
    head["header"] = dict(heads[0]["header"])
    for k in ("shard", "skip", "workflows"):
        head["header"].pop(k, None)
    head["header"]["host"] = "split across hosts: " + "; ".join(
        f"{s['host']} {s['threads']} workers shard {s['shard']} {s['records']} workflows" for s in split)
    head["header"]["threads"] = "per part"
    head["header"]["space_size"] = len(ids)
    head["header"]["split"] = split
    with open(out, "w") as f:
        f.write(json.dumps(head) + "\n")
        for g in ids:
            f.write(json.dumps(by_id[g][1], default=str) + "\n")
    print(f"merged {len(parts)} parts: {len(ids)} ids of the {space} space, each exactly once -> {out}")
    for s in split:
        print(f"  {s['file']} {s['md5']} {s['host']} shard {s['shard']} {s['records']}")


if __name__ == "__main__":
    main()
