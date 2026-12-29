"""A box that is sure to contain a part: the one thing a full check may leave a measurement out on.

The kernel's tight bounding box is found by a numeric search, so it is very nearly right and nothing says on which side.
This one is built only from facts that can't miss:
- a flat, cylindrical, conical or extruded face reaches furthest on its own boundary (each is made of straight lines that
  run from boundary to boundary), so the box of its edges holds it;
- a ball or ring (torus) face reaches furthest on its boundary or at one of a few known points;
- a spline face or edge lies inside the hull of its control points;
- a revolved face lies inside the full turn of its profile;
- the true edge and the surfaces either side of it may differ by the tolerance the kernel records, which is added all round.
A face or edge of any other kind gives a box without limits, and then nothing is left out. The box is often a little larger than the
tight one. That costs a measurement now and then and can't hide one."""
import math

from .kernel import cls

INF = float("inf")
EVERYWHERE = (-INF, -INF, -INF, INF, INF, INF)
_K = {}


def _k(module, name):
    if name not in _K:
        _K[name] = cls(module, name)
    return _K[name]


def box(shape):
    """(x0, y0, z0, x1, y1, z1), or a box without limits."""
    from .fingerprint import _get
    return _get(shape, "sure_box", lambda: _box(shape))


def known(b):
    return b[0] > -INF


def _box(shape):
    pts, tol = [], 0.0
    Tool = _k("BRep", "BRep_Tool")
    for v in shape.vertices():
        p = Tool.Pnt_s(v.wrapped); pts.append((p.X(), p.Y(), p.Z())); tol = max(tol, Tool.Tolerance_s(v.wrapped))
    for e in shape.edges():
        if Tool.Degenerated_s(e.wrapped):
            continue
        got = _edge(e.wrapped)
        if got is None:
            return EVERYWHERE
        pts += got; tol = max(tol, Tool.Tolerance_s(e.wrapped))
    faces = shape.faces()
    if not faces or not pts and not all(_kind(f) in ("Sphere", "Torus") for f in faces):
        return EVERYWHERE
    for f in faces:
        got = _face(f)
        if got is None:
            return EVERYWHERE
        pts += got; tol = max(tol, Tool.Tolerance_s(f.wrapped))
    if tol > 0.05 or not pts:                          # a body this loose has no meaningful surface to bound
        return EVERYWHERE
    pad = tol + 1e-7
    return tuple(min(p[i] for p in pts) - pad for i in range(3)) + tuple(max(p[i] for p in pts) + pad for i in range(3))


def _xyz(p):
    return p.X(), p.Y(), p.Z()


def _name(t):
    return str(t).rsplit("GeomAbs_", 1)[-1].rstrip(">").split(":")[0].split(" ")[0]


def _kind(f):
    return _name(_k("BRepAdaptor", "BRepAdaptor_Surface")(f.wrapped, False).GetType())


# ---------------- edges ----------------
def _edge(w):
    """points whose hull or box holds the edge, or None"""
    c = _k("BRepAdaptor", "BRepAdaptor_Curve")(w)
    a, b, k = c.FirstParameter(), c.LastParameter(), _name(c.GetType())
    if k == "Line":
        return [_xyz(c.Value(a)), _xyz(c.Value(b))]
    if k in ("Circle", "Ellipse"):
        g = c.Circle() if k == "Circle" else c.Ellipse()
        r = (g.Radius(),) * 2 if k == "Circle" else (g.MajorRadius(), g.MinorRadius())
        ax = g.Position(); return _arc(_xyz(ax.Location()), _xyz(ax.XDirection()), _xyz(ax.YDirection()), r, a, b) + [_xyz(c.Value(a)), _xyz(c.Value(b))]
    if k in ("BSplineCurve", "BezierCurve"):
        s = c.BSpline() if k == "BSplineCurve" else c.Bezier()
        return _poles(s)
    if k == "Parabola":                                # a piece of a parabola is a curve of three control points
        g = c.Parabola(); ax = g.Position(); o, x, y = _xyz(ax.Location()), _xyz(ax.XDirection()), _xyz(ax.YDirection())
        return [_xyz(c.Value(a)), _xyz(c.Value(b)), tuple(o[j] + a * b / (4 * g.Focal()) * x[j] + (a + b) / 2 * y[j] for j in range(3))]
    if k == "Hyperbola":                               # its ends, and where it turns back along x, y or z
        g = c.Hyperbola(); ax = g.Position(); x, y = _xyz(ax.XDirection()), _xyz(ax.YDirection()); R, r = g.MajorRadius(), g.MinorRadius()
        out = [_xyz(c.Value(a)), _xyz(c.Value(b))]
        for i in range(3):
            if abs(r * y[i]) < abs(R * x[i]):
                out.append(_xyz(c.Value(max(a, min(b, math.atanh(-r * y[i] / (R * x[i])))))))
        return out
    return None


