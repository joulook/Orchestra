"""Enumeration of workflows within bounds, each isomorphism class once.

Canonical form. Two workflows are isomorphic iff a bijection of node names maps one onto the other: edges with
their conditions, group membership (explicit groups up to renaming of group names), group and default rules, entry
nodes and router labels. Conditions, keywords and labels are not renamed (they are part of the structure). The
canonical form is the encoding that is lexicographically least over all n! node orders, with nodes renamed n0..n{k-1}
in that order and explicit groups renamed g0, g1, ... in the order of their encoded edge sets. It is a complete
invariant: equal forms iff isomorphic (the encoding determines the workflow up to renaming, and the minimum over all
orders is the same for every member of a class). Cost: n! encodings per workflow; meant for n <= 6.

Soundness for conformance rests on one assumption, stated per adapter and checkable with `renaming_check`: the
engine and every reading treat node names as opaque within the fragment (names that the engine interprets are
rejected by the adapter's validity rules).
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Callable, Iterable, Iterator

from .model import ALL, ANY, DEFAULT, Edge, Workflow


def _encode(w: Workflow, order: tuple) -> tuple:
    """Encoding under a node order: edges (source, target, condition, group key, set bit), where the group key is
    () for the group named after the target (unset edges and explicit ones of that name) and otherwise the sorted
    (source, condition) pairs of the group's edges; per node its activation; per explicit group its rule; entry
    nodes; router labels."""
    p = {n: i for i, n in enumerate(order)}
    gkey = {}
    for n in w.nodes:
        for g, (es, _, _, _) in w.group_parts(n).items():
            gkey[(n, g)] = () if g == n else tuple(sorted((p[e.src], repr(e.cond)) for e in es))
    edges = tuple(sorted((p[e.src], p[e.dst], repr(e.cond), gkey[(e.dst, w.group_of(e))], e.group is not None)
                         for e in w.edges))
    rules = []
    for n in w.nodes:
        if w.incoming(n):
            rules.append((p[n], (0,), w.rule(n, DEFAULT)))
        for g, (es, ex, xr, _) in w.group_parts(n).items():
            if ex:
                rules.append((p[n], (1, gkey[(n, g)]), xr))
    entry = tuple(sorted(p[n] for n in w.entry))
    labels = tuple(sorted((p[r], ls) for r, ls in w.labels))
    return (len(w.nodes), edges, tuple(sorted(rules)), entry, labels)


def canonical(w: Workflow) -> tuple[Workflow, tuple]:
    """Returns (canonical workflow, its encoding)."""
    best, best_order = None, None
    for order in itertools.permutations(w.nodes):
        enc = _encode(w, order)
        if best is None or enc < best:
            best, best_order = enc, order
    # explicit groups not named after their target are renamed g0, g1, ... in the order of their encoded edge sets,
    # so that group names do not distinguish isomorphic workflows
    keys = sorted({e[3] for e in best[1] if e[3] != ()})
    gname = {k: f"g{i}" for i, k in enumerate(keys)}

    def name(d, gk):
        return f"n{d}" if gk == () else gname[gk]
    edges = [Edge(f"n{s}", f"n{d}", _cond_of(w, best_order, s, d, c), name(d, gk) if explicit else None)
             for s, d, c, gk, explicit in best[1]]
    rules = []
    for n, what, r in best[2]:
        if r == ALL:
            continue  # "all" is the default rule and is not stored
        rules.append((f"n{n}", DEFAULT if what == (0,) else name(n, what[1]), r))
    cw = Workflow.make([f"n{i}" for i in range(best[0])], edges, rules, [f"n{i}" for i in best[3]],
                       [(f"n{r}", ls) for r, ls in best[4]])
    return cw, best


def _cond_of(w: Workflow, order, s, d, c_repr):
    """The condition object of the edge between positions s and d of `order` whose repr is c_repr."""
    for e in w.edges:
        if e.src == order[s] and e.dst == order[d] and repr(e.cond) == c_repr:
            return e.cond
    raise AssertionError("edge lost in canonicalisation")


def _structure(w: Workflow, p: dict) -> tuple:
    """W's structure with node names mapped by p, as sets and multisets (no sorting, no group names): the edge
    multiset with set bits; per node its activation and the set of its groups, each (named after the node, multiset
    of (source, condition, set bit), explicit rule); the entry set; the router labels. Written independently of `_encode` so that the test of the canonical form does not
    share its encoding."""
    from collections import Counter
    edges = frozenset(Counter((p[e.src], p[e.dst], repr(e.cond), e.group is not None) for e in w.edges).items())
    groups = frozenset(
        (p[n], w.rule(n, DEFAULT) if w.incoming(n) else None,
         frozenset((g == n, frozenset(Counter((p[e.src], repr(e.cond), e.group is not None) for e in es).items()),
                    xr if ex else None)
                   for g, (es, ex, xr, _) in w.group_parts(n).items()))
        for n in w.nodes)
    return edges, groups, frozenset(p[n] for n in w.entry), frozenset((p[r], tuple(ls)) for r, ls in w.labels)


def isomorphic(a: Workflow, b: Workflow) -> bool:
    """Brute force over all bijections, independent of `_encode` and `canonical`."""
    if len(a.nodes) != len(b.nodes) or len(a.edges) != len(b.edges):
        return False
    target = _structure(b, {n: n for n in b.nodes})
    return any(_structure(a, dict(zip(a.nodes, perm))) == target for perm in itertools.permutations(b.nodes))


@dataclass
class Space:
    """Bounds of an enumerated space.
    nodes: number of nodes; conds: the conditions an edge may carry (None = unconditional);
    self_loops: allow n -> n; max_edges: cap on |E|; node_rules: rules a default group of >= 2 edges may take;
    explicit_groups: split the incoming edges of at most one node into two named groups (rules from node_rules);
    entry: "sources" (no entry point) or "single" (each node as the entry point, and no entry point);
    reachable: every node reachable from the starts; one_cond_kind_per_node: out-edges of a node all conditional or
    all unconditional."""
    nodes: int = 3
    conds: tuple = (None,)
    self_loops: bool = False
    max_edges: int | None = None
    node_rules: tuple = (ALL,)
    explicit_groups: bool = False
    entry: str = "sources"
    label_sets: tuple = ()        # router alphabets a node may take (each node: none or one of these)
    reachable: bool = True
    one_cond_kind_per_node: bool = False

    def describe(self) -> str:
        """The space's bounds on one line, for scope lines."""
        return (f"nodes={self.nodes} conds={[repr(c) for c in self.conds]} self_loops={self.self_loops} "
                f"max_edges={self.max_edges} node_rules={list(self.node_rules)} explicit_groups={self.explicit_groups} "
                f"entry={self.entry} label_sets={list(self.label_sets)} reachable={self.reachable} one_cond_kind_per_node={self.one_cond_kind_per_node}")


