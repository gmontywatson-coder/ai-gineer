"""Toothed belts that move things in a line: lifts, shuttles, extensions. The belt here is an open length clamped to what it moves, not an endless loop between two shafts.

What is different from a rope or a gearbox belt:
- It moves teeth x pitch for each turn, whatever the pulley looks like. No spool that grows, no wraps that cross.
- A tooth pulls because the belt is tight on both sides. The motor's torque is the difference of the two runs; the shaft feels their sum.
- Its ends are clamped by its teeth, and it is set tight once and measured. Room to do that has to be drawn.
"""
import math

MM = 1 / 25.4
HTD5 = dict(pitch_mm=5.0, tooth_mm=2.06, thick_mm=3.80, pld_mm=0.57)        # (maker's drawing) tooth height, all of its thickness, and how far the cords lie outside the pulley's rim
# allowable: what a maker prints for a clamped, moving belt. Two makers differ by two to one for the same size, so the belt is named with its figure.
BELTS = {
    "optibelt OMEGA linear 5M 15": dict(width_mm=15, allow_lb=128.1, breaks_lb=1270.0, EA_lb=67400.0, lb_ft=0.0356, min_teeth=14, back_idler_in=0.984, src="Optibelt data sheet, read 2026-12-29"),
    "optibelt OMEGA HP linear 5M 15": dict(width_mm=15, allow_lb=195.6, breaks_lb=1270.0, EA_lb=67400.0, lb_ft=0.0356, min_teeth=14, back_idler_in=0.984, src="Optibelt data sheet, read 2026-12-29"),
    "generic 5M 15 (Gates table)": dict(width_mm=15, allow_lb=60.2, breaks_lb=1300.0, EA_lb=50800.0, lb_ft=0.040, min_teeth=14, back_idler_in=0.984, src="Gates 102 lb for each inch of width, scaled"),
}
MESH = {3: 0.39, 4: 0.50, 5: 0.59, 6: 0.67, 7: 0.74, 8: 0.80, 9: 0.85, 10: 0.89, 11: 0.92, 12: 0.95, 13: 0.97, 14: 0.99, 15: 1.0}      # (Gates Mectrol, table 3) share of the rating that this many teeth in mesh can pass


def travel_in(teeth, pitch_mm=5.0):
    return teeth * pitch_mm * MM


def pitch_r(teeth, pitch_mm=5.0):
    return travel_in(teeth, pitch_mm) / (2 * math.pi)


def torque(tight, slack, teeth, pitch_mm=5.0):
    return (tight - slack) * pitch_r(teeth, pitch_mm)


def on_shaft(runs):
    """runs: [(tension, angle its pull points to, deg)]. The two runs of a belt that turns back pull the same way, and add."""
    x = sum(t * math.cos(math.radians(a)) for t, a in runs); y = sum(t * math.sin(math.radians(a)) for t, a in runs)
    return math.hypot(x, y)


def tensions(pull, share=0.6):
    """Set tight at `share` of the hardest pull (est: the least that keeps the slack run from going loose, with some over). The motor adds half its pull to one run and takes half off the other when both runs are alike; at the end of the
    stroke one run is short and stiff and nearly all of it lands on the other. -> (set, tightest, slackest) at the worst place"""
    s = share * pull
    return s, s + pull, max(s - 0.5 * pull, 0.0)