def _poles(s):
    if s.IsRational() and min(s.Weight(i) for i in range(1, s.NbPoles() + 1)) <= 0:
        return None
    return [_xyz(s.Pole(i)) for i in range(1, s.NbPoles() + 1)]


def _in(t, a, b, slack=1e-6):
    """is the angle t, or t plus whole turns, between a and b?"""
    t += math.ceil((a - slack - t) / (2 * math.pi)) * 2 * math.pi
    return t <= b + slack


def _arc(o, x, y, r, a, b):
    """the points where an arc turns back along x, y or z"""
    out = []
    for i in range(3):
        t = math.atan2(r[1] * y[i], r[0] * x[i])
        for s in (t, t + math.pi):
            if _in(s, a, b):
                out.append(tuple(o[j] + r[0] * math.cos(s) * x[j] + r[1] * math.sin(s) * y[j] for j in range(3)))
    return out


# ---------------- faces: what they add to the box of their edges ----------------
def _face(f):
    s = _k("BRepAdaptor", "BRepAdaptor_Surface")(f.wrapped, False)
    k = _name(s.GetType())
    if k in ("Plane", "Cylinder", "Cone", "SurfaceOfExtrusion"):
        return []
    if k == "Sphere":
        g = s.Sphere(); o = _xyz(g.Location()); r = g.Radius()
        ax = g.Position(); x, y, z = (_xyz(d) for d in (ax.XDirection(), ax.YDirection(), ax.Direction())); uv = _uv(f)
        out = []
        for i in range(3):
            for sg in (1, -1):                         # the pole of the ball along +- axis i
                d = (sg * x[i], sg * y[i], sg * z[i]); v = math.asin(max(-1.0, min(1.0, d[2])))
                top = math.hypot(d[0], d[1]) < 1e-6    # at the ball's own pole every u is the same point
                if uv is None or ((top or _in(math.atan2(d[1], d[0]), uv[0], uv[1])) and uv[2] - 1e-6 <= v <= uv[3] + 1e-6):
                    out.append(tuple(o[j] + (sg * r if j == i else 0.0) for j in range(3)))
        return out
    if k == "Torus":
        g = s.Torus(); o = _xyz(g.Location()); R, r = g.MajorRadius(), g.MinorRadius()
        ax = g.Position(); x, y, z = (_xyz(d) for d in (ax.XDirection(), ax.YDirection(), ax.Direction())); uv = _uv(f)
        out = []
        for i in range(3):
            A = math.hypot(x[i], y[i]); t = math.atan2(y[i], x[i])
            for u, a in ((t, A), (t + math.pi, -A)):
                for v in (math.atan2(z[i], a), math.atan2(z[i], a) + math.pi):
                    if uv is None or ((A < 1e-6 or _in(u, uv[0], uv[1])) and _in(v, uv[2], uv[3])):
                        c = R + r * math.cos(v)
                        out.append(tuple(o[j] + c * (math.cos(u) * x[j] + math.sin(u) * y[j]) + r * math.sin(v) * z[j] for j in range(3)))
        return out
    if k in ("BSplineSurface", "BezierSurface"):
        g = s.BSpline() if k == "BSplineSurface" else s.Bezier()
        n, m = g.NbUPoles(), g.NbVPoles()
        if (g.IsURational() or g.IsVRational()) and min(g.Weight(i, j) for i in range(1, n + 1) for j in range(1, m + 1)) <= 0:
            return None
        part = _trim(f, g) if k == "BSplineSurface" else None
        if part is not None:
            g = part; n, m = g.NbUPoles(), g.NbVPoles()
        return [_xyz(g.Pole(i, j)) for i in range(1, n + 1) for j in range(1, m + 1)]
    if k == "SurfaceOfRevolution":
        return _turned(s)
    return None