@dataclass
class EnumStats:
    """Counts of one enumeration: generated, filtered, duplicate, unique and rejected workflows."""
    raw: int = 0                  # distinct labelled workflows before the reduction (after the structural filters)
    duplicates: int = 0           # labelled workflows the generator produced more than once (not counted in raw)
    filtered: int = 0             # generated but dropped by structural filters (reachability, cond kinds)
    unique: int = 0               # isomorphism classes
    rejected: int = 0             # classes rejected by the adapter's validity rules
    rejections: dict = field(default_factory=dict)
    rejected_ids: list = field(default_factory=list)  # (canonical encoding, reason) of every rejected class

    def line(self) -> str:
        """The counts on one line, with the reduction factor of the isomorphism reduction."""
        red = f"{self.raw / self.unique:.2f}x" if self.unique else "-"
        return (f"generated {self.raw}, isomorphism classes {self.unique} (reduction {red}), "
                f"rejected {self.rejected}, accepted {self.unique - self.rejected}, filtered {self.filtered}, "
                f"generator duplicates {self.duplicates}")


def _reachable(w: Workflow) -> bool:
    """Whether every node is reachable from the start nodes."""
    seen, todo = set(w.starts()), list(w.starts())
    while todo:
        n = todo.pop()
        for e in w.outgoing(n):
            if e.dst not in seen:
                seen.add(e.dst)
                todo.append(e.dst)
    return seen == set(w.nodes)


def _raw(space: Space) -> Iterator[Workflow]:
    """All labelled workflows of the space on nodes v0..v{n-1}, before filters and the isomorphism reduction."""
    names = [f"v{i}" for i in range(space.nodes)]
    pairs = [(a, b) for a in names for b in names if a != b or space.self_loops]
    maxe = len(pairs) if space.max_edges is None else space.max_edges
    for k in range(0, maxe + 1):  # zero edges included: every node is a source
        for es in itertools.combinations(pairs, k):
            for conds in itertools.product(space.conds, repeat=k):
                edges = [Edge(a, b, c) for (a, b), c in zip(es, conds)]
                for w in _with_rules(names, edges, space):
                    for w2 in _with_labels(w, space):
                        yield from _with_entry(w2, space)


