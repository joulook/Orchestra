"""Tables from CrewAI campaign outputs (run.py JSON lines): outcomes by class and deciding rules, rejections, bound
exhausted, documentation-silence rates, the readings that separate interpretation-sensitive instances.

    python analyze.py <out.md> <file.jsonl> ...

Hosts are named h1, h2, ... in sorted order of their names over the given files; the mapping is not printed."""
import json
import os
import sys
from collections import Counter, defaultdict

ORDER = ["conforms", "interpretation-sensitive", "diverges", "diverges (resolution)", "unresolved",
         "bound exhausted", "tool error", "spec defect"]
DIV = ("diverges", "diverges (resolution)", "unresolved")
HOSTS = {}


def load(path):
    """(header, records by id) of one campaign file."""
    head, recs = None, {}
    for line in open(path):
        r = json.loads(line)
        if "header" in r:
            head = r
        else:
            recs[r["id"]] = r
    return head, recs


def scope(head):
    """The scope line of one campaign file."""
    hb = head["header"]
    return (f"Scope: {head['framework']} {hb.get('crewai')} (engine runtime md5 {hb.get('runtime_md5', '')[:8]}); "
            f"space {hb.get('space')} ({hb.get('space_size')} workflows); B={head['bounds'][0]} events, "
            f"V={head['bounds'][1]} visits per method; run cap {head['cap']} per workflow; all router labels and all "
            f"linearisations of completions; rounds compared as multisets; no pruning; readings: R of crewai-flow.md "
            f"4.1 ({len(head['readings'])}); methods declared in node order (the canonical order in an enumerated "
            f"space; the engine can depend on it: docs/crewai-study.md); host {HOSTS.get(hb.get('host'), 'h?')}, "
            f"{hb.get('threads')} workers; "
            f"PYTHONHASHSEED={hb.get('hash_seed')}.")


def table(name, head, recs):
    """The tables of one campaign file, as Markdown."""
    acc = {k: r for k, r in recs.items() if "rejected" not in r and "driver_error" not in r}
    rej = Counter(r["rejected"] for r in recs.values() if "rejected" in r)
    inst, wf, obl, sens_wf = Counter(), defaultdict(set), Counter(), set()
    runs = trunc = fails = endonly = 0
    split = Counter()
    notes = Counter()  # tool errors by reason; bound exhausted after a late start
    for k, r in acc.items():
        runs += r["runs"]
        trunc += bool(r["truncated"])
        fails += bool(r.get("worker_failure"))
        for key, n in r["outcomes"].items():
            o = json.loads(key)
            kc = (o["k"], o.get("c", ""))
            inst[kc] += n
            wf[kc].add(k)
            if o["k"] == "tool error":
                notes["tool error: " + o.get("d", "").split(":")[0][:60]] += n
            if o["k"] == "bound exhausted" and o.get("d", "").startswith("cut before a late start"):
                notes["bound exhausted after a late start (was " + o["d"].split("was ")[-1] + ")"] += n
            if o["k"] == "interpretation-sensitive":
                sens_wf.add(k)
                fail = [x for x in head["readings"] if x not in o.get("a", [])]
                vals = [set(x[2:-1].split(", ")) for x in fail]
                common = set.intersection(*vals) if vals else set()
                split[" & ".join(sorted(common)) or "(no single value)"] += n
            if o["k"] in DIV:
                att = o.get("att", [])[:1]
                for a in att:
                    obl[(o["k"], o.get("c", ""), a[1], ", ".join(sorted(set(a[4]))))] += n
                if att and all(a[1] == "end" for a in o.get("att", [])):
                    endonly += n
    lines = [f"### {name}", "", scope(head), "",
             f"Workflows: {len(recs)} generated, {len(acc)} accepted, {sum(rej.values())} rejected; runs {runs}; "
             f"explorations truncated {trunc}; worker failures {fails}.", "",
             "| outcome | class | instances | workflows |", "|---|---|---|---|"]
    for (k, c), n in sorted(inst.items(), key=lambda kv: (ORDER.index(kv[0][0]), kv[0][1])):
        lines.append(f"| {k} | {c} | {n} | {len(wf[(k, c)])} |")
    for k in ORDER:
        if not any(kk == k for kk, _ in inst):
            lines.append(f"| {k} | | 0 | 0 |")
    for why, n in sorted(rej.items()):
        lines.append(f"| rejected: {why} | | - | {n} |")
    kinds = {}
    for (k, _), ws in wf.items():
        kinds.setdefault(k, set()).update(ws)
    lines += ["", "Distinct workflows per outcome (a workflow counts once per outcome even if it has instances in "
                  "several classes; the class rows above overlap and are not to be summed): "
              + "; ".join(f"{k} {len(kinds[k])}" for k in ORDER if k in kinds) + "."]
    tot = sum(inst.values())
    sens = sum(n for (k, _), n in inst.items() if k == "interpretation-sensitive")
    lines += ["", f"Documentation-silence rate: {sens}/{tot} = {sens / max(1, tot):.4f} per instance; "
                  f"{len(sens_wf)}/{len(acc)} = {len(sens_wf) / max(1, len(acc)):.4f} per workflow."
              + (f" Not comparable per instance with other files: {trunc} explorations stopped at the run cap."
                 if trunc else "")]
    if notes:
        lines += ["", "Of these:", ""] + [f"- {k}: {v} instances" for k, v in sorted(notes.items())]
    if endonly:
        lines += ["", f"{endonly} divergent or unresolved instances differ only at the end state (deciding rules "
                      f"include the readiness rules behind it)."]
    if split:
        lines += ["", "Interpretation-sensitive instances by what the readings that do not allow the word share:", ""]
        lines += [f"- {k}: {v} instances" for k, v in split.most_common()]
    if obl:
        lines += ["", "Deciding rules of the first reading of R* (every combination):", "",
                  "| outcome | class | violation | rules | instances |", "|---|---|---|---|---|"]
        lines += [f"| {k} | {c} | {vk} | {rules} | {n} |" for (k, c, vk, rules), n in obl.most_common()]
        lines.append(f"| total | | | | {sum(obl.values())} |")
    return "\n".join(lines)


def main():
    """Writes the tables of the given files."""
    out, files = sys.argv[1], sys.argv[2:]
    data = [(os.path.basename(f)[:-6], *load(f)) for f in files]
    names = sorted({h["header"].get("host") for _, h, _ in data if h["header"].get("host")})
    HOSTS.update({h: f"h{i + 1}" for i, h in enumerate(names)})
    with open(out, "w") as f:
        f.write("\n\n".join(table(n, h, r) for n, h, r in data) + "\n")
    print(open(out).read())


if __name__ == "__main__":
    main()