def _uv(f):
    """the box, in the surface's own two coordinates, that holds the face's boundary, or None when it can't be told"""
    from build123d.topology import downcast
    C2 = _k("BRepAdaptor", "BRepAdaptor_Curve2d")
    P = []
    for e in f.edges():
        for w in (e.wrapped, downcast(e.wrapped.Reversed())):       # a seam has two traces, one each way
            c = C2(w, f.wrapped); k = _name(c.GetType()); a, b = c.FirstParameter(), c.LastParameter()
            if k == "Line":
                q = [c.Value(a), c.Value(b)]
            elif k in ("BSplineCurve", "BezierCurve"):
                s = c.BSpline() if k == "BSplineCurve" else c.Bezier()
                if s.IsRational() and min(s.Weight(i) for i in range(1, s.NbPoles() + 1)) <= 0:
                    return None
                q = [s.Pole(i) for i in range(1, s.NbPoles() + 1)]
            else:
                return None
            P += [(p.X(), p.Y()) for p in q]
    if not P:
        return None
    u, v = [p[0] for p in P], [p[1] for p in P]
    return min(u), max(u), min(v), max(v)


def _trim(f, g):
    """a copy of a spline surface cut down to the face's own range (the same surface, with fewer control points outside it)"""
    if g.IsUPeriodic() or g.IsVPeriodic():
        return None
    uv = _uv(f)
    if uv is None:
        return None
    a, b, c, d = g.UKnot(g.FirstUKnotIndex()), g.UKnot(g.LastUKnotIndex()), g.VKnot(g.FirstVKnotIndex()), g.VKnot(g.LastVKnotIndex())
    du, dv = 1e-4 * (b - a), 1e-4 * (d - c)
    u0, u1, v0, v1 = max(a, uv[0] - du), min(b, uv[1] + du), max(c, uv[2] - dv), min(d, uv[3] + dv)
    if u1 - u0 < 1e-3 * (b - a) or v1 - v0 < 1e-3 * (d - c):
        return None
    s = g.Copy()
    s = s if hasattr(s, "Segment") else type(g).DownCast(s)
    if not hasattr(s, "Segment"):
        return None
    s.Segment(u0, u1, v0, v1)
    return s


def _turned(s):
    """the drum that holds a full turn of a revolved face's profile: no profile point is further from the axis than its
    furthest control point, or beyond the first and last along it"""
    ax = s.AxeOfRevolution(); o, d = _xyz(ax.Location()), _xyz(ax.Direction())
    c = s.BasisCurve(); k = _name(c.GetType()); a, b = c.FirstParameter(), c.LastParameter()
    if k == "Line":
        P = [_xyz(c.Value(a)), _xyz(c.Value(b))]
    elif k in ("BSplineCurve", "BezierCurve"):
        P = _poles(c.BSpline() if k == "BSplineCurve" else c.Bezier())
    else:
        return None
    if not P or any(abs(x) > 1e4 for p in P for x in p):
        return None
    h = [sum((p[i] - o[i]) * d[i] for i in range(3)) for p in P]
    r = max(math.sqrt(max(0.0, sum((p[i] - o[i] - t * d[i]) ** 2 for i in range(3)))) for p, t in zip(P, h))
    w = [r * math.sqrt(max(0.0, 1 - d[i] * d[i])) for i in range(3)]
    return [tuple(o[i] + t * d[i] + sg * w[i] for i in range(3)) for t in (min(h), max(h)) for sg in (1, -1)]
