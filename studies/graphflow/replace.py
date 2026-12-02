"""Replace the records of re-explored workflows in a campaign file (run.py --ids at a later commit).

    python replace.py <base.jsonl> <commit> <out.jsonl> <reexplored.jsonl> ... [--base-commit=c] [--control=f]

Checks: both files parse line by line; the re-explored ids are in the base; tag, version, DiGraph md5, hash seed,
orders, bounds, cap and readings agree; every replaced record has the base record's run count, truncation and
rejection (the engine side is unchanged; only the classification may differ), unless the base record is a worker
failure or driver error, which is replaced without comparison and counted. The header records the commit, the
number of workflows replaced and the re-explored files' md5s; an id re-explored twice is an error. --base-commit names
the commit the base records were classified at; --control=f is a file of other workflows re-explored at the new commit:
each must equal its base record in runs, truncation, rejection, outcomes and diagnostics, else the replacement stops."""
import hashlib
import json
import sys

SAME = ("framework", "version", "bounds", "cap", "readings", "restrictions")
SAME_H = ("tag", "space", "autogen_agentchat", "dg_md5", "hash_seed", "orders")


def load(p):
    """Reads a campaign file: (header, records by id, md5); the file must end with a complete line."""
    data = open(p, "rb").read()
    assert data.endswith(b"\n"), p
    head, recs = None, {}
    for line in data.decode().split("\n")[:-1]:
        r = json.loads(line)
        if "header" in r:
            head = r
        else:
            recs[r["id"]] = r
    return head, recs, hashlib.md5(data).hexdigest()


def main():
    """Replaces the records and writes the result (module docstring)."""
    flags = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    base, commit, out, news = args[0], args[1], args[2], args[3:]
    hb, rb, _ = load(base)
    control = None
    if "control" in flags:
        _, rc, cmd5 = load(flags["control"])
        for wid, r in rc.items():
            for f in ("runs", "truncated", "rejected", "outcomes", "diag"):
                if rb[wid].get(f) != r.get(f):
                    raise SystemExit(f"control {wid}: {f} differs from the base record")
        control = {"workflows": len(rc), "md5": cmd5, "identical": True}
    rn, md5s, hosts = {}, [], set()
    for new in news:
        hn, part, md5 = load(new)
        for k in SAME:
            assert hb[k] == hn[k], k
        for k in SAME_H:
            assert hb["header"].get(k) == hn["header"].get(k), k
        dup = set(rn) & set(part)
        assert not dup, f"re-explored twice: {sorted(dup)[:3]}"
        rn.update(part)
        md5s.append(md5)
        hosts.add(hn["header"].get("host"))
    changed = repaired = 0
    for wid, r in rn.items():
        old = rb[wid]
        if old.get("worker_failure") or old.get("driver_error"):
            repaired += 1  # the base record is incomplete: nothing to compare
            rb[wid] = r
            continue
        for f in ("runs", "truncated", "rejected"):
            if old.get(f) != r.get(f):
                raise SystemExit(f"{wid}: {f} differs ({old.get(f)} -> {r.get(f)}): the engine side changed")
        changed += old.get("outcomes") != r.get("outcomes")
        rb[wid] = r
    hb["header"]["reexplored"] = {"commit": commit, "workflows": len(rn), "host": sorted(hosts)[0],
                                  "hosts": sorted(hosts), "md5": md5s, "outcomes_changed": changed,
                                  "replaced_failures": repaired,
                                  "base_commit": flags.get("base-commit"), "base_records": len(rb) - len(rn),
                                  "control": control}
    with open(out, "w") as f:
        f.write(json.dumps(hb) + "\n")
        for r in rb.values():
            f.write(json.dumps(r, default=str) + "\n")
    print(f"replaced {len(rn)} records ({changed} with other outcomes, {repaired} failures) -> {out}")


if __name__ == "__main__":
    main()
