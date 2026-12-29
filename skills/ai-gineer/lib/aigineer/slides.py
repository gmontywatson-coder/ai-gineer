"""Straight guides: rollers, blocks and pads that let one member slide along another and nothing else.

What a guide does for the thing it carries is two numbers: how far the load moves before anything touches (play), and how far it moves once it does (give). Both are multiplied by how far out the load is
over how far apart the guides stand, so the first question is always spacing, then play, then stiffness.

    Station(...)                    one pair of rollers, or one pad, at one end
    screen(a, b, F, M, spacing, out, allow)   where the load ends up, against what was allowed
    binds(F_drive_offset, spacing, mu)        does it wedge instead of sliding?
"""
import math
from dataclasses import dataclass, field


@dataclass
class Station:
    name: str
    k: float                    # lb/in, the whole way from the member's wall through fastener, body, axle and bearing to the other member
    play: float                 # in, one side, after whatever adjustment it has
    limit_lb: float             # what the weakest rolling or sliding part takes standing still
    mu: float                   # drag as a share of what it presses with
    src: dict = field(default_factory=dict)


def series(*ks):
    """Springs one after the other: the softest one rules, and any missing one means the answer isn't known."""
    if not ks or any(k is None or not math.isfinite(k) or k <= 0 for k in ks):
        raise ValueError("a part of the load's path has no stiffness: it is not known, not rigid")
    return 1.0 / sum(1.0 / k for k in ks)


def cantilever(E, I, L):
    return 3.0 * E * I / L ** 3


def held_both_ends(E, I, L):
    """A short pin through two cheeks, loaded in the middle: ends free to turn, which errs soft."""
    return 48.0 * E * I / L ** 3


def round_I(d):
    return math.pi * d ** 4 / 64.0


def wall_dent(E, t, a):
    """(est) a tube's flat wall pushed in at a pair of screws `a` from its corners: a clamped strip about as long as it is wide."""
    return 16.0 * E * t ** 3 / a ** 2


def screen(a, b, F, M, spacing, out, allow):
    """a: the station nearer the load, b: the other. F through the middle between them, M about it. out: how far from the middle the place is that matters. -> dict; it never says 'verified'."""
    for v in (F, M, spacing, out, allow):
        if not math.isfinite(v):
            raise ValueError("a load or a length is not a number")
    if spacing <= 0 or allow <= 0:
        raise ValueError("spacing and allowance must be over zero")
    fa, fb = F / 2 + M / spacing, F / 2 - M / spacing
    wa, wb = 0.5 + out / spacing, 0.5 - out / spacing
    give = wa * fa / a.k + wb * fb / b.k
    play = abs(wa) * a.play + abs(wb) * b.play
    tot = abs(give) + play
    load = max(abs(fa) / a.limit_lb, abs(fb) / b.limit_lb)
    return dict(near_lb=fa, far_lb=fb, give_in=give, play_in=play, total_in=tot, left_in=allow - tot, sf=1.0 / load if load else math.inf,
                state="outside what was allowed" if tot > allow else "overloaded" if load > 1 else "modeled: needs a loaded trial")


def drag(a, b, F, M, spacing):
    """What it takes to move it, from how hard it presses."""
    return a.mu * abs(F / 2 + M / spacing) + b.mu * abs(F / 2 - M / spacing)


def binds(offset, spacing, mu):
    """The old two-to-one rule, from where it comes: pulled `offset` to one side of its guides, a slide presses its two stations with pull x offset / spacing each, and wedges when their drag eats the pull.
    -> share of the pull the drag eats. 1 or more never moves; a third is where builders start to see it stick and jump."""
    return 2.0 * mu * offset / spacing
