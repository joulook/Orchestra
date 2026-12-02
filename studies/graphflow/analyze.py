"""Tables from campaign outputs (run.py JSON lines): outcomes per version and commit, the O-drop diagnostic across
versions, self-loop workflows, the identity-order restriction, C3 on the explicit-group space.

    python analyze.py <dir> <out.md>

Expects files <space>-<tag>-B<B>[-identity].jsonl in <dir>. Hosts are named h1, h2, ... in sorted order of their
names over all files of <dir>; the mapping is not printed."""
import glob
import json
import os
import sys
from collections import Counter, defaultdict

ORDER = ["conforms", "interpretation-sensitive", "diverges", "diverges (resolution)", "unresolved",
         "bound exhausted", "tool error", "spec defect"]
DIV = ("diverges", "diverges (resolution)", "unresolved")
COMMITS = {"base": "pre-#6711 (0.6.2 with c5b893d3's DiGraph/builder)", "062": "v0.6.2", "075": "v0.7.5 (DiGraph "
           "identical to main 8390985)", "c1": "fix commit C1 on v0.7.5", "c2": "C1+C2 on v0.7.5",
           "c3": "C1+C2+C3 on v0.7.5 (cumulative)"}
HOSTS = {}
# engine validity rules (contract graphflow.md 8.2): documented or not
REJECT = [("Cycle detected without exit condition", "engine rule, documented (GF-13)"),
          ("at least one start node", "engine rule, documented (GF-14)"),
          ("at least one leaf node", "engine rule, undocumented (graphflow.md 8.2)"),
          ("mix of conditional and unconditional", "engine rule, undocumented (graphflow.md 8.2)"),
          ("termination condition", "engine rule, undocumented (graphflow.md 8.2)")]


def reject_kind(why: str) -> str:
    """The rejection class of a validity reason: outside the fragment (adapter), or an engine rule, documented
    or undocumented (contract graphflow.md Section 8.2)."""
    if not why.startswith("engine"):
        return "adapter: outside the fragment"
    for text, kind in REJECT:
        if text in why:
            return kind
    return "engine rule, other: " + why.split(":", 2)[-1].strip()[:60]


def host(name):
    """The anonymous name (h1, h2, ...) of a host."""
    return HOSTS.get(name, "h?")


def scope(head):
    """The scope line of a campaign file, from its header: engine version and commit tag, where and how the file
    was produced (hosts anonymised, parts merged, records re-explored), space, bounds, orders, readings, restrictions
    and hash seed."""
    hb = head["header"]
    if "split" in hb:
        where = "run split across hosts (" + "; ".join(
            f"{host(x['host'])} {x['threads']} workers{' shard ' + x['shard'] if x['shard'] != '-' else ''}: "
            f"{x['records']} workflows" for x in hb["split"]) + "; merged by id, every id once)"
    else:
        where = f"host {host(hb.get('host'))}, {hb.get('threads', 16)} workers"
    if hb.get("reexplored"):
        x = hb["reexplored"]
        hs = ", ".join(host(h) for h in x.get("hosts", [x.get("host")]))
        if x.get("replaced_failures") == x["workflows"]:
            where += (f"; {x['workflows']} records lost to worker failures re-explored at commit {x['commit']} on "
                      f"{hs} and replaced, the other {x.get('base_records', '?')} classified at "
                      f"{x.get('base_commit') or 'the run commit'}")
        else:
            where += (f"; {x.get('base_records', '?')} records classified at commit {x.get('base_commit') or '?'} and "
                      f"{x['workflows']} re-explored and classified at commit {x['commit']} on {hs} (the workflows "
                      f"with an end-state attribution)")
            if x.get("control"):
                where += (f", backed by a control sample of {x['control']['workflows']} other workflows re-explored at "
                          f"{x['commit']} and identical to their base records")
    if hb.get("orders", "all") == "identity":
        orders = ("all answers (validated alphabet); release order fixed to the engine's list order (identity, one "
                  "arrival order per round: a scope restriction)")
    else:
        orders = "all answers (validated alphabet) and all arrival orders"
    tag = hb.get("tag")
    return (f"Scope: {head['framework']} {hb.get('autogen_agentchat')} (tag {tag}: {COMMITS.get(tag, tag)}; {where}; "
            f"DiGraph md5 {hb.get('dg_md5', '')[:8]}); space {hb.get('space')}; B={head['bounds'][0]} rounds, V unset; "
            f"run cap {head['cap']} per workflow; {orders}; no pruning; readings: R of graphflow.md 4.1 "
            f"({len(head['readings'])}); restriction: {', '.join(head['restrictions'])}; "
            f"PYTHONHASHSEED={hb.get('hash_seed')}.")


