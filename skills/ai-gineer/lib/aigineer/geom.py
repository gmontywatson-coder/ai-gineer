"""Geometry helpers. All in inches, global frame (origin on the module's main axis at the floor, z up).
Every helper takes absolute positions so parts are born in place: no local frames."""
import math
from build123d import (Axis, Align, Box, Cylinder, Edge, Face, Pos, Rot, Wire, Vector, extrude, revolve, Plane,
                       Text, Location, Solid)

# Smooth runs: a closed outline is split at its corners (turn > CORNER_DEG, or a jump in segment length) and each
# run between corners becomes ONE B-spline edge through its points. Straight segments stay lines. This is what
# stops sampled curves (involutes, cam tracks, arcs given as points) from coming out as stair-stepped facets.
CORNER_DEG = 22.0
RATIO = 2.5

PI = math.pi
_MIN = (Align.CENTER, Align.CENTER, Align.MIN)


def cyl(x, y, r, z0, z1):
    """Solid cylinder on a z axis at (x, y), from z0 to z1."""
    return Pos(x, y, z0) * Cylinder(r, z1 - z0, align=_MIN)


def ann(x, y, ro, ri, z0, z1):
    """Annulus (tube) on a z axis."""
    return cyl(x, y, ro, z0, z1) - cyl(x, y, ri, z0 - 0.01, z1 + 0.01)


def _turn(a, b):
    la, lb = math.hypot(*a), math.hypot(*b)
    if la < 1e-12 or lb < 1e-12:
        return 180.0
    c = max(-1.0, min(1.0, (a[0] * b[0] + a[1] * b[1]) / (la * lb)))
    return math.degrees(math.acos(c))


def smooth_wire(pts, to3d, corner_deg=CORNER_DEG):
    """Closed wire through 2D points: corners stay sharp, every smooth run of 3+ segments is one spline.
    to3d(u, v) -> Vector places a 2D point. Returns a build123d Wire."""
    if len(pts) > 2 and math.dist(pts[0], pts[-1]) < 1e-9:
        pts = pts[:-1]
    n = len(pts)
    seg = [(pts[(i + 1) % n][0] - pts[i][0], pts[(i + 1) % n][1] - pts[i][1]) for i in range(n)]
    corner = []
    for i in range(n):
        a, b = seg[i - 1], seg[i]
        la, lb = math.hypot(*a), math.hypot(*b)
        r = lb / la if la > 1e-12 else 99
        corner.append(_turn(a, b) > corner_deg or r > RATIO or r < 1 / RATIO)
    V = [to3d(*p) for p in pts]
    if n < 6:
        return Wire.make_polygon(V, close=True)
    if not any(corner):                                      # one smooth closed loop (a circle given as points)
        return Wire([Edge.make_spline(V + [V[0]], periodic=False)])
    start = corner.index(True)
    order = list(range(start, n)) + list(range(0, start)) + [start]
    edges, run = [], [order[0]]
    for k in order[1:]:
        run.append(k)
        if corner[k]:
            if len(run) == 2:
                edges.append(Edge.make_line(V[run[0]], V[run[1]]))
            elif len(run) >= 3:
                # a run of collinear points is still a line
                p0, p1 = pts[run[0]], pts[run[-1]]
                dev = max(abs((p1[0] - p0[0]) * (pts[j][1] - p0[1]) - (p1[1] - p0[1]) * (pts[j][0] - p0[0]))
                          / max(math.dist(p0, p1), 1e-12) for j in run)
                edges.append(Edge.make_line(V[run[0]], V[run[-1]]) if dev < 1e-7 else
                             Edge.make_spline([V[j] for j in run]))
            run = [k]
    return Wire(edges)


def _ccw(pts):
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts)))
    return list(reversed(pts)) if area < 0 else list(pts)


def poly_prism(pts_xy, z0, z1, smooth=True):
    """Extrude a closed outline (list of (x, y), absolute) from z0 to z1. Orientation is fixed to CCW so
    the extrusion always goes +z (a clockwise outline would otherwise extrude downward, silently).
    smooth=True (default): sampled curves become splines, corners stay sharp (see smooth_wire). Pass
    smooth=False only for a true polygon whose short sides must stay straight."""
    pts_xy = _ccw(pts_xy)
    if smooth:
        w = smooth_wire(pts_xy, lambda u, v: Vector(u, v, z0))
    else:
        w = Wire.make_polygon([Vector(px, py, z0) for px, py in pts_xy], close=True)
    return extrude(Face(w), z1 - z0)