def _with_rules(names, edges, space: Space):
    """The workflows over these edges with every choice of node rules for nodes with two or more incoming edges,
    and, with explicit_groups, every split of one such node's incoming edges into two named groups."""
    multi = [n for n in names if sum(1 for e in edges if e.dst == n) >= 2]
    for rs in itertools.product(space.node_rules, repeat=len(multi)):
        rules = [(n, DEFAULT, r) for n, r in zip(multi, rs) if r != ALL]
        yield Workflow.make(names, edges, rules)
        if space.explicit_groups:
            # each unordered split {g1, complement} of n's incoming edges once (the mask and its complement give the
            # same split), with every pair of group rules
            for n, rn in zip(multi, rs):
                if rn != ALL:
                    continue  # the split replaces n's default group, so n's default rule is not varied with it
                inc = [e for e in edges if e.dst == n]
                seen = set()
                for mask in range(1, 2 ** len(inc) - 1):
                    g1 = frozenset(i for i in range(len(inc)) if mask >> i & 1)
                    key = frozenset([g1, frozenset(range(len(inc))) - g1])
                    if key in seen:
                        continue
                    seen.add(key)
                    for r1, r2 in itertools.product(space.node_rules, repeat=2):
                        es2 = [e for e in edges if e.dst != n] + [
                            Edge(e.src, e.dst, e.cond, "a" if i in g1 else "b") for i, e in enumerate(inc)]
                        rr = [x for x in rules if x[0] != n] + [(n, "a", r1), (n, "b", r2)]
                        yield Workflow.make(names, es2, rr)


def _with_labels(w: Workflow, space: Space):
    """The workflow with every assignment of a router alphabet (or none) to each node."""
    if not space.label_sets:
        yield w
        return
    for choice in itertools.product((None,) + tuple(space.label_sets), repeat=len(w.nodes)):
        yield Workflow.make(w.nodes, w.edges, w.rules, w.entry,
                            [(n, ls) for n, ls in zip(w.nodes, choice) if ls is not None])


def _with_entry(w: Workflow, space: Space):
    """The workflow without an entry point (if it has sources) and, for entry "single", with each node as entry."""
    if space.entry in ("sources", "single") and w.sources():
        yield w
    if space.entry == "single":
        for n in w.nodes:
            yield Workflow.make(w.nodes, w.edges, w.rules, [n], w.labels)


def enumerate_space(space: Space, validity: Callable[[Workflow], str | None] = lambda w: None,
                    stats: EnumStats | None = None) -> Iterator[Workflow]:
    """Yields one canonical workflow per isomorphism class that passes the structural filters and the adapter's
    validity rule. `stats` is filled in as the generator runs."""
    stats = stats if stats is not None else EnumStats()
    seen, labelled = set(), set()
    for w in _raw(space):
        if space.reachable and not _reachable(w):
            stats.filtered += 1
            continue
        if space.one_cond_kind_per_node and any(
                len({e.cond is None for e in w.outgoing(n)}) > 1 for n in w.nodes):
            stats.filtered += 1
            continue
        # the encoding under the identity order detects labelled duplicates of the generator before the n! search
        ident = _encode(w, w.nodes)
        if ident in labelled:
            stats.duplicates += 1
            continue
        labelled.add(ident)
        stats.raw += 1
        cw, enc = canonical(w)
        if enc in seen:
            continue
        seen.add(enc)
        stats.unique += 1
        why = validity(cw)
        if why:
            stats.rejected += 1
            stats.rejections[why] = stats.rejections.get(why, 0) + 1
            stats.rejected_ids.append((enc, why))
            continue
        yield cw


def renaming_check(w: Workflow, run: Callable[[Workflow], "object"], perms: int = 3, seed: int = 0) -> list:
    """The name-opacity check behind the reduction: `run(workflow)` returns the engine's Word for a fixed choice
    policy expressed without node names (e.g. always the first option); the word of each random renaming, renamed
    back, must equal the word of w. Returns the renamings (as maps) whose words differ; empty if the check passes.
    The new names also permute the lexicographic order of the nodes, which is where name dependence shows."""
    import random
    rnd = random.Random(seed)
    ref = run(w)
    bad = []
    for _ in range(perms):
        perm = list(w.nodes)
        rnd.shuffle(perm)
        m = {n: f"x{j}" for j, n in enumerate(perm)}
        inv = {v: k for k, v in m.items()}
        if run(w.rename(m)).rename(inv) != ref:
            bad.append(m)
    return bad


if __name__ == "__main__":
    # Measures the reduction on a few spaces: python -m orchestra.enumerate
    import time
    from .model import kw as _kw
    spaces = {
        "3 nodes, unconditional, self loops, rules all/any, entry single": Space(
            nodes=3, self_loops=True, node_rules=(ALL, ANY), entry="single"),
        "3 nodes, conds {none, kw c}, no self loops, explicit groups": Space(
            nodes=3, conds=(None, _kw("c")), node_rules=(ALL, ANY), explicit_groups=True),
        "4 nodes, unconditional, no self loops, rules all/any": Space(nodes=4, node_rules=(ALL, ANY)),
        "4 nodes, conds {none, kw c}, at most 4 edges": Space(nodes=4, conds=(None, _kw("c")), max_edges=4),
    }
    for name, sp in spaces.items():
        st, t = EnumStats(), time.time()
        n = sum(1 for _ in enumerate_space(sp, stats=st))
        print(f"{name}: {st.line()}; {time.time() - t:.1f} s")
