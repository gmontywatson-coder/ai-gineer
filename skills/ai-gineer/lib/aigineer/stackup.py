"""Tolerance stack-ups: follow a chain of dimensions across parts and check the result against what the design
actually needs (a gear center distance band, a running gap above zero, a shaft end float). Inches.

The point is cost as much as fit. Every tolerance on a drawing is a price: a part that needs +/-0.001 instead of
+/-0.005 costs roughly twice as much to machine and inspect (references/drawings.md). So a stack does three jobs:
1. Says whether the chain meets the need, worst case and statistically (RSS).
2. Names the dimension that drives it, so the fix lands there and nowhere else.
3. Allocates: the loosest standard tolerance each made dimension can take while the chain still meets the need.
   Usually that loosens most of them. A tolerance tighter than its process holds for free needs a stack behind it.
And it doubts the setup before it tightens anything: when the nominal sits off-center in the need band, moving
the nominal is free and tightening is not; when one dimension drives the stack, a design change that takes it out
of the chain (locate both features from one datum, in one setup, or let a slot or shim absorb it) beats a tight
tolerance.

Usage:
    from aigineer.stackup import Dim, stack
    s = stack("idler mesh center distance", need=(1.2500, 1.2560), dims=[
        Dim("housing bore A to bore B", 1.2530, 0.005, process="cnc_mill", part="C-01"),
        Dim("bearing A radial play", 0.0, 0.0004, fixed=True, src="6800 normal clearance (catalog)"),
        Dim("bearing B radial play", 0.0, 0.0004, fixed=True, src="6800 normal clearance (catalog)"),
    ])
    m.stack(s)          # on a Module: fails and reviews go to the gate and the report
    print(s.report())

Dim(sign=-1) subtracts. tol is symmetric (+/-); for a lopsided band give lo= and hi= offsets. fixed=True is a
bought part or a standard you cannot change (bearing clearance, catalog stock): it stays out of allocation.
RSS assumes each dimension is centered and its tolerance is about 3 sigma; with fewer than 4 contributors, or
processes that drift (tool wear, prints that shrink), trust the worst case.
"""
import math
from dataclasses import dataclass, field

from .standards import PROCESS

# Standard tolerance steps (in, +/-) from loose to tight, and relative machining cost (est trend, from a
# classic tolerance-cost study as cited in references/drawings.md; +/-0.030 = 1x). A trend, not a quote.
STEPS = (0.030, 0.015, 0.010, 0.005, 0.002, 0.001, 0.0005, 0.0002, 0.0001)
COST = {0.030: 1.0, 0.015: 1.2, 0.010: 1.4, 0.005: 2.0, 0.002: 3.0, 0.001: 4.0, 0.0005: 7.0, 0.0002: 12.0,
        0.0001: 24.0}


def cost_of(tol):
    """Relative cost of holding +/-tol (est): log interpolation between the steps."""
    if tol >= STEPS[0]:
        return 1.0
    for a, b in zip(STEPS, STEPS[1:]):
        if b <= tol <= a:
            t = (math.log(a) - math.log(tol)) / (math.log(a) - math.log(b))
            return COST[a] * (COST[b] / COST[a]) ** t
    return COST[STEPS[-1]] * STEPS[-1] / tol


def free_tol(process):
    """What the process holds at no premium (standards.PROCESS tol), or None."""
    tols = [PROCESS.get(p.strip(), {}).get("tol") for p in (process or "").split("+")]
    tols = [t for t in tols if t]
    return max(tols) if tols else None


@dataclass
class Dim:
    name: str
    nominal: float
    tol: float = None            # symmetric +/-; or give lo/hi
    lo: float = None             # offset below nominal (negative or zero), e.g. -0.0005
    hi: float = None             # offset above nominal, e.g. +0.0002
    sign: int = 1                # +1 adds, -1 subtracts
    process: str = ""            # PROCESS key: sets the free tolerance and the cost
    part: str = ""               # part number that carries the dimension (for the drawing callout)
    fixed: bool = False          # bought or standard: not allocated
    src: str = ""

    def __post_init__(self):
        if self.tol is not None and self.lo is None and self.hi is None:
            self.lo, self.hi = -abs(self.tol), abs(self.tol)
        if self.lo is None or self.hi is None:
            raise ValueError(f"{self.name}: give tol= or both lo= and hi=")

    @property
    def mean(self):
        return self.nominal + (self.lo + self.hi) / 2.0

    @property
    def half(self):
        return (self.hi - self.lo) / 2.0


@dataclass
class Stack:
    name: str
    dims: list
    need: tuple                  # (min, max) the result must stay inside; None on a side = no limit
    why: str = ""
    lines: list = field(default_factory=list)
    fails: list = field(default_factory=list)
    reviews: list = field(default_factory=list)
    alloc: dict = field(default_factory=dict)   # dim name -> suggested +/- tolerance

    # results
    nominal: float = 0.0
    wc: tuple = (0.0, 0.0)
    rss: tuple = (0.0, 0.0)
    driver: str = ""

    def report(self):
        return "\n".join([f"Stack: {self.name}"] + [f"  {x}" for x in self.lines])


def _fmt(x):
    return f"{x:.4f}"