def rev_profile(x, y, rz_pts, smooth=True):
    """Revolve a closed (r, z) profile about the vertical axis through (x, y). Points are absolute z.
    Sampled arcs in the profile become splines (smooth=True), so revolved fillets are not faceted."""
    if smooth:
        w = smooth_wire(list(rz_pts), lambda r, z: Vector(r, 0, z))
    else:
        w = Wire.make_polygon([Vector(r, 0, z) for r, z in rz_pts], close=True)
    s = revolve(Face(w), Axis.Z)
    return Pos(x, y, 0) * s


def arc_sector(x, y, r0, r1, a0_deg, a1_deg, z0, z1):
    """Annular sector prism about (x, y) with TRUE arcs (r0 may be 0 for a pie slice). Use this, never a
    polygon, for slots, windows, ribs and segments on a circle."""
    def P(r, a):
        return Vector(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)), z0)
    am = (a0_deg + a1_deg) / 2
    e = [Edge.make_three_point_arc(P(r1, a0_deg), P(r1, am), P(r1, a1_deg))]
    if r0 > 1e-9:
        e += [Edge.make_line(P(r1, a1_deg), P(r0, a1_deg)),
              Edge.make_three_point_arc(P(r0, a1_deg), P(r0, am), P(r0, a0_deg)),
              Edge.make_line(P(r0, a0_deg), P(r1, a0_deg))]
    else:
        e += [Edge.make_line(P(r1, a1_deg), Vector(x, y, z0)), Edge.make_line(Vector(x, y, z0), P(r1, a0_deg))]
    return extrude(Face(Wire(e)), z1 - z0)


def slot(x0, y0, x1, y1, w, z0, z1):
    """Straight slot (obround) of width w between two centres, true end arcs."""
    return cyl(x0, y0, w / 2, z0, z1) + cyl(x1, y1, w / 2, z0, z1) + _bar(x0, y0, x1, y1, w, z0, z1)


def _bar(x0, y0, x1, y1, w, z0, z1):
    L = math.dist((x0, y0), (x1, y1))
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * Rot(0, 0, a) * Box(L, w, z1 - z0, align=_MIN)


def hex_pts(x, y, af, rot_deg=0.0):
    rc = af / math.sqrt(3)  # centre to corner
    return [(x + rc * math.cos(math.radians(rot_deg + 60 * i)), y + rc * math.sin(math.radians(rot_deg + 60 * i)))
            for i in range(6)]


def hex_prism(x, y, af, z0, z1, round_od=None, rot_deg=0.0):
    """Hex prism (across flats af). round_od trims the corners round (WCP ThunderHex / rounded hex)."""
    h = poly_prism(hex_pts(x, y, af, rot_deg), z0, z1)
    if round_od:
        h = h & cyl(x, y, round_od / 2, z0 - 0.01, z1 + 0.01)
    return h


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=_MIN)


def ring_of_holes(x, y, bc_r, n, d, z0, z1, start_deg=0.0, skip=()):
    """Cutter: n holes of dia d on a bolt circle radius bc_r. skip = indices to leave out."""
    out = None
    for i in range(n):
        if i in skip:
            continue
        a = math.radians(start_deg + 360.0 * i / n)
        c = cyl(x + bc_r * math.cos(a), y + bc_r * math.sin(a), d / 2, z0, z1)
        out = c if out is None else out + c
    return out


def deboss_text(solid, text, x, y, z_face, depth, size, up=True, rot_deg=0.0):
    """Cut text 'depth' deep into a face at height z_face (face normal +z if up, else -z).
    Returns the solid unchanged if no font is available (note it in the part)."""
    try:
        t = Text(text, font_size=size, align=(Align.CENTER, Align.CENTER))
        cut = extrude(t, depth)
        cut = Rot(0, 0, rot_deg) * cut
        if up:
            cut = Pos(x, y, z_face - depth) * cut
        else:
            cut = Pos(x, y, z_face) * cut
        return solid - cut
    except Exception:
        return solid


def single_solid(shape):
    """Return the one solid in a shape, or raise: every part must be one valid solid."""
    sols = shape.solids()
    if len(sols) != 1:
        raise ValueError(f"expected 1 solid, got {len(sols)}")
    return sols[0]
