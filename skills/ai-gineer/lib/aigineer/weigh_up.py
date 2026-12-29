"""Choosing between ways to build the same thing.

1. Write down what the thing has to do, then list ways to do it: the one you would buy, one you would make, the plain one, and one aimed at what goes wrong.
2. Throw out only what can't do the job, or can't be made in the time, with the tools and the money there are. Say what threw it out. A way with a number missing is not thrown out and not chosen: it is asked about.
3. Of what is left, drop a way only when another is as good or better at everything.
4. Weigh the rest by what this builder is after. No points for looking clever, for being made in-house, or for the maker's name.
5. Say what would turn the choice round.

    Way(id, parts of the choice, figures{name: number}, tools{...}, open=[what nobody has measured])
    pick(ways, gates, wants, have)
"""
import math
from dataclasses import dataclass, field


@dataclass
class Way:
    id: str
    choice: dict
    figures: dict
    tools: frozenset = frozenset()
    fails: list = field(default_factory=list)      # a hard check it fails, in words: strength, clash, reach, rules
    open: list = field(default_factory=list)       # what only a trial can say
    note: str = ""


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def gate(w, gates, have):
    """gates: {figure: ("most" | "least", value)}. -> (reasons it is out, figures it lacks)"""
    out, lack = list(w.fails), []
    miss = sorted(set(w.tools) - set(have))
    if miss:
        out.append("needs " + ", ".join(miss))
    for k, (way, lim) in gates.items():
        v = w.figures.get(k)
        if not _num(v):
            lack.append(k)
        elif (v > lim if way == "most" else v < lim):
            out.append(f"{k.replace('_', ' ')} {v:g}, {'at most' if way == 'most' else 'at least'} {lim:g}")
    return out, lack


def _r(x):
    """12 significant digits: 0.1 + 0.2 and 0.3 are the same figure, and "the same" stays the same for every pair compared"""
    return float(f"{x:.12g}")


def better_all_round(a, b, sense):
    d = [(_r(a.figures[k]) - _r(b.figures[k])) * (1 if s == "low" else -1) for k, s in sense.items()]
    return all(x <= 0 for x in d) and any(x < 0 for x in d)


def pick(ways, gates, wants, have, sense=None, worth=None):
    """wants(way) -> points, higher is better, in whatever the thing is for. sense: {figure: "low" | "high"} for the all-round comparison.
    -> dict(chosen, ranked, out, asked, beaten): chosen is None when nothing passes, and `out` says why for each."""
    ids = [w.id for w in ways]
    if len(set(ids)) != len(ids):
        raise ValueError("two ways share a name")
    out, asked, left = {}, {}, []
    for w in ways:
        no, lack = gate(w, gates, have)
        if no:
            out[w.id] = no
        elif lack or any(not _num(w.figures.get(k)) for k in (sense or {})):
            asked[w.id] = lack or [k for k in sense if not _num(w.figures.get(k))]
        else:
            left.append(w)
    beaten = {}
    if sense:
        for a in left:
            b = next((b for b in left if b is not a and better_all_round(b, a, sense)), None)
            if b:
                beaten[a.id] = b.id
    # a way that another matches or beats at everything is never chosen, whatever it scores: sense has to hold every figure that wants() counts
    frontier = [(wants(w), w) for w in left if w.id not in beaten]
    if any(not _num(score) for score, w in frontier):
        raise ValueError("missing or nonfinite score")
    rk = sorted(frontier, key=lambda q: (-q[0], q[1].id))
    return dict(chosen=rk[0][1].id if rk else None, ranked=[(w.id, round(p, 4)) for p, w in rk], out=out, asked=asked, beaten=beaten,
                lead=round(rk[0][0] - rk[1][0], 4) if len(rk) > 1 else None)


def turns_on(ways, gates, wants, have, name, figure, factors=(0.5, 0.7, 1.4, 2.0), **k):
    """How much one figure of one way has to be off before another way is chosen. None: not within these factors."""
    base = pick(ways, gates, wants, have, **k)["chosen"]
    import copy
    for f in sorted(factors, key=lambda q: abs(math.log(q))):
        ws = copy.deepcopy(ways)
        for w in ws:
            if w.id == name:
                w.figures[figure] *= f
        got = pick(ws, gates, wants, have, **k)["chosen"]
        if got != base:
            return dict(factor=f, then=got)
    return None
