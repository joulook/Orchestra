"""Builders of words and instances for the tests."""
from orchestra.model import KICKOFF, Bounds, End, Event, Instance, Occ, Word

F = frozenset


def gf_word(rounds, answers, end="complete"):
    """rounds: [["A"], ["B", "C"]]; visits counted along; answers: {(node, visit): answer} (default F())."""
    vis, out = {}, []
    for r in rounds:
        occ = []
        for n in r:
            vis[n] = vis.get(n, 0) + 1
            occ.append(Occ(n, vis[n], answers.get((n, vis[n]), F())))
        out.append(occ)
    return Word.of_rounds(out, End(end))


def gf_instance(w, rounds, answers, version="test"):
    """A step-structured instance whose order choice is the rounds' order; answers default to the empty set."""
    vis, order, full = {}, [], {}
    for r in rounds:
        for n in r:
            vis[n] = vis.get(n, 0) + 1
            order.append((n, vis[n]))
            full[(n, vis[n])] = answers.get((n, vis[n]), F())
    return Instance.make(version, w, full, order)


def cr_word(events, end_value, answers=None, cancelled=()):
    """events: [(cause, [occ strings])], cause "kickoff", "n#v" or a tuple of "n#v"; occurrences "n#v"."""
    answers = answers or {}

    def occ(s):
        n, v = s.split("#")
        k = (n, int(v))
        return Occ(n, int(v), answers.get(k, s))

    def key(s):
        n, v = s.split("#")
        return (n, int(v))

    evs = []
    for cause, r in events:
        c = KICKOFF if cause == "kickoff" else (frozenset(key(x) for x in cause) if isinstance(cause, tuple)
                                                else key(cause))
        evs.append(Event(c, tuple(occ(x) for x in r)))
    return Word(tuple(evs), End("complete", end_value), frozenset(key(x) for x in cancelled))


def cr_instance(w, order, answers=None, version="1.15.47"):
    """An event-structured instance with the completion order given as "node#visit" strings."""
    keys = [(s.split("#")[0], int(s.split("#")[1])) for s in order]
    return Instance.make(version, w, answers or {}, keys)
