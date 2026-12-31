"""What a cutter leaves in an inside corner, seen along the direction it comes from. For any milled part.

An inside corner is easy to cut square to the tool (the foot of a wall: the tool's own corner radius makes it) and along the tool (a pocket's
corner: the tool's side makes it). Between the two, where a wall meets a slope, neither rule holds: a bull nose that would leave its small corner
radius on a flat floor leaves something close to its full radius on a steep one. So the corner is looked at the way the cutter meets it. Moving
along the corner, a tool of radius R with a corner radius c sweeps the outline of its bottom disk seen along the corner (an ellipse, R - c wide and
(R - c) x cos(angle to the tool) high) grown by c. Set against both walls, that outline either gets to the drawn corner or leaves metal in it.

The tool has to reach as well: the smallest one that is stiff enough for how deep the corner sits is what the corner is judged with, by the same
depth rule as a pocket's corner (dfm.MACH). A corner no listed direction can see is left to a person. Sampled along each corner, est.
"""
import math
from collections import defaultdict

from build123d import GeomType, Vector

from .kernel import cls, probe_of

LEFT = 0.005            # metal left standing in the corner past this is not the drawn part (in): the free tolerance of a milled part
SMALL_R = 0.75          # a hollow with a bigger radius than this is a surface, not a corner (in)
SHALLOW = 0.25          # corners less deep than this are within reach of any small tool: the depth rule doesn't apply (as in dfm)
ALONG = (0.1, 0.3, 0.5, 0.7, 0.9)


def left_in_corner(n1, n2, e, axis, r, R, c=0.0):
    """How far short of the drawn corner (in) the tool stops. n1, n2: the walls' normals, out of the metal. e: along the corner. r: the drawn
    radius there (0 = sharp). R, c: tool radius and its corner radius. The tool rests on both walls."""
    e, axis = e.normalized(), axis.normalized()
    cosa = abs(e.dot(axis))
    h = e.cross(axis)
    if h.length < 1e-6:                                     # the corner runs along the tool: the outline is the full circle
        S = lambda n: R      # noqa: E731
    else:
        h = h.normalized(); u = e.cross(h).normalized()
        S = lambda n: (R - c) * math.sqrt(n.dot(h) ** 2 + (cosa * n.dot(u)) ** 2) + c      # noqa: E731
    a, b = n1 - e * n1.dot(e), n2 - e * n2.dot(e)           # in the plane square to the corner
    if a.length < 1e-6 or b.length < 1e-6:
        return 0.0
    a, b = a.normalized(), b.normalized()
    g = a.dot(b)
    if g > 0.98:                                            # nearly one surface
        return 0.0
    w = (a + b)
    if w.length < 1e-3:
        return 0.0                                          # two facing walls: a slot, not a corner
    w = w.normalized()
    # the tool's centre from the corner's own point: p.a = S(-a), p.b = S(-b)
    sa, sb = S(-a), S(-b)
    k = 1.0 / (1.0 - g * g)
    p = a * ((sa - g * sb) * k) + b * ((sb - g * sa) * k)
    drawn = r / w.dot(a) - r                                # from the corner's point to the drawn fillet, along the middle
    return (p.dot(w) - S(-w)) - drawn


def best_left(n1, n2, e, axis, r, R):
    """The least any tool of radius R leaves: flat, ball, or with the drawn corner radius."""
    return min(left_in_corner(n1, n2, e, axis, r, R, c) for c in {0.0, min(r, R), R})


def biggest_tool(n1, n2, e, axis, r, most=0.5):
    """Radius of the biggest tool that still gets to the drawn corner (0 when none does)."""
    if best_left(n1, n2, e, axis, r, most) <= LEFT:
        return most
    lo, hi = 0.0, most
    for _ in range(24):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if best_left(n1, n2, e, axis, r, m) <= LEFT else (lo, m)
    return lo


# ---------------- finding the corners on a solid ----------------
def _edges(shape):
    m = defaultdict(list)
    for f in shape.faces():
        for e in f.edges():
            m[hash(e)].append((e, f))
    return m


