"""Involute gears with true root fillets, external and internal, as one wire: arcs for tip, root and fillet, one spline
per flank. The plugin library has no internal gear and draws sharp roots; a wire EDM can't cut a sharp root, and a ring
gear needs its own outline. All angles in radians, tooth (or space, for a ring) 0 centered on phase."""
import math
from build123d import Edge, Face, Vector, Wire, extrude

def inv(a): return math.tan(a) - a

def dims(N, DP, pa=20.0, internal=False):
    rp = N / (2 * DP); a, b = 1 / DP, 1.25 / DP
    return dict(rp=rp, rb=rp * math.cos(math.radians(pa)), rt=rp - a if internal else rp + a, rr=rp + b if internal else rp - b)

def _half(N, DP, pa, thin, internal):
    g = dims(N, DP, pa, internal); rp, rb = g["rp"], g["rb"]
    s = 1 if internal else -1                      # a ring's space is wider by thin, a tooth is narrower
    psi = math.pi / (2 * N) + s * thin / (2 * rp)
    ip = inv(math.radians(pa))
    def th(r):                                     # half angle of the tooth (external) or the space (internal) at r
        return psi + ip - (inv(math.acos(min(1.0, rb / r))) if r > rb else 0.0)
    return g, th

def _P(r, a): return (r * math.cos(a), r * math.sin(a))

def _fillet(g, th, rho, internal, outside_sign):
    """Center (r, angle) of the root fillet and its touch radius on the flank. Works on the flank at +th(r)."""
    rr = g["rr"]; rc = rr - rho if internal else rr + rho
    lo, hi = (g["rt"], rr) if internal else (rr, g["rt"])
    def nearest(phi):
        c = _P(rc, phi); f = lambda r: math.dist(c, _P(r, th(r)))
        a, b = max(lo, rc - 2.2 * rho), min(hi, rc + 2.2 * rho)
        for _ in range(80):
            m1, m2 = a + (b - a) / 3, b - (b - a) / 3
            if f(m1) < f(m2): b = m2
            else: a = m1
        r = (a + b) / 2
        return f(r), r
    # external: the center sits in the gap, at a larger angle than the flank; internal: inside the space, smaller angle
    base = th(rc); step = outside_sign * 4 * rho / rc
    a, b = base, base + step
    for _ in range(80):
        m = (a + b) / 2
        if nearest(m)[0] < rho: a = m
        else: b = m
    phi = (a + b) / 2
    return rc, phi, nearest(phi)[1]

def outline(N, DP, pa=20.0, thin=0.0, phase=0.0, rho=0.010, internal=False, x=0.0, y=0.0, n=12):
    g, th = _half(N, DP, pa, thin, internal)
    rt, rr, rb = g["rt"], g["rr"], g["rb"]
    rc, phi, rf = _fillet(g, th, rho, internal, -1 if internal else 1)
    pitch = 2 * math.pi / N
    V = lambda r, a: Vector(x + r * math.cos(a), y + r * math.sin(a), 0)
    # flank stations, denser near the base circle where the involute turns fastest
    rs = [rf + (rt - rf) * (k / n) ** 1.6 for k in range(n + 1)]
    if not internal and rf < rb < rt:                       # keep the base circle itself as a station
        rs = sorted(set([rf, (rf + rb) / 2, rb] + [rb + (rt - rb) * (k / n) ** 1.8 for k in range(1, n + 1)]))
    E = []
    for k in range(N):
        c = phase + k * pitch
        # -flank (root to tip), tip arc, +flank (tip to root), fillet, root arc, fillet to the next tooth
        up = [V(r, c - th(r)) for r in rs]; dn = [V(r, c + th(r)) for r in reversed(rs)]
        arc_c = lambda s, base: (rc * math.cos(base + s * phi), rc * math.sin(base + s * phi))
        def fil(s, base):
            cx, cy = arc_c(s, base); p0 = _P(rf, base + s * th(rf)); q = _P(rr, base + s * phi)
            d = (p0[0] - cx, p0[1] - cy); e = (q[0] - cx, q[1] - cy); m = (d[0] + e[0], d[1] + e[1]); L = math.hypot(*m)
            return (Vector(x + p0[0], y + p0[1], 0), Vector(x + cx + m[0] / L * rho, y + cy + m[1] / L * rho, 0), Vector(x + q[0], y + q[1], 0))
        if not internal:
            E += [Edge.make_spline(up), Edge.make_three_point_arc(up[-1], V(rt, c), dn[0]), Edge.make_spline(dn)]
            p, m, q = fil(1, c); E.append(Edge.make_three_point_arc(p, m, q))
            a0, a1 = c + phi, c + pitch - phi
            E.append(Edge.make_three_point_arc(q, V(rr, (a0 + a1) / 2), V(rr, a1)))
            p, m, q = fil(-1, c + pitch); E.append(Edge.make_three_point_arc(V(rr, a1), m, p))
        else:                                               # space k: up one flank, root (outer), down the other, tip land
            E.append(Edge.make_spline(list(reversed(up))))  # tip (inner) to root on the -side
            p, m, q = fil(-1, c); E.append(Edge.make_three_point_arc(up[0], m, q))
            E.append(Edge.make_three_point_arc(V(rr, c - phi), V(rr, c), V(rr, c + phi)))
            p, m, q = fil(1, c); E.append(Edge.make_three_point_arc(V(rr, c + phi), m, p))
            E.append(Edge.make_spline(dn))
            t0, t1 = c + th(rt), c + pitch - th(rt)
            E.append(Edge.make_three_point_arc(V(rt, t0), V(rt, (t0 + t1) / 2), V(rt, t1)))
    return E

def prism(edges, z0, z1):
    w = Wire(edges)
    f = Face(w)
    s = extrude(f.moved(__import__("build123d").Location((0, 0, z0))), z1 - z0, dir=(0, 0, 1))
    return s.solids()[0]
