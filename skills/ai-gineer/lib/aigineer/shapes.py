"""Smooth shapes that do not depend on the fillet kernel.

The cheapest radius is one drawn in the sketch: an arc in a 2D outline never fails, it is exactly tangent, and a
part extruded, revolved or swept from it carries the blend in its faces. Booleans and fillet() come after, and
only where a sketch cannot reach. This file holds that order of work as tools:

    rounded_outline / rounded_face / rounded_prism   corners rounded in 2D, radius per corner, shrunk to fit and
                                                     logged when it cannot fit
    swoop                                            a rounded section swept along a smooth path (a fork around a
                                                     wheel, an arm around a keep-out); optional taper
    finish                                           the fillet planner: inside corners before outside, big radii
                                                     before small, protected regions left alone, exact cuts last
    smoothness / zebra_png                           the check: creases on surfaces meant to be smooth, curvature
                                                     jumps across tangent joins, and a striped render that shows them
"""
import math

from build123d import (Axis, Edge, Face, Plane, Pos, Solid, Vector, Wire, extrude, sweep, Transition, loft)

from .buildcache import FILLET_LOG, safe_fillet


# ---------------- 1. corners rounded in the sketch ----------------
def _unit(a):
    L = math.hypot(*a)
    return (a[0] / L, a[1] / L) if L > 1e-12 else (0.0, 0.0)


def _ccw(pts):
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts)))
    return (list(reversed(pts)), True) if area < 0 else (list(pts), False)


def rounded_outline(pts, r, tag="", min_r=0.0):
    """A closed 2D polygon with each corner replaced by a tangent arc. r: one radius, or one per point (0 keeps that
    corner sharp). A radius too big for the sides beside it is shrunk to fit (it may use at most half of each side,
    or all of a side whose other end is sharp) and logged under tag. Returns segments: ("line", p0, p1) and
    ("arc", p0, mid, p1), counter-clockwise."""
    pts, flipped = _ccw([tuple(p) for p in pts])
    n = len(pts)
    rr = list(r) if isinstance(r, (list, tuple)) else [r] * n
    if flipped:
        rr = list(reversed(rr))
    if len(rr) != n:
        raise ValueError("rounded_outline: give one radius, or one per point")
    log = FILLET_LOG.setdefault(tag, []) if tag else []
    seg_len = [math.dist(pts[i], pts[(i + 1) % n]) for i in range(n)]
    # set-back length t = r / tan(half the turn); fit both ends of each side
    half = []
    for i in range(n):
        a = _unit((pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
        b = _unit((pts[(i + 1) % n][0] - pts[i][0], pts[(i + 1) % n][1] - pts[i][1]))
        turn = math.acos(max(-1.0, min(1.0, a[0] * b[0] + a[1] * b[1])))
        half.append(turn / 2)
    setback = [rr[i] * math.tan(half[i]) if rr[i] > 0 and half[i] > 1e-6 else 0.0 for i in range(n)]
    for i in range(n):                                        # side i runs from corner i to corner i+1
        j = (i + 1) % n
        need = setback[i] + setback[j]
        if need > seg_len[i] + 1e-12:
            s = seg_len[i] / need
            for k in (i, j):
                if setback[k] > 0:
                    new_r = rr[k] * s
                    if new_r < rr[k] - 1e-6:
                        log.append(f"sketch corner at ({pts[k][0]:.3f}, {pts[k][1]:.3f}) R{new_r:.3f} in place of "
                                   f"R{rr[k]:.3f}: the sides are too short")
                    rr[k] = new_r
                    setback[k] = rr[k] * math.tan(half[k])
    segs, first, prev_end = [], None, None
    for i in range(n):
        p = pts[i]
        a = _unit((p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]))
        b = _unit((pts[(i + 1) % n][0] - p[0], pts[(i + 1) % n][1] - p[1]))
        if setback[i] <= 1e-9 or rr[i] < max(min_r, 1e-6):
            p0 = p1 = p
            arc = None
        else:
            p0 = (p[0] - a[0] * setback[i], p[1] - a[1] * setback[i])
            p1 = (p[0] + b[0] * setback[i], p[1] + b[1] * setback[i])
            bis = _unit((b[0] - a[0], b[1] - a[1]))           # toward the arc's centre side
            d = rr[i] / math.cos(half[i])                     # corner to centre
            cross = a[0] * b[1] - a[1] * b[0]
            if cross < 0:                                     # a right turn (concave on a CCW outline)
                bis = (-bis[0], -bis[1])
            c = (p[0] + bis[0] * d, p[1] + bis[1] * d)
            m = _unit((p[0] - c[0], p[1] - c[1]))
            mid = (c[0] + m[0] * rr[i], c[1] + m[1] * rr[i])
            arc = ("arc", p0, mid, p1)
        if prev_end is not None and math.dist(prev_end, p0) > 1e-9:
            segs.append(("line", prev_end, p0))
        if arc:
            segs.append(arc)
        if first is None:
            first = p0
        prev_end = p1
    if math.dist(prev_end, first) > 1e-9:
        segs.append(("line", prev_end, first))
    return segs


def _wire(segs, to3d):
    E = []
    for s in segs:
        if s[0] == "line":
            E.append(Edge.make_line(to3d(*s[1]), to3d(*s[2])))
        else:
            E.append(Edge.make_three_point_arc(to3d(*s[1]), to3d(*s[2]), to3d(*s[3])))
    return Wire(E)


def rounded_face(pts, r, plane=Plane.XY, tag=""):
    """A flat face from rounded_outline, on any plane (plane.from_local_coords places each 2D point)."""
    segs = rounded_outline(pts, r, tag=tag)
    return Face(_wire(segs, lambda u, v: plane.from_local_coords((u, v))))


def rounded_prism(pts, r, z0, z1, tag=""):
    """Extrude a rounded outline (absolute x, y) from z0 to z1: every vertical edge is blended by the sketch."""
    return extrude(rounded_face(pts, r, Plane.XY.offset(z0), tag=tag), z1 - z0)


def rounded_rect_pts(w, h, cx=0.0, cy=0.0):
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]


