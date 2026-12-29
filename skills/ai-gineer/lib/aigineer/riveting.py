"""Permanent joints in thin sheet and tube: blind rivets, and the rivet nuts that let a part come off again.

A rivet is chosen by the stack it has to clamp, not by its diameter. Every rivet has a range of grip it was made for: thinner and it never pulls tight, thicker and its tail has nothing to form with.
Tubes come thick and thin, so the whole range the stack can have must lie inside the range the rivet takes.

    s = stack([("gusset", 0.125, 0.004), ("tube wall", 0.0625, 0.004)])
    r = choose(s, dia=0.1875)                  -> dict(rivet=..., why=..., turned_down=[...])
    group([(x, y), ...], Fx, Fy, M)            -> the most loaded rivet's share
    check(r["rivet"], share, sheets, edge)     -> rows with safety factors: shear, the sheet's bearing, tear-out
    order(steps, reach)                        -> can the tool still get at each rivet when its turn comes?

Figures come from the makers' tables they name. Strengths are the makers' ultimate figures for one rivet pulled once: a joint that shakes needs the reserve `RESERVE` asks.
"""
import math

RESERVE = 2.0                                       # (judgement) over the maker's ultimate, for a joint that shakes; test a coupon before going lower
MAKER = "McMaster-Carr"
_cols = "id dia grip_lo grip_hi length hole_lo hole_hi head_d head_h shear_lb tension_lb kind"
# (vendor's list, read 2026-12-29; other makers print 315 to 380 lb for the same 3/16 steel-mandrel rivet, so its shear is taken at the lowest of them)
_rows = [
    ("97447A030", 0.15625, 0.063, 0.125, 0.275, 0.160, 0.164, 0.328, 0.050, 190, 230, "aluminum, aluminum mandrel"), ("97447A032", 0.15625, 0.126, 0.187, 0.338, 0.160, 0.164, 0.328, 0.050, 190, 230, "aluminum, aluminum mandrel"),
    ("97447A035", 0.15625, 0.188, 0.250, 0.400, 0.160, 0.164, 0.328, 0.050, 190, 230, "aluminum, aluminum mandrel"), ("97447A045", 0.1875, 0.063, 0.125, 0.300, 0.192, 0.196, 0.393, 0.063, 260, 320, "aluminum, aluminum mandrel"),
    ("97447A050", 0.1875, 0.126, 0.250, 0.425, 0.192, 0.196, 0.393, 0.063, 260, 320, "aluminum, aluminum mandrel"), ("97447A055", 0.1875, 0.251, 0.375, 0.550, 0.192, 0.196, 0.393, 0.063, 260, 320, "aluminum, aluminum mandrel"),
    ("97517A030", 0.15625, 0.031, 0.125, 0.300, 0.160, 0.164, 0.328, 0.043, 260, 350, "aluminum, steel mandrel"), ("97517A032", 0.15625, 0.126, 0.187, 0.362, 0.160, 0.164, 0.328, 0.043, 260, 350, "aluminum, steel mandrel"),
    ("97517A035", 0.15625, 0.188, 0.250, 0.425, 0.160, 0.164, 0.328, 0.043, 260, 350, "aluminum, steel mandrel"), ("97517A045", 0.1875, 0.063, 0.125, 0.325, 0.192, 0.196, 0.394, 0.053, 315, 500, "aluminum, steel mandrel"),
    ("97517A050", 0.1875, 0.188, 0.250, 0.450, 0.192, 0.196, 0.394, 0.053, 315, 500, "aluminum, steel mandrel"), ("97517A055", 0.1875, 0.313, 0.375, 0.575, 0.192, 0.196, 0.394, 0.053, 315, 500, "aluminum, steel mandrel"),
    ("97525A485", 0.1875, 0.063, 0.125, 0.300, 0.192, 0.196, 0.393, 0.051, 950, 1200, "stainless"), ("97525A490", 0.1875, 0.126, 0.250, 0.425, 0.192, 0.196, 0.393, 0.051, 950, 1200, "stainless"),
    ("97525A458", 0.15625, 0.126, 0.187, 0.362, 0.160, 0.164, 0.312, 0.050, 650, 820, "stainless"), ("97525A465", 0.15625, 0.188, 0.250, 0.400, 0.160, 0.164, 0.328, 0.043, 650, 820, "stainless"),
]
RIVETS = [dict(zip(_cols.split(), r), maker=MAKER) for r in _rows]
# a rivet nut's thread turns with the screw once its hole has worn: a joint that comes apart often wants a tapped plate, a captive nut or a through bolt instead. (maker's averages, Böllhoff, #10-32, in thicker and harder sheet than FRC tube)
RIVET_NUT = {"steel": dict(tension_lb=1085, shear_lb=748, spin_inlb=45, set_inlb=23, hole=(0.251, 0.256), grip=(0.010, 0.230)), "aluminum": dict(tension_lb=617, shear_lb=374, spin_inlb=25, set_inlb=12, hole=(0.251, 0.256), grip=(0.010, 0.230))}
NOSE = dict(dia=0.75, long=3.0, tilt=0.0)           # (est) a hand riveter's nose and the hand behind it, as a cylinder over the head
BEARING_ULT = {"6061-T6": 88000.0, "5052-H32": 60000.0, "7075-T6": 135000.0}      # psi, sheet pressed by a pin two diameters from an edge (handbook)
SHEAR_ULT = {"6061-T6": 30000.0, "5052-H32": 20000.0, "7075-T6": 48000.0}


def stack(layers):
    """layers: [(name, thickness, tolerance)] that the rivet clamps, and only those: a tube gives one wall, not the hollow and the far wall too."""
    t = sum(q[1] for q in layers); d = sum(q[2] for q in layers)
    return dict(nominal=t, lo=t - d, hi=t + d, layers=[q[0] for q in layers])