def load(path):
    """Reads a campaign file: (header, {workflow id: record})."""
    head, recs = None, {}
    for l in open(path):
        r = json.loads(l)
        if "header" in r:
            head = r
        else:
            recs[r["id"]] = r
    return head, recs


def accepted(recs, reach_only=True):
    """The records of accepted workflows (no rejection, no driver error), by default only those whose leaf E is
    reachable."""
    return {k: r for k, r in recs.items() if "rejected" not in r and "driver_error" not in r
            and (not reach_only or r.get("meta", {}).get("reach", True))}


def drops(recs):
    """The ids of workflows with at least one run that shows the O-drop diagnostic."""
    return {k for k, r in recs.items() if r.get("diag", {}).get("o_drop_run", 0) > 0}


def has_self_loop(wid):
    """Whether the workflow id (S>..;P>..;Q>..) names a self edge."""
    base = wid.split("|")[0]
    return any(part.split(">")[0] in [t.rstrip("?") for t in part.split(">")[1].split(",") if t]
               for part in base.split(";") if ">" in part)


def table(head, recs, title):
    """The Markdown section of one campaign file: scope, accepted and rejected workflows, the outcome table,
    the silence rate, the readings shared by interpretation-sensitive instances, and the deciding rules."""
    acc = accepted(recs)
    rej = Counter(reject_kind(r["rejected"]) for r in recs.values()
                  if "rejected" in r and r.get("meta", {}).get("reach", True))
    unreach = sum(1 for r in recs.values() if "rejected" not in r and not r.get("meta", {}).get("reach", True))
    inst, wf, obl = Counter(), defaultdict(set), Counter()
    sens_wf = set()
    runs = trunc = fails = 0
    for k, r in acc.items():
        runs += r["runs"]
        trunc += bool(r["truncated"])
        fails += bool(r.get("worker_failure"))
        for key, n in r["outcomes"].items():
            o = json.loads(key)
            kc = (o["k"], o.get("c", ""))
            inst[kc] += n
            wf[kc].add(k)
            if o["k"] == "interpretation-sensitive":
                sens_wf.add(k)
            if o["k"] in ("diverges", "diverges (resolution)", "unresolved"):
                for att in o.get("att", [])[:1]:
                    obl[(o["k"], att[1], att[2] if False else "", tuple(sorted(set(att[4]))))] += n
    hb = head["header"]
    lines = [f"### {title}", "", scope(head), "",
             f"Workflows: {len(recs)} generated, {len(acc)} accepted with E reachable, "
             f"{sum(rej.values())} rejected (E reachable): " + ", ".join(f"{k} {v}" for k, v in rej.most_common()) +
             f"; runs {runs}; explorations truncated {trunc}; worker failures {fails}." +
             (f" Left out: {unreach} valid workflows whose leaf E is unreachable from the start (the labelled spaces "
              f"are defined on graphs with E reachable, as the O-drop diagnostic is)." if unreach else ""), "",
             "| outcome | class | instances | workflows |", "|---|---|---|---|"]
    for (k, c), n in sorted(inst.items(), key=lambda kv: (ORDER.index(kv[0][0]), kv[0][1])):
        lines.append(f"| {k} | {c} | {n} | {len(wf[(k, c)])} |")
    for k in ORDER:
        if not any(kk == k for kk, _ in inst):
            lines.append(f"| {k} | | 0 | 0 |")
    for k, v in sorted(rej.items()):
        lines.append(f"| rejected: {k} | | - | {v} |")
    endonly = sum(n for key, n in ((key, n) for r in acc.values() for key, n in r["outcomes"].items())
                  if json.loads(key)["k"] in DIV and all(a[1] == "end" for a in json.loads(key).get("att", [])))
    if endonly:
        lines += ["", f"Of the divergent and unresolved instances, {endonly} differ from the readings of R* only at "
                      f"the end state; their deciding rules are GF-12 or GF-15 with the readiness rules behind the "
                      f"end state (graphflow.md 4.4)."]
    tot = sum(inst.values())
    sens = sum(n for (k, _), n in inst.items() if k == "interpretation-sensitive")
    lines += ["", f"Documentation-silence rate: {sens}/{tot} = {sens / tot:.4f} per instance; "
                  f"{len(sens_wf)}/{len(acc)} = {len(sens_wf) / max(1, len(acc)):.4f} per workflow." +
              (f" Not comparable with other files per instance: {trunc} explorations stopped at the run cap, so "
               f"their instances are a prefix of the depth-first order." if trunc else "")]
    # which readings fail on interpretation-sensitive instances (values shared by every failing reading)
    allr = head["readings"]
    split = Counter()
    for k, r in acc.items():
        for key, n in r["outcomes"].items():
            o = json.loads(key)
            if o["k"] != "interpretation-sensitive":
                continue
            fail = [x for x in allr if x not in o.get("a", [])]
            vals = [set(x[2:-1].split(", ")) for x in fail]
            common = set.intersection(*vals) if vals else set()
            split[" & ".join(sorted(common)) or "(no single value)"] += n
    if split:
        lines += ["", "Interpretation-sensitive instances by what the readings that do not allow the word share:", ""]
        lines += [f"- {k}: {v} instances" for k, v in split.most_common()]
    if obl:
        lines += ["", "Deciding rules of the first reading of R* (instances):", "",
                  "| outcome | violation | rules | instances |", "|---|---|---|---|"]
        for (k, vk, _, rules), n in obl.most_common():  # every combination, no cut
            lines.append(f"| {k} | {vk} | {', '.join(rules)} | {n} |")
        lines.append(f"| total | | | {sum(obl.values())} |")
    return "\n".join(lines), acc