# ---------------- 2. swoops: a section swept along a smooth path ----------------
def swoop(path_pts, w, h, r=None, up=(0, 0, 1), taper=None, tag=""):
    """A member of rounded w x h section (corner radius r, default 0.4 of the smaller side) swept along a smooth
    spline through path_pts (3D points, in order). up: the direction the section's h side faces at the start (it
    follows the path from there, so it does not twist). taper: (w_end, h_end) for a section that changes along the
    path (swept through 9 stations). The path should already clear the keep-out by the clearance rule plus half
    the section; check it with the clearance check like any part."""
    P = [Vector(*p) for p in path_pts]
    path = Edge.make_spline(P) if len(P) > 2 else Edge.make_line(P[0], P[1])
    rr = 0.4 * min(w, h) if r is None else r

    def section_at(u, ww, hh, rad):
        o = path.position_at(u)
        t = path.tangent_at(u)
        upv = Vector(*up)
        x = upv.cross(t)
        if x.length < 1e-6:
            x = Vector(1, 0, 0).cross(t)
        pl = Plane(origin=o, x_dir=x.normalized(), z_dir=t)
        return rounded_face(rounded_rect_pts(ww, hh), min(rad, 0.49 * min(ww, hh)), pl, tag=tag)
    if taper is None:
        s = sweep(section_at(0.0, w, h, rr), path, is_frenet=False, transition=Transition.ROUND)
    else:
        we, he = taper
        secs = []
        for k in range(9):
            u = k / 8
            ww, hh = w + (we - w) * u, h + (he - h) * u
            secs.append(section_at(u, ww, hh, rr * min(ww / w, hh / h)))
        s = sweep(secs, path, multisection=True, is_frenet=False)
    sols = s.solids() if hasattr(s, "solids") else [s]
    return sols[0] if len(sols) == 1 else s


def arc_path(center, radius, a0_deg, a1_deg, z=0.0, n=9, axis="z", lead=None):
    """Points on an arc around a centre (a path around a wheel or a bore), for swoop. axis: the arc's axis, "z" (arc
    in a horizontal plane at height z) or "y" (arc in the x-z plane, at y = z). lead: (start_pt, end_pt) to add
    straight approaches at each end."""
    cx, cy = center
    out = []
    for k in range(n):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * k / (n - 1))
        if axis == "z":
            out.append((cx + radius * math.cos(a), cy + radius * math.sin(a), z))
        else:
            out.append((cx + radius * math.cos(a), z, cy + radius * math.sin(a)))
    if lead:
        out = [tuple(lead[0])] + out + [tuple(lead[1])]
    return out


# ---------------- 3. the fillet planner ----------------
def _face_map(shape):
    """edge key -> list of faces that share it (edges matched by midpoint and length)."""
    m = {}
    for f in shape.faces():
        for e in f.edges():
            c = e.center()
            k = (round(c.X, 5), round(c.Y, 5), round(c.Z, 5), round(e.length, 5))
            m.setdefault(k, []).append(f)
    return m