def judge(belt, pull, teeth_least, in_mesh, length_in, clamp_teeth, turns_back=(), share=0.6, clamp_need=8):
    """-> dict of the numbers and `problems`, for one belt that carries `pull`."""
    b = BELTS[belt]; s, tight, slack = tensions(pull, share)
    bad = []
    can = b["allow_lb"] * MESH.get(min(int(in_mesh), 15), 0.0)
    if tight > b["allow_lb"]:
        bad.append(f"{tight:.0f} lb on the tight run, {b['allow_lb']:.0f} allowed")
    if pull > can:
        bad.append(f"{int(in_mesh)} teeth in mesh pass {can:.0f} lb, {pull:.0f} asked: it would jump a tooth")
    if teeth_least < b["min_teeth"]:
        bad.append(f"{teeth_least} teeth, {b['min_teeth']} is the smallest pulley its maker allows")
    bad += [f"bent backward over {d:.2f} in, {b['back_idler_in']:.2f} is the least" for d in turns_back if d < b["back_idler_in"]]
    if slack <= 0:
        bad.append("the slack run goes loose under load")
    if clamp_teeth < clamp_need:
        bad.append(f"{clamp_teeth} teeth in the clamp, {clamp_need} asked (est, no maker prints it)")
    return dict(belt=belt, set_lb=round(s, 1), tight_lb=round(tight, 1), slack_lb=round(slack, 1), sf_allow=b["allow_lb"] / tight if tight else math.inf, sf_break=b["breaks_lb"] / tight if tight else math.inf,
                stretch_in=pull * length_in / b["EA_lb"], shaft_lb=tight + slack if slack else 2 * s, lb=b["lb_ft"] * length_in / 12, take_up_in=round(0.0025 * length_in + 0.5 * 5 * MM, 3), problems=bad)


def cascade(up, circuits):
    """Where every stage is, from what each belt is tied to, not from an assumed 'twice'.
    up: how far stage 1 has risen. circuits: for each further stage k (2, 3, ..): the member its return run is tied to (0 is the frame). A belt that goes round stage k-1 and is tied to member a moves stage k by  2 z[k-1] - z[a]."""
    z = [0.0, up]
    for a in circuits:
        z.append(2 * z[-1] - z[a])
    return z


def free_order(S, drags, weights):
    """One belt or rope through every stage leaves the order to whichever stage slides easiest. -> the stages in the order they go up, and whether that order could change with drags 30% either way."""
    n = len(S); need = [d + w for d, w in zip(drags, weights)]
    order = sorted(range(n), key=lambda k: need[k])
    lo = [w + 0.7 * d for d, w in zip(drags, weights)]; hi = [w + 1.3 * d for d, w in zip(drags, weights)]
    sure = all(hi[order[i]] < lo[order[i + 1]] for i in range(n - 1))
    return dict(order=order, sure=sure)


def lift_work(masses_lb, rises_in):
    """in-lb to raise each mass by its own rise. No drive does it for less."""
    return sum(m * r for m, r in zip(masses_lb, rises_in))


# ---- solids, in inches like every other part here
def pulley(teeth, width_in, bore_solid=None, flange=0.055, hub=(0.0, 0.0), p=HTD5):
    """Axis on z, its belt's middle at z = 0. Grooves as round-bottomed cuts of the tooth's size (the rack form is the cutter maker's own)."""
    from build123d import Cylinder, Pos, extrude, Circle, Align
    ro = pitch_r(teeth, p["pitch_mm"]) - p["pld_mm"] * MM; w = width_in; dt = p["tooth_mm"] * MM
    sk = Circle(ro)
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        sk = sk - Pos((ro - dt + 0.061) * math.cos(a), (ro - dt + 0.061) * math.sin(a)) * Circle(0.061) - Pos((ro + 0.016) * math.cos(a), (ro + 0.016) * math.sin(a)) * Circle(0.057)
    s = Pos(0, 0, -w / 2) * extrude(sk, w)
    if flange:
        for z in (-w / 2 - flange, w / 2):
            s = s + Pos(0, 0, z) * Cylinder(ro + 0.094, flange, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if hub[0]:
        s = s + Pos(0, 0, w / 2 + flange) * Cylinder(hub[0], hub[1], align=(Align.CENTER, Align.CENTER, Align.MIN))
    if bore_solid is not None:
        s = s - bore_solid
    return s.solids()[0]


def band(teeth, p=HTD5):
    """How far the belt's inside (its teeth's tips) and its back stand from a pulley's middle, in."""
    r = pitch_r(teeth, p["pitch_mm"])
    return r - (p["pld_mm"] + p["tooth_mm"]) * MM, r - p["pld_mm"] * MM + (p["thick_mm"] - p["tooth_mm"]) * MM