def stack(name, dims, need, why="", method="worst"):
    """Run a stack. need = (min, max). method: 'worst' (default) or 'rss' sets which result must pass for the
    allocation; both are always reported."""
    s = Stack(name, list(dims), tuple(need), why)
    mean = sum(d.sign * d.mean for d in dims)
    halfs = [d.half for d in dims]
    wc_half = sum(halfs)
    rss_half = math.sqrt(sum(h * h for h in halfs))
    s.nominal = sum(d.sign * d.nominal for d in dims)
    s.wc = (mean - wc_half, mean + wc_half)
    s.rss = (mean - rss_half, mean + rss_half)
    lo_need, hi_need = need
    var = [h * h for h in halfs]
    tot = sum(var) or 1.0
    order = sorted(range(len(dims)), key=lambda i: -var[i])
    s.driver = dims[order[0]].name
    s.lines.append(f"need {_fmt(lo_need) if lo_need is not None else '-'} to "
                   f"{_fmt(hi_need) if hi_need is not None else '-'}" + (f" ({why})" if why else ""))
    s.lines.append(f"mean {_fmt(mean)}; worst case {_fmt(s.wc[0])} to {_fmt(s.wc[1])}; "
                   f"RSS {_fmt(s.rss[0])} to {_fmt(s.rss[1])}")
    for i in order:
        d = dims[i]
        free = free_tol(d.process)
        tag = "fixed" if d.fixed else (f"{d.process} holds +/-{free:g} free" if free else "no process given")
        s.lines.append(f"- {d.name}: {'+' if d.sign > 0 else '-'}{_fmt(d.nominal)} {d.lo:+.4f}/{d.hi:+.4f} "
                       f"({var[i] / tot * 100:.0f}% of RSS; {tag})" + (f" [{d.src}]" if d.src else ""))

    def inside(a, b):
        return (lo_need is None or a >= lo_need - 1e-9) and (hi_need is None or b <= hi_need + 1e-9)

    wc_ok, rss_ok = inside(*s.wc), inside(*s.rss)
    if not wc_ok and not rss_ok:
        s.fails.append(f"{name}: fails even statistically (RSS {_fmt(s.rss[0])}..{_fmt(s.rss[1])} vs need "
                       f"{lo_need}..{hi_need}). Driver: {s.driver}")
    elif not wc_ok:
        s.reviews.append(f"{name}: passes RSS but not worst case. Fine for a run of parts with centered processes; "
                         f"not for a one-off or few contributors ({len(dims)} here). Driver: {s.driver}")

    # 1. centering: moving the nominal is free
    if lo_need is not None and hi_need is not None:
        mid = (lo_need + hi_need) / 2.0
        off = mean - mid
        band = (hi_need - lo_need) / 2.0
        if band > 0 and abs(off) > 0.25 * band:
            s.reviews.append(f"{name}: the mean sits {off:+.4f} from the middle of the need band. Move a nominal "
                             f"(free) before you tighten anything (costs money)")
    # 2. one driver: change the design, not the tolerance
    if var[order[0]] / tot > 0.6 and len(dims) > 1 and not dims[order[0]].fixed:
        s.lines.append(f"  driver {s.driver} carries {var[order[0]] / tot * 100:.0f}% of the stack: first ask whether "
                       "the design can take it out of the chain (same datum, same setup, a slot or shim that "
                       "absorbs it) before tightening it")
    # 3. allocation: loosest standard step per adjustable dim that still meets the need
    adj = [d for d in dims if not d.fixed]
    if adj and lo_need is not None and hi_need is not None:
        mid = (lo_need + hi_need) / 2.0
        room = (hi_need - lo_need) / 2.0 - abs(mean - mid)
        fixed_h = [d.half for d in dims if d.fixed]
        if room <= (sum(fixed_h) if method == "worst" else math.sqrt(sum(h * h for h in fixed_h))):
            s.fails.append(f"{name}: the fixed parts alone use up the band; no tolerance on the made parts can fix "
                           "it. Change the design (other bearing class, an adjustable feature) or the need")
        else:
            # equal-cost-weighted scaling: start every adjustable dim at its free tolerance, then tighten the most
            # stack-sensitive steps one at a time until it fits.
            cur = {d.name: (free_tol(d.process) or d.half) for d in adj}

            def total(c):
                hs = [c[d.name] if not d.fixed else d.half for d in dims]
                return sum(hs) if method == "worst" else math.sqrt(sum(h * h for h in hs))
            guard = 0
            while total(cur) > room + 1e-12 and guard < 100:
                guard += 1
                cand = max(adj, key=lambda d: cur[d.name])
                nxt = [t for t in STEPS if t < cur[cand.name] - 1e-12]
                if not nxt:
                    break
                cur[cand.name] = nxt[0]
            s.alloc = cur
            cost_now = sum(cost_of(d.half) for d in adj)
            cost_new = sum(cost_of(cur[d.name]) for d in adj)
            s.lines.append("loosest tolerances that still pass (" + method + "): " +
                           ", ".join(f"{d.name} +/-{cur[d.name]:g} (now +/-{d.half:g})" for d in adj) +
                           f"; relative cost {cost_new:.1f} vs {cost_now:.1f} now (est)")
            for d in adj:
                free = free_tol(d.process)
                if free and d.half < free - 1e-12 and cur[d.name] >= free - 1e-12:
                    s.reviews.append(f"{name}: {d.name} is held to +/-{d.half:g} but the stack passes at the "
                                     f"process's free +/-{free:g}. Loosen it")
    return s
