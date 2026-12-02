"""Campaign driver: explore every workflow of a list with an adapter and a family R, in parallel over workflows,
and write one JSON line per workflow (validity, runs, outcomes per instance, diagnostics, truncation).

Parallelism: a thread pool in the parent; every engine run (with its specification runs) happens in its own worker
process (runner.run_isolated), so `threads` is the number of concurrent workers."""
from __future__ import annotations

import json
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from .explore import check_run, explore
from .model import Bounds


def _summ(outcome):
    # The compact outcome key of the JSON records: k kind, c class, a allowing readings, att the attributions of
    # the first two readings of R* (reading, violation kind, node, status, deciding rules), d detail.
    d = {"k": outcome.kind}
    if outcome.cls:
        d["c"] = outcome.cls
    if outcome.allowed and outcome.kind == "interpretation-sensitive":
        d["a"] = list(outcome.allowed)
    if outcome.attributions:
        d["att"] = [[a.reading, a.violation_kind, a.node, a.status, [r for r, _ in a.rules]]
                    for a in outcome.attributions[:2]]
    if outcome.detail:
        d["d"] = outcome.detail[:200]
    return d


def explore_workflow(adapter, family, wid, w, bounds: Bounds, cap: int, keep_instances: bool = False,
                     timeout: float = 60.0) -> dict:
    """Explores one workflow: checks validity, runs every path of choices with the family R on each run, and
    returns the workflow's record (the outcome summaries with their instance counts, summed diagnostics and rule
    coverage, run count, truncation, worker failure). With keep_instances, every instance is listed as well."""
    t = time.time()
    why = adapter.validity(w)
    rec = {"id": wid}
    if why:
        rec["rejected"] = why
        return rec
    outcomes, diags, coverage = Counter(), Counter(), Counter()
    runs, insts, fail, truncated = 0, [], None, False
    for run, st in explore(adapter, w, bounds, cap=cap, isolate=True, timeout=timeout, family=family):
        if run is None:
            if st == "truncated":
                truncated = True
            else:
                fail = st
            continue
        runs += 1
        c = check_run(adapter, family, w, run, bounds, isolate=True, timeout=timeout)
        s = _summ(c.outcome)
        # instances with the same summary are counted together; the key is the summary as sorted JSON
        outcomes[json.dumps(s, sort_keys=True)] += 1
        for k, v in (c.diagnostics or {}).items():
            diags[k] += v
        for r, sr in (c.spec_runs or {}).items():
            for rid, n in sr.coverage().items():
                coverage[rid] += n
        if keep_instances:
            insts.append({"answers": [[k[0], k[1], sorted(v) if isinstance(v, frozenset) else v]
                                      for k, v in c.instance.answers],
                          "order": [list(k) for k in c.instance.order], "word": str(c.word), **s})
    rec.update(runs=runs, truncated=truncated, outcomes={k: v for k, v in outcomes.items()}, diag=dict(diags),
               coverage=dict(coverage), secs=round(time.time() - t, 2))
    if fail:
        rec["worker_failure"] = fail[:300]
    if keep_instances:
        rec["instances"] = insts
    return rec


def run_campaign(adapter, family, items, bounds: Bounds, out_path: str, cap: int = 20000, threads: int = 16,
                 header: dict | None = None, keep_instances=lambda wid: False) -> None:
    """Explores the workflows `items` ((id, workflow) or (id, workflow, meta)) with `threads` concurrent workers and
    writes one JSON line per workflow to `out_path`, after a header line with the scope (bounds, cap, framework,
    version, readings, restrictions and the caller's `header`). Records are written in completion order."""
    lock = threading.Lock()
    t0 = time.time()
    n = [0]
    with open(out_path, "w") as f:
        f.write(json.dumps({"header": header or {}, "bounds": [bounds.rounds, bounds.visits], "cap": cap,
                            "framework": adapter.framework, "version": adapter.version,
                            "readings": [str(r) for r in family.readings()],
                            "restrictions": list(adapter.restrictions)}) + "\n")

        def work(item):
            wid, w = item[0], item[1]
            try:
                rec = explore_workflow(adapter, family, wid, w, bounds, cap, keep_instances(wid))
            except Exception as e:  # noqa: BLE001
                # a failure of the driver itself is recorded with the workflow, so the campaign goes on
                rec = {"id": wid, "driver_error": f"{type(e).__name__}: {e}"[:300]}
            if len(item) > 2:
                rec["meta"] = item[2]
            with lock:
                f.write(json.dumps(rec, default=str) + "\n")
                f.flush()
                n[0] += 1
                if n[0] % 200 == 0:
                    print(f"{n[0]} workflows, {time.time() - t0:.0f} s", file=sys.stderr, flush=True)

        with ThreadPoolExecutor(threads) as ex:
            list(ex.map(work, items))