def edge_kind(shape, e, fmap=None, eps=2e-3):
    """'convex' (an outside corner, a fillet removes material), 'concave' (an inside corner, a fillet adds it),
    'smooth' (already tangent) or 'open'. Decided by probing just off the edge between the two face normals."""
    fmap = fmap or _face_map(shape)
    c = e.center()
    fs = fmap.get((round(c.X, 5), round(c.Y, 5), round(c.Z, 5), round(e.length, 5)), [])
    if len(fs) != 2:
        return "open"
    try:
        n1, n2 = fs[0].normal_at(c), fs[1].normal_at(c)
    except Exception:
        return "open"
    if n1.dot(n2) > math.cos(math.radians(2)):
        return "smooth"
    d = n1 - n2
    if d.length < 1e-9:
        return "smooth"
    p = c + d.normalized() * eps
    return "concave" if shape.is_inside(p) else "convex"


def finish(body, inside=0.0, outside=0.0, edges=None, keep=(), cuts=(), tag="", big_first=True, exclude=None):
    """The fillet planner. body: the plain solid. inside / outside: the radius for concave and convex edges (a
    number, or a function edge -> radius, 0 leaves it). edges: the edges to consider (default all). keep: solids or
    (box min, box max) regions whose edges stay exact (seats, datums, mating faces). cuts: tools subtracted after
    blending (bores, pockets, holes that must stay exact). Order: inside corners first (they add material and are
    the ones a part cracks at), then outside; within each, bigger radii first so small ones finish against them.
    Every edge left sharp or blended smaller is logged under tag and reaches the part's review list."""
    fmap = _face_map(body)
    E = list(edges) if edges is not None else body.edges()

    def kept(e):
        c = e.center()
        for k in keep:
            if isinstance(k, tuple):
                (x0, y0, z0), (x1, y1, z1) = k
                if x0 <= c.X <= x1 and y0 <= c.Y <= y1 and z0 <= c.Z <= z1:
                    return True
            else:
                try:
                    if k.is_inside(c) or k.distance_to(e) < 1e-4:
                        return True
                except Exception:
                    pass
        return exclude(e) if exclude else False
    groups = {}
    for e in E:
        if kept(e):
            continue
        kind = edge_kind(body, e, fmap)
        if kind not in ("convex", "concave"):
            continue
        spec = inside if kind == "concave" else outside
        r = spec(e) if callable(spec) else spec
        if r and r > 0:
            groups.setdefault((kind, round(r, 4)), []).append(e)
    order = sorted(groups, key=lambda k: (0 if k[0] == "concave" else 1, -k[1] if big_first else k[1]))
    cur = body
    for kind, r in order:
        from .buildcache import _same_edges
        tgt = [x for e in groups[(kind, r)] for x in _same_edges(cur, [e])]
        if tgt:
            cur = safe_fillet(cur, tgt, r, tag=tag)
    for c in cuts:
        cur = cur - c
    sols = cur.solids()
    return sols[0] if len(sols) == 1 else cur


# ---------------- 4. smoothness: creases, curvature jumps, and a striped render ----------------
def _curv(face, pt):
    """Largest absolute principal curvature of face at pt (1/in), or None."""
    from .kernel import cls                    # outside the try: a missing kernel class is an error, not "no curvature"
    BRep_Tool, GeomAPI_ProjectPointOnSurf = cls("BRep", "BRep_Tool"), cls("GeomAPI", "GeomAPI_ProjectPointOnSurf")
    GeomLProp_SLProps, gp_Pnt = cls("GeomLProp", "GeomLProp_SLProps"), cls("gp", "gp_Pnt")
    try:
        srf = BRep_Tool.Surface_s(face.wrapped)
        pr = GeomAPI_ProjectPointOnSurf(gp_Pnt(pt.X, pt.Y, pt.Z), srf)
        if pr.NbPoints() == 0:
            return None
        u, v = pr.LowerDistanceParameters()
        pp = GeomLProp_SLProps(srf, u, v, 2, 1e-6)
        if not pp.IsCurvatureDefined():
            return None
        return max(abs(pp.MaxCurvature()), abs(pp.MinCurvature()))
    except Exception:
        return None


