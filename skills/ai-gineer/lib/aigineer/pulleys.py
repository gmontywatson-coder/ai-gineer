"""Timing pulleys (HTD 5 mm, GT2 3 mm) full detail + simplified, and belt space claims.
Team rules (PULLEY_RULES): flanges 3 mm wide and 3 mm taller than the pulley OD, 2x2 mm chamfer on the
belt side of each flange, 16 mm clear between flanges for a 15 mm HTD belt, tooth count debossed on
printed pulleys. Tooth groove shape is an (est) arc approximation: fine for swept volume and printing
tests; use the vendor profile for production pulleys."""
import math
from .geom import cyl, ann, rev_profile, poly_prism, deboss_text
from .gears import simple_disk
from .standards import BELTS, PULLEY_RULES


def pulley_dims(N, belt="HTD5"):
    b = BELTS[belt]
    pd = N * b["p"] / math.pi
    od = pd - 2 * b["u"]
    return dict(N=N, pd=pd, od=od, rp=pd / 2, ro=od / 2, rr=od / 2 - b["h"], belt=belt)


def pulley(x, y, N, z_center, belt="HTD5", clear=16 / 25.4, flanges=True, deboss=True, printed=True):
    """Pulley body centred at z_center (mid-belt). Returns (full, simple, dims).
    No bore: cut the bore/spline/hex after (it depends on the shaft)."""
    d = pulley_dims(N, belt)
    b = BELTS[belt]
    fw, fo, fc = PULLEY_RULES["flange_w"], PULLEY_RULES["flange_over_od"], PULLEY_RULES["flange_chamfer"]
    z0, z1 = z_center - clear / 2, z_center + clear / 2
    body = cyl(x, y, d["ro"], z0, z1)
    # tooth grooves: arcs of radius rg, centre placed so the groove is h deep (est profile)
    rg = 0.75 * b["h"]
    rc = d["ro"] + rg - b["h"]
    for k in range(N):
        a = 2 * math.pi * k / N
        body = body - cyl(x + rc * math.cos(a), y + rc * math.sin(a), rg, z0 - 0.01, z1 + 0.01)
    full = body
    simple_z0, simple_z1 = z0, z1
    if flanges:
        rf = d["ro"] + fo
        # lower flange: chamfer on its top (belt side) outer edge; upper flange: on its bottom outer edge
        lo = rev_profile(x, y, [(0, z0 - fw), (rf, z0 - fw), (rf, z0 - fc), (rf - fc, z0), (0, z0)])
        hi = rev_profile(x, y, [(0, z1), (rf - fc, z1), (rf, z1 + fc), (rf, z1 + fw), (0, z1 + fw)])
        full = full + lo + hi
        simple_z0, simple_z1 = z0 - fw, z1 + fw
    if deboss and printed:
        zt = z1 + (fw if flanges else 0)
        full = deboss_text(full, f"{N}T", x, y + (d["rr"] * 0.6), zt, 0.020, min(0.18, d["rr"] * 0.35))
    simple = simple_disk(x, y, d["ro"] + (fo if flanges else 0), d["rp"], d["rr"], simple_z0, simple_z1)
    d.update(z0=z0, z1=z1, zf0=simple_z0, zf1=simple_z1)
    return full, simple, d


def belt_length(c, r1, r2):
    """Open belt pitch length for pitch radii r1, r2 at centre distance c (calc)."""
    phi = math.asin((r1 - r2) / c)
    return 2 * c * math.cos(phi) + r1 * (math.pi + 2 * phi) + r2 * (math.pi - 2 * phi)


def center_for_teeth(teeth, N1, N2, belt="HTD5"):
    """Centre distance (calc) that gives a belt of 'teeth' teeth on pulleys N1, N2 (bisection)."""
    p = BELTS[belt]["p"]
    r1, r2 = pulley_dims(N1, belt)["rp"], pulley_dims(N2, belt)["rp"]
    L = teeth * p
    lo, hi = abs(r1 - r2) + 1e-6, L
    for _ in range(80):
        m = (lo + hi) / 2
        if belt_length(m, max(r1, r2), min(r1, r2)) < L:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def _hull(pts):
    pts = sorted(set(pts))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _circ(x, y, r, n=72):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def belt_space_claim(p1, p2, z0, z1, belt="HTD5"):
    """Swept volume of an open belt around two pulleys. p1, p2 = (x, y, N). Material code SC.
    Inner face at the tooth roots (OD - h), outer at the back of the belt (est from belt thickness)."""
    b = BELTS[belt]
    d1, d2 = pulley_dims(p1[2], belt), pulley_dims(p2[2], belt)
    ri1, ri2 = d1["ro"] - b["h"], d2["ro"] - b["h"]
    ro1, ro2 = ri1 + b["t"], ri2 + b["t"]
    outer = poly_prism(_hull(_circ(p1[0], p1[1], ro1) + _circ(p2[0], p2[1], ro2)), z0, z1)
    inner = poly_prism(_hull(_circ(p1[0], p1[1], ri1) + _circ(p2[0], p2[1], ri2)), z0 - 0.01, z1 + 0.01)
    c = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    L = belt_length(c, max(d1["rp"], d2["rp"]), min(d1["rp"], d2["rp"]))
    return outer - inner, dict(center=c, pitch_length=L, teeth=L / b["p"])