def choose(s, dia=0.1875, kind=None, table=None, hole=None):
    """The rivet whose range takes the whole stack, thinnest to thickest. None fits: rivet=None, and what each lacked."""
    ok, no = [], []
    for r in table or RIVETS:
        if abs(r["dia"] - dia) > 1e-3 or (kind and kind != r["kind"]):
            continue
        if s["lo"] < r["grip_lo"] - 1e-9 or s["hi"] > r["grip_hi"] + 1e-9:
            no.append((r["id"], f"takes {r['grip_lo']:.3f} to {r['grip_hi']:.3f}, the stack is {s['lo']:.4f} to {s['hi']:.4f}"))
        elif hole and not r["hole_lo"] - 1e-9 <= hole <= r["hole_hi"] + 1e-9:
            no.append((r["id"], f"wants a hole of {r['hole_lo']:.3f} to {r['hole_hi']:.3f}, drawn {hole:.3f}"))
        else:
            ok.append(r)
    if not ok:
        return dict(rivet=None, why="no rivet on the list takes this stack", turned_down=no)
    best = min(ok, key=lambda r: (r["kind"] == "stainless", -r["shear_lb"], r["length"]))        # stainless only when asked for: it eats the aluminum around it once wet, and wears drills
    return dict(rivet=best, why=f"{best['id']} takes {best['grip_lo']:.3f} to {best['grip_hi']:.3f}, the stack runs {s['lo']:.4f} to {s['hi']:.4f}", turned_down=no)


def group(points, Fx=0.0, Fy=0.0, M=0.0, at=(0.0, 0.0)):
    """The share of each fastener when a force through `at` and a moment load the pattern in its own plane. -> dict(most, each)"""
    n = len(points); cx, cy = sum(p[0] for p in points) / n, sum(p[1] for p in points) / n
    M = M + (at[0] - cx) * Fy - (at[1] - cy) * Fx
    J = sum((x - cx) ** 2 + (y - cy) ** 2 for x, y in points)
    each = [math.hypot(Fx / n - M * (y - cy) / J if J else Fx / n, Fy / n + M * (x - cx) / J if J else Fy / n) for x, y in points]
    return dict(most=max(each), each=each, centre=(cx, cy), J=J, turning_unheld=bool(M) and not J)


def check(r, share_lb, sheets, edge, pull_lb=0.0, reserve=RESERVE):
    """sheets: [(name, thickness, alloy)]; edge: centre of the hole to the nearest edge the load pushes toward. Each row: what, sf, need, ok."""
    d = r["hole_hi"]; rows = [("the rivet's shear and pull together", 1.0 / max(math.hypot(share_lb / r["shear_lb"], pull_lb / r["tension_lb"]), 1e-9))]
    for nm, t, al in sheets:
        rows.append((f"{nm} crushed by the rivet", BEARING_ULT[al] * min(1.0, edge / (2 * d)) * d * t / max(share_lb, 1e-9)))
        rows.append((f"{nm} torn out to its edge", SHEAR_ULT[al] * 2 * max(edge - d / 2, 0.0) * t / max(share_lb, 1e-9)))
    out = [dict(what=w, sf=sf, need=reserve, ok=sf >= reserve) for w, sf in rows]
    if edge < 1.5 * d:
        out.append(dict(what=f"edge distance {edge:.3f} in, {edge / d:.2f} hole diameters", sf=edge / d, need=1.5, ok=False))
    return out


def solid(r, grip):
    """The rivet as it sits once pulled: head on z = 0 .. +, shank down through the stack, its tail formed below. Tail size (est): 1.5 diameters across, what was left of the body, half its length."""
    from build123d import Cylinder, Pos, Align
    down = (Align.CENTER, Align.CENTER, Align.MAX); up = (Align.CENTER, Align.CENTER, Align.MIN)
    c = lambda rad, h, al, z: Pos(0, 0, z) * Cylinder(rad, h, align=al)
    tail = tail_of(r, grip)
    s = c(r["head_d"] / 2, r["head_h"], up, 0) + c(r["dia"] / 2, grip + tail["long"], down, 0) + c(tail["dia"] / 2, tail["long"], down, -grip)
    return s.solids()[0] if hasattr(s, "solids") else s


def tail_of(r, grip):
    left = max(r["length"] - grip, 0.10)
    return dict(dia=1.5 * r["dia"], long=round(max(0.55 * left, 0.09), 4), needs=round(left + 0.16, 3))        # needs: the room behind the sheet before it is pulled, its mandrel's head included (maker's note: the body's length and 0.16)


def order(steps, reach=None):
    """steps, in the order the thing is built: [(name, [rivet (point, outward direction)], [things in place from then on])]. reach(point, direction, thing) -> True when the tool's nose would hit it.
    Holes that line up are not enough: a rivet whose head is covered by the part put on before it can't be pulled. -> [(step, point, what is in the way)]"""
    there, bad = [], []
    for nm, rivets, adds in steps:
        for p, d in rivets:
            bad += [(nm, p, q[0] if isinstance(q, tuple) else str(q)) for q in there + list(adds) if reach(p, d, q)]
        there += list(adds)
    return bad


def nose_hits(p, d, box, nose=NOSE):
    """box: (name, (x0, x1, y0, y1, z0, z1)). A coarse, safe look: the nose is a chain of balls."""
    b = box[1]; r = nose["dia"] / 2; n = 12
    for k in range(n + 1):
        s = r + 0.02 + (nose["long"] - r) * k / n
        q = [p[i] + d[i] * s for i in range(3)]
        if math.sqrt(sum(max(b[2 * i] - q[i], 0.0, q[i] - b[2 * i + 1]) ** 2 for i in range(3))) < r:
            return True
    return False