def _sharp(shape, probe):
    """[(point, n1, n2, e, r=0)] along every inside edge."""
    out = []
    for lst in _edges(shape).values():
        if len(lst) != 2:
            continue
        (e, fa), (_, fb) = lst
        if e.length < 0.03:
            continue
        rows = []
        for t in ALONG:
            try:
                p = e.position_at(t); na, nb = fa.normal_at(p), fb.normal_at(p)
                if na.dot(nb) > 0.966:                      # under 15 degrees: a blend that isn't quite tangent
                    continue
                rows.append((p, na, nb, e.tangent_at(t), 0.0))
            except Exception:
                continue
        if rows:
            p, na, nb = rows[len(rows) // 2][:3]
            w = (na - nb).normalized() * 2e-3               # an inside corner has metal on both sides of the edge
            if probe.inside(p + w) and probe.inside(p - w):
                out.append(rows)
    return out


def _round(shape):
    """[(point, n1, n2, e, r)] along every hollow blend: a face that curves inward tightly one way and little the other. The walls it joins
    are read off its two long sides."""
    Surf, Props = cls("BRepAdaptor", "BRepAdaptor_Surface"), cls("BRepLProp", "BRepLProp_SLProps")
    gp = cls("gp", "gp_Dir")
    out = []
    for f in shape.faces():
        if f.geom_type in (GeomType.PLANE, GeomType.CONE, GeomType.SPHERE):
            continue
        try:
            s = Surf(f.wrapped, True)
            u0, u1, v0, v1 = s.FirstUParameter(), s.LastUParameter(), s.FirstVParameter(), s.LastVParameter()
            if max(abs(x) for x in (u0, u1, v0, v1)) > 1e6:
                continue
        except Exception:
            continue

        def at(u, v):
            q = s.Value(u, v)
            return Vector(q.X(), q.Y(), q.Z())
        rows = []
        for t in ALONG:
            for swap in (False, True):                      # the blend's arc runs along u or along v
                a, b = (u0, u1) if not swap else (v0, v1)
                c = (v0 + (v1 - v0) * t) if not swap else (u0 + (u1 - u0) * t)
                uv = (lambda x: (x, c)) if not swap else (lambda x: (c, x))
                try:
                    mid = uv((a + b) / 2)
                    L = Props(s, *mid, 2, 1e-7)
                    if not L.IsCurvatureDefined():
                        continue
                    k = (L.MinCurvature(), L.MaxCurvature())
                    p = at(*mid)
                    n = f.normal_at(p)
                    nk = L.Normal(); nk = Vector(nk.X(), nk.Y(), nk.Z())
                    if nk.dot(n) < 0:
                        k = (-k[1], -k[0])
                    # curving toward the outward normal is hollow: positive against it
                    big = k[1]
                    if big <= 1.0 / SMALL_R or abs(k[0]) > 0.5 * big:
                        continue
                    arc = (at(*uv((a + b) / 2 + (b - a) * 0.02)) - at(*uv((a + b) / 2 - (b - a) * 0.02)))
                    if arc.length < 1e-6:
                        continue
                    arc = arc.normalized()
                    dmax, dmin = gp(), gp()
                    L.CurvatureDirections(dmax, dmin)
                    v = dmax if nk.dot(n) >= 0 else dmin    # the direction it curves most, as seen from the air
                    v = Vector(v.X(), v.Y(), v.Z())
                    if abs(v.dot(arc)) < 0.9:               # this parameter runs along the corner, not across it
                        continue
                    ends = []
                    for x in (a, b):
                        q = Props(s, *uv(x), 1, 1e-7)
                        m = q.Normal(); m = Vector(m.X(), m.Y(), m.Z())
                        ends.append(m if nk.dot(n) >= 0 else -m)
                    e = n.cross(v)
                    if f.distance_to(p) > 1e-4 or ends[0].dot(ends[1]) > 0.985:
                        continue
                    rows.append((p, ends[0], ends[1], e, 1.0 / big))
                except Exception:
                    continue
        if rows:
            out.append(rows)
    return out


def corners(shape, axes, depth_ratio):
    """Inside corners that run at a slant to the tool, each as its best listed direction sees it:
    [dict(p=, r=, depth=, tool= the biggest radius that gets to it, slant= deg off the tool, axis=)], worst first by depth over tool radius.
    A corner square to a listed direction that can get in (a wall's foot) is no trouble, and one along a listed direction is the pocket rule's
    (dfm.corner_depths)."""
    dirs = [d for a in axes for d in (Vector(*a).normalized() if not isinstance(a, Vector) else a.normalized(),)]
    dirs = dirs + [-d for d in dirs]
    out, probe = [], probe_of(shape)
    bb = shape.bounding_box().size
    deep = [abs(d.X) * bb.X + abs(d.Y) * bb.Y + abs(d.Z) * bb.Z for d in dirs]      # no corner is deeper than the part
    for rows in _sharp(shape, probe) + _round(shape):
        worst = None
        for p, n1, n2, e, r in rows:
            ca = [abs(e.normalized().dot(d)) for d in dirs]
            if max(ca) > 0.9998:                            # along a tool: dfm's pocket corner
                worst = None
                break
            face = [i for i, d in enumerate(dirs) if n1.dot(d) > -1e-3 and n2.dot(d) > -1e-3]
            # a wall's foot, or a corner that even a tool good for the part's whole depth gets to
            easy = {i: ca[i] < 0.02 or best_left(n1, n2, e, dirs[i], r, deep[i] / depth_ratio) <= LEFT for i in face}
            q = p + (n1 + n2).normalized() * max(0.004, 0.3 * r)
            best, fine = None, False
            for i in sorted(face, key=lambda i: not easy[i]):
                d, c = dirs[i], ca[i]
                if not probe.clear(q, d):
                    continue
                if easy[i]:
                    fine = True
                    break
                R = biggest_tool(n1, n2, e, d, r)
                h = max(probe.height(p, n1, d), probe.height(p, n2, d))
                x = dict(p=p, r=r, depth=h, tool=R, slant=math.degrees(math.acos(min(1.0, c))), axis=d)
                if best is None or h * best["tool"] < best["depth"] * R:
                    best = x
            if best and not fine and (worst is None or best["depth"] * worst["tool"] > worst["depth"] * best["tool"]):
                worst = best
        if worst and worst["depth"] > SHALLOW and worst["tool"] * depth_ratio < worst["depth"]:
            out.append(worst)
    return sorted(out, key=lambda x: -x["depth"] / max(x["tool"], 1e-6))