def smoothness(shape, crease_deg=(0.5, 20.0), g2=False, jump=3.0, samples=3):
    """Problems on surfaces meant to be smooth, worst first, with locations.
    A crease: two faces meet at a small angle (between crease_deg[0] and crease_deg[1] degrees). It reads as a
    kink, neither a corner nor a blend, and it is the usual sign that a boolean, a fillet that fell back, or two
    swept pieces did not quite line up. Real corners (above crease_deg[1]) are left alone.
    g2=True also flags curvature jumps: faces that meet tangent but where one bends more than jump times harder,
    which shows as a break in the reflection stripes. Every circular fillet has one (that is what G1 means), so
    ask for this only on a part whose form calls for curvature-continuous blends (references/form.md)."""
    fmap = _face_map(shape)
    notes = []
    for e in shape.edges():
        c = e.center()
        fs = fmap.get((round(c.X, 5), round(c.Y, 5), round(c.Z, 5), round(e.length, 5)), [])
        if len(fs) != 2 or e.length < 1e-3:
            continue
        angs, jumps = [], []
        for k in range(samples):
            p = e.position_at((k + 0.5) / samples)
            try:
                n1, n2 = fs[0].normal_at(p), fs[1].normal_at(p)
            except Exception:
                continue
            angs.append(math.degrees(math.acos(max(-1.0, min(1.0, n1.dot(n2))))))
            if g2:
                k1, k2 = _curv(fs[0], p), _curv(fs[1], p)
                if k1 is not None and k2 is not None and max(k1, k2) > 1e-3:
                    jumps.append(max(k1, k2) / max(min(k1, k2), 1e-3))
        if not angs:
            continue
        a = max(angs)
        if crease_deg[0] <= a <= crease_deg[1]:
            notes.append((90 + a, f"crease {a:.1f} deg near ({c.X:.3f}, {c.Y:.3f}, {c.Z:.3f}): two faces almost "
                                  "tangent; blend it, line the pieces up, or make it a real edge"))
        elif g2 and a < crease_deg[0] and jumps and max(jumps) > jump:
            notes.append((min(max(jumps), 89), f"curvature jump x{max(jumps):.0f} near ({c.X:.3f}, {c.Y:.3f}, "
                                               f"{c.Z:.3f}): tangent but not curvature-continuous"))
    return [t for _, t in sorted(notes, key=lambda x: -x[0])]


def zebra_png(shapes, path, stripes=6, tol=0.0015, elev=25, azim=-55, title=""):
    """Shaded render with reflection stripes. A stripe that jumps is a gap or a crease; a stripe that kinks is a
    tangent break; a stripe that bends sharply is a curvature jump. Smooth stripes mean a smooth surface. Normals
    are taken from the exact surface at each triangle, not from the mesh, so faceting does not fake a kink."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    shapes = shapes if isinstance(shapes, (list, tuple)) else [shapes]
    fig = plt.figure(figsize=(8, 8), dpi=110)
    ax = fig.add_subplot(111, projection="3d")
    view = Vector(math.cos(math.radians(elev)) * math.cos(math.radians(azim)),
                  math.cos(math.radians(elev)) * math.sin(math.radians(azim)), math.sin(math.radians(elev)))
    allv = []
    for shp in shapes:
        for f in shp.faces():
            verts, tris = f.tessellate(tol, 0.08)
            if not tris:
                continue
            V = [Vector(v.X, v.Y, v.Z) for v in verts]
            polys, cols = [], []
            for t in tris:
                a, b, c = V[t[0]], V[t[1]], V[t[2]]
                m = (a + b + c) * (1 / 3)
                try:
                    n = f.normal_at(m)
                except Exception:
                    n = (b - a).cross(c - a).normalized()
                refl = view - n * (2 * view.dot(n))
                s = 0.5 + 0.5 * math.tanh(2.5 * math.sin(stripes * math.pi * refl.Z))
                shade = 0.35 + 0.65 * abs(n.dot(view))
                g = 0.12 + 0.8 * s * shade
                cols.append((g, g, g * 1.02 if g < 0.98 else g))
                polys.append([(a.X, a.Y, a.Z), (b.X, b.Y, b.Z), (c.X, c.Y, c.Z)])
            allv += [(v.X, v.Y, v.Z) for v in V]
            ax.add_collection3d(Poly3DCollection(polys, facecolors=cols, edgecolor="none"))
    xs, ys, zs = zip(*allv)
    cx, cy, cz = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, (max(zs) + min(zs)) / 2
    r = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) / 2
    ax.set_xlim(cx - r, cx + r); ax.set_ylim(cy - r, cy + r); ax.set_zlim(cz - r, cz + r)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(title or "reflection stripes: smooth stripes mean a smooth surface")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path