def main():
    """Writes TABLES.md for every campaign file of the directory (see the module docstring)."""
    d, out = sys.argv[1], sys.argv[2]
    files = sorted(glob.glob(os.path.join(d, "*-B*.jsonl")))
    data = {}
    for f in files:
        name = os.path.basename(f)[:-6]
        data[name] = load(f)
    for name, (head, _) in data.items():
        hb = head["header"]
        for x in hb.get("split", []):
            HOSTS.setdefault(x["host"], None)
        HOSTS.setdefault(hb.get("host"), None)
        if hb.get("reexplored"):
            for h in hb["reexplored"].get("hosts", [hb["reexplored"]["host"]]):
                HOSTS.setdefault(h, None)
    names = sorted(h for h in HOSTS if h and not str(h).startswith("split"))
    HOSTS.clear()
    HOSTS.update({h: f"h{i + 1}" for i, h in enumerate(names)})
    parts = [table(head, recs, name)[0] for name, (head, recs) in data.items()]
    rec = ["## O-drop diagnostic across versions", "",
           "O-drop: a taken edge's target never runs before a natural stop (per run; a workflow counts if one of its "
           "runs drops). Scope: as in each file's table.", ""]

    def acc_drops(name):
        if name not in data:
            return None, None
        acc = accepted(data[name][1])
        return set(acc), drops(acc)
    for space in ("default", "any"):
        sets = {t: acc_drops(f"{space}-{t}-B6") for t in ("base", "062", "075", "c1", "c2", "c3")}
        for t, (a, dr) in sets.items():
            if a is not None:
                rec.append(f"- {space} space, {t}: accepted with E reachable {len(a)}; O-drop {len(dr)}")
        for ref, t in (("base", "062"), ("base", "075"), ("075", "c1"), ("075", "c2"), ("075", "c3")):
            if sets.get(ref, (None,))[0] is None or sets.get(t, (None,))[0] is None:
                continue
            (a1, d1), (a2, d2) = sets[ref], sets[t]
            common = a1 & a2
            new = {g for g in common if g in d2 and g not in d1}
            rep = {g for g in common if g in d1 and g not in d2}
            rec.append(f"- {space}: {ref} -> {t} on {len(common)} common: newly dropping {len(new)} "
                       f"(with a self loop {sum(has_self_loop(g) for g in new)}), repaired {len(rep)} "
                       f"(with a self loop {sum(has_self_loop(g) for g in rep)})")
    a075, ac1 = acc_drops("any-075-B6-identity"), acc_drops("any-c1-B6-identity")
    if a075[0] is not None and ac1[0] is not None:
        common = a075[0] & ac1[0]
        new = {g for g in common if g in ac1[1] and g not in a075[1]}
        rep = {g for g in common if g in a075[1] and g not in ac1[1]}
        rec.append(f"- any space, identity orders: 075 -> c1 on {len(common)} common: O-drop {len(a075[1])} -> "
                   f"{len(ac1[1])}; newly dropping {len(new)}, repaired {len(rep)} (with a self loop "
                   f"{sum(has_self_loop(g) for g in rep)})")
    # GF-8 (node activation, a resolution): count-attributed against end-state-attributed workflows
    rec += ["", "## GF-8 in the deciding rules (first reading of R*), workflows per file", "",
            "count-attributed: GF-8 decides a node's count in a round; end-state: GF-8 is among the readiness rules "
            "behind an end-state difference (graphflow.md 4.4). Scope: as in each file's table.", "",
            "| file | count-attributed GF-8 | end-state GF-8 (diverges (resolution)) | end-state GF-8 (unresolved) | "
            "count GF-8 (unresolved) | any GF-8 |", "|---|---|---|---|---|---|"]
    for name, (head, recs) in data.items():
        acc = accepted(recs)
        sets = defaultdict(set)
        for k, r in acc.items():
            for key in r["outcomes"]:
                o = json.loads(key)
                if o["k"] in DIV:
                    for att in o.get("att", [])[:1]:
                        if "GF-8" in att[4]:
                            sets[(o["k"], att[1])].add(k)
        if not sets:
            continue
        cnt = {k for (kd, vk), v in sets.items() if vk == "count" and kd != "unresolved" for k in v}
        rec.append(f"| {name} | {len(cnt)} | {len(sets[('diverges (resolution)', 'end')])} | "
                   f"{len(sets[('unresolved', 'end')])} | {len(sets[('unresolved', 'count')])} | "
                   f"{len(set().union(*sets.values()))} |")
    rec += ["", "## Workflows by deciding rule (first reading of R*), per file", ""]
    for name, (head, recs) in data.items():
        acc = accepted(recs)
        for rule in ("GF-5a", "GF-8", "GF-6", "GF-3"):
            per = Counter()
            for k, r in acc.items():
                kinds = set()
                for key in r["outcomes"]:
                    o = json.loads(key)
                    if o["k"] in ("diverges", "diverges (resolution)", "unresolved") and \
                            any(rule in att[4] for att in o.get("att", [])[:1]):
                        kinds.add(o["k"])
                for kd in kinds:
                    per[(kd, has_self_loop(k))] += 1
            if per:
                rec.append(f"- {name}, {rule}: " + "; ".join(f"{kd}{' (self loop)' if sl else ''} {n} workflows"
                                                           for (kd, sl), n in sorted(per.items())))
    rec += ["", "## Summary per version and commit (workflows; instances in the tables above)", "",
            "| file | commit | accepted | conforms only | interp.-sensitive | diverges | div. (resolution) | "
            "unresolved | bound exhausted | tool error | rejected | silence/instance | silence/workflow |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, (head, recs) in data.items():
        acc = accepted(recs)
        kinds = {k: {json.loads(key)["k"] for key in r["outcomes"]} for k, r in acc.items()}
        cnt = lambda kd: sum(kd in v for v in kinds.values())  # noqa: E731
        tot = sum(n for r in acc.values() for n in r["outcomes"].values())
        sens = sum(n for r in acc.values() for key, n in r["outcomes"].items()
                   if json.loads(key)["k"] == "interpretation-sensitive")
        rej = sum(1 for r in recs.values() if "rejected" in r and r.get("meta", {}).get("reach", True))
        hb = head["header"]
        rec.append(f"| {name} | {COMMITS.get(hb.get('tag'), hb.get('tag'))} | {len(acc)} | "
                   f"{sum(v == {'conforms'} for v in kinds.values())} | {cnt('interpretation-sensitive')} | "
                   f"{cnt('diverges')} | {cnt('diverges (resolution)')} | {cnt('unresolved')} | "
                   f"{cnt('bound exhausted')} | {cnt('tool error')} | {rej} | {sens}/{tot} | "
                   f"{cnt('interpretation-sensitive')}/{len(acc)} |")
    rec += ["", "A workflow is counted in every column one of its instances falls in (columns overlap); 'conforms "
                "only' = every instance conforms. Rejected: by validity, E reachable (split documented / undocumented "
                "in each file's table). Scope of each row:", ""]
    rec += [f"- {name}: {scope(head)[7:]}" for name, (head, _) in data.items()]
    # self loops of the default space: GF-5a resolved literally (a default self edge is a member of the default group)
    rec += ["", "## Self-loop workflows of the default space (GF-5a: contradictory documentation, literal resolution)",
            "", "Scope: as in each file's table (B=6, all orders).", ""]
    for t in ("base", "062", "075", "c1", "c2", "c3"):
        name = f"default-{t}-B6"
        if name not in data:
            continue
        acc = accepted(data[name][1])
        sl = [k for k in acc if has_self_loop(k)]
        dist = Counter(max((json.loads(key)["k"] for key in acc[k]["outcomes"]),
                           key=lambda x: (x in DIV, x == "interpretation-sensitive")) for k in sl)
        g5a = sum(any(json.loads(key)["k"] in DIV and any("GF-5a" in a[4] for a in json.loads(key).get("att", [])[:1])
                      for key in acc[k]["outcomes"]) for k in sl)
        rec.append(f"- {name} ({COMMITS[t]}): {len(sl)} accepted workflows with a self loop; worst outcome per "
                   f"workflow: " + ", ".join(f"{k} {v}" for k, v in sorted(dist.items())) +
                   f"; divergent with GF-5a deciding: {g5a}")
    # identity restriction: 075 "any" space with all orders against identity orders
    if "any-075-B6" in data and "any-075-B6-identity" in data:
        a, b = accepted(data["any-075-B6"][1]), accepted(data["any-075-B6-identity"][1])
        common = set(a) & set(b)
        kinds = lambda r: {json.loads(key)["k"] for key in r["outcomes"]}  # noqa: E731
        same = sum(kinds(a[k]) == kinds(b[k]) for k in common)
        lost = Counter(x for k in common for x in kinds(a[k]) - kinds(b[k]))
        gained = Counter(x for k in common for x in kinds(b[k]) - kinds(a[k]))
        rec += ["", "## Identity release order against all orders (0.7.5, 'any' space, B=6)", "",
                "Scope: " + scope(data["any-075-B6"][0])[7:], "", "against: " + scope(data["any-075-B6-identity"][0])[7:],
                "",
                f"- accepted: {len(a)} (all orders), {len(b)} (identity), common {len(common)}; runs "
                f"{sum(r['runs'] for r in a.values())} vs {sum(r['runs'] for r in b.values())}",
                f"- workflows with the same set of outcome kinds: {same} of {len(common)}",
                f"- outcome kinds present with all orders and absent with identity (workflows): {dict(lost) or 0}",
                f"- present with identity only: {dict(gained) or 0}",
                f"- O-drop workflows: {len(drops(a))} vs {len(drops(b))}, equal sets: {drops(a) == drops(b)}"]
        for kd in ORDER:
            na, nb = sum(kd in kinds(a[k]) for k in common), sum(kd in kinds(b[k]) for k in common)
            if na or nb:
                rec.append(f"- workflows with an instance '{kd}': {na} (all orders) vs {nb} (identity)")
    # C3 on the explicit-group space: C2 changes only workflows with a self loop, so on the others c3 - c1 is C3
    if "groups-c1-B3-identity" in data and "groups-c3-B3-identity" in data:
        a, b = accepted(data["groups-c1-B3-identity"][1]), accepted(data["groups-c3-B3-identity"][1])
        common = sorted(k for k in set(a) & set(b) if not has_self_loop(k))
        def allowed_split(r):
            c = Counter()
            for key, n in r["outcomes"].items():
                o = json.loads(key)
                if o["k"] == "interpretation-sensitive":
                    al = o.get("a", [])
                    mo = any("M-once" in x for x in al)
                    mp = any("M-per-group" in x for x in al)
                    c["M-once only" if mo and not mp else "M-per-group only" if mp and not mo else "both M"] += n
                else:
                    c[o["k"]] += n
            return c
        ca, cb = Counter(), Counter()
        changed = 0
        for k in common:
            x, y = allowed_split(a[k]), allowed_split(b[k])
            ca.update(x)
            cb.update(y)
            changed += x != y
        rec += ["", "## C3 on the explicit-group space (B=3, identity orders; workflows without a self loop, where C2 "
                    "has no effect, so c3 against c1 is C3's effect)", "",
                "Scope: " + scope(data["groups-c1-B3-identity"][0])[7:], "",
                "against: " + scope(data["groups-c3-B3-identity"][0])[7:], "",
                f"- workflows: {len(common)}; with a different outcome distribution: {changed}", "",
                "| instances | c1 | c3 |", "|---|---|---|"]
        for kd in sorted(set(ca) | set(cb)):
            rec.append(f"| {kd} | {ca[kd]} | {cb[kd]} |")
        rec += ["", "'M-once only' / 'M-per-group only': interpretation-sensitive instances allowed only by readings "
                    "with that GF-10 choice (the engine runs a node once per step / once per satisfied group)."]
    # divergent workflows of the explicit-group space by where their self loops are
    for name, (head, recs) in data.items():
        if head["header"].get("space") != "groups":
            continue
        acc = accepted(recs)
        per = Counter()
        for k, r in acc.items():
            kinds = {json.loads(key)["k"] for key in r["outcomes"]} & set(DIV)
            base, g = k.split("|")
            t, srcs = g.split(":")[1], g.split(":")[2].split("=")[0].split(",")
            split_self = any(p.startswith(t + ">") and t in [x.rstrip("?") for x in p.split(">")[1].split(",")]
                             for p in base.split(";"))
            where = ("self loop on the split node (in an explicit group)" if split_self else
                     "self loop on another node only (default group)" if has_self_loop(k) else "no self loop")
            for kd in kinds:
                per[(kd, where)] += 1
        if per:
            rec += ["", f"## {name}: divergent and unresolved workflows by self loop", "", scope(head), "",
                    "| outcome | self loop | workflows |", "|---|---|---|"]
            rec += [f"| {kd} | {wh} | {n} |" for (kd, wh), n in sorted(per.items())]
    with open(out, "w") as f:
        f.write("\n\n".join(parts) + "\n\n" + "\n".join(rec) + "\n")
    print("\n".join(rec))


if __name__ == "__main__":
    main()
