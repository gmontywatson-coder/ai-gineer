"""A second look at wall, undercut, draft and knife-edge flags. It never passes, fails or changes a part: the quality gate
decides exactly as before. It adds evidence to each flag for the person who reviews it, and lists what the gate's single point
per face did not see. A flag it can't confirm stays open: this look has limits of its own (a grid can step over a thin spot, and the
wall / taper line below is a convention), so no result here is a reason to drop a flag.

    from aigineer.flagcheck import look;  print(look(m.get("B-01")).text())

The gate measures one point per face. That point can lie off the face (a ring's centre is in its hole, a trimmed face's
centre can be past its edge), and near an edge a ray along the normal runs out through a neighbouring face, which measures
the edge, not a wall. Here every face gets a grid of points that are really on it, finer where it is small, curved or close
to a limit, and each depth is sorted by what the ray meets:
  wall   the far surface faces the other way (within FACING degrees of parallel): the depth is a wall thickness
  taper  it doesn't: the point is near a sharp edge, or on a wedge that is as thin as measured. Listed apart, with the angle between
         the two surfaces. A 40 deg wedge can be a real weak spot, so this is a finding to look at and not an excuse
Verdicts: CONFIRMED (measured on the face, more than one point or the whole face) or UNRESOLVED (anything else, with what was
measured). There is no third one: only a person closes an UNRESOLVED flag."""
import math, re

FACING = 30.0          # far surface within this of parallel: listed as a wall, else as a taper (a convention: both stay findings)
WEDGE = 65.0           # interior angle under which an outside edge is listed as a wedge
GRID, FINE, MAXPTS = 3, 9, 9000


class Look:
    def __init__(self, part):
        self.pn, self.name = part.pn, part.name
        self.flags, self.missed, self.errors, self.faces, self.points, self.off_center = [], [], [], 0, 0, 0

    def text(self):
        L = [f"{self.pn}: {self.points} points on {self.faces} faces; the centre point is off the face on {self.off_center} of them"]
        L += [f"- {v}: {w} [{e}]" for w, v, e in self.flags] or ["- the gate raised no wall, undercut, draft or knife-edge flag"]
        L += [f"- not seen by the gate's one point per face: {x}" for x in self.missed]
        L += [f"- could not be measured: {x}" for x in self.errors[:6]] + ([f"- and {len(self.errors) - 6} more"] if len(self.errors) > 6 else [])
        return "\n".join(L)


def _xyz(p):
    return f"({p.X:.3f}, {p.Y:.3f}, {p.Z:.3f})"


class _Face:
    """A face with a cheap, exact point-on-trimmed-face test."""

    def __init__(self, f):
        from .kernel import cls
        self.f = f
        self.ad = cls("BRepAdaptor", "BRepAdaptor_Surface")(f.wrapped)
        self.cl = cls("BRepClass", "BRepClass_FaceClassifier")
        self.p2 = cls("gp", "gp_Pnt2d")
        self.state = cls("TopAbs", "TopAbs_State")
        self.box = tuple(cls("BRepTools", "BRepTools").UVBounds_s(f.wrapped))
        self.rev = "REVERSED" in str(f.wrapped.Orientation())

    def at(self, a, b):
        """(point, outward unit normal) at fractions a, b of the face's own parameter box, or None if that is not on it"""
        from build123d import Vector
        from .kernel import cls
        u = self.box[0] + a * (self.box[1] - self.box[0]); v = self.box[2] + b * (self.box[3] - self.box[2])
        if self.cl(self.f.wrapped, self.p2(u, v), 1e-7).State() != self.state.TopAbs_IN:
            return None
        pr = cls("BRepLProp", "BRepLProp_SLProps")(self.ad, u, v, 1, 1e-9)
        if not pr.IsNormalDefined():
            return None
        q, n = pr.Value(), pr.Normal()
        s = -1.0 if self.rev else 1.0
        return Vector(q.X(), q.Y(), q.Z()), Vector(n.X() * s, n.Y() * s, n.Z() * s)

    def triangles(self, most=60):
        """points inside the face's own mesh triangles, for a face too narrow for a grid to land on"""
        from .kernel import cls
        V, T = self.f.tessellate(0.001, 0.1)
        sa = cls("ShapeAnalysis", "ShapeAnalysis_Surface")(cls("BRep", "BRep_Tool").Surface_s(self.f.wrapped))
        B = self.box; out = []
        for t in T[::max(1, len(T) // most)]:
            c = (V[t[0]] + V[t[1]] + V[t[2]]) / 3
            uv = sa.ValueOfUV(cls("gp", "gp_Pnt")(c.X, c.Y, c.Z), 1e-6)
            x = self.at((uv.X() - B[0]) / max(B[1] - B[0], 1e-12), (uv.Y() - B[2]) / max(B[3] - B[2], 1e-12))
            if x:
                out.append(x)
        return out

    def points(self, g):
        return [x for i in range(g) for j in range(g) for x in [self.at((i + 0.5) / g, (j + 0.5) / g)] if x]


class _Solid:
    """Rays that say which face they meet and at what angle."""

    def __init__(self, shape):
        from .kernel import cls
        self.it = cls("BRepIntCurveSurface", "BRepIntCurveSurface_Inter")()
        self.it.Load(shape.wrapped, 1e-6)
        gp = lambda n: cls("gp", n)                    # noqa: E731
        self.P, self.D = gp("gp_Pnt"), gp("gp_Dir")
        self.L, self.A = cls("Geom", "Geom_Line"), cls("GeomAdaptor", "GeomAdaptor_Curve")
        self.SL = cls("BRepLProp", "BRepLProp_SLProps"); self.BA = cls("BRepAdaptor", "BRepAdaptor_Surface")

    def first(self, q, d, eps=2e-4):
        """(distance, unsigned angle in degrees between the ray and the normal of the surface it meets) of the first hit"""
        it = self.it
        it.Init(self.A(self.L(self.P(q.X, q.Y, q.Z), self.D(d.X, d.Y, d.Z))))
        best = None
        while it.More():
            p = it.Pnt(); t = (p.X() - q.X) * d.X + (p.Y() - q.Y) * d.Y + (p.Z() - q.Z) * d.Z
            if t > eps and (best is None or t < best[0]):
                best = (t, it.Face(), it.U(), it.V())
            it.Next()
        if best is None:
            return None
        pr = self.SL(self.BA(best[1]), best[2], best[3], 1, 1e-9)
        if not pr.IsNormalDefined():
            return best[0], None
        n = pr.Normal(); c = abs(n.X() * d.X + n.Y() * d.Y + n.Z() * d.Z)
        return best[0], math.degrees(math.acos(min(1.0, c)))


def _wall_min(part):
    from .quality import MIN_WALL
    from .dfm import CAST_ALLOY
    proc = (part.process or "").split("+")[0].strip()
    w = MIN_WALL.get(proc) or 0.0
    a = CAST_ALLOY.get(part.mat) if proc == "die_cast" else None
    return max(w, a["wall_min"] if a else 0.0)


def look(part, wall_min=None, gate=None):
    """Second opinion on one part's flags. wall_min: thickness limit (in); default the process and alloy limits the gate uses.
    gate: the messages to look into (check.json's own, say); default runs the part's quality check."""
    from build123d import GeomType
    from . import dfm, quality
    s, r, F = _Solid(part.shape), Look(part), part.shape.faces()
    r.faces = len(F)
    lim = wall_min if wall_min is not None else _wall_min(part)
    proc = (part.process or "").split("+")[0].strip()
    pulls = dfm._pulls(part) if proc in dfm.PULLED else []
    thin, edge, under, flat, seen, deep = {}, {}, {}, {}, {}, {}
    for i, f in enumerate(F):
        try:
            K = _Face(f); P = K.points(GRID)
            if len(P) < 4:
                P = K.points(FINE)
            if not P:
                P = K.triangles()
        except Exception as e:
            r.errors.append(f"face {i} near {_xyz(f.center())}: {type(e).__name__}"); continue
        if not P:
            r.errors.append(f"face {i} near {_xyz(f.center())}, {f.area:.2g} sq in: no usable point on it")
            continue
        try:
            if f.distance_to(f.center()) > 1e-5:
                r.off_center += 1
        except Exception:
            pass
        depths = lambda P: [(h and (h[0] + 1e-4, h[1]), q, n) for q, n in P for h in [s.first(q - n * 1e-4, n * -1)]]     # noqa: E731
        W = depths(P)
        if lim and any(h and h[0] < 2 * lim for h, *_ in W) and len(P) < FINE * FINE and r.points < MAXPTS:
            P = K.points(FINE) or P
            W = depths(P)
        r.points += len(P); seen[i] = (f, len(P)); deep[i] = [(h, q) for h, q, _ in W]
        for h, q, n in W:
            if h and lim and h[0] < lim * 0.999:
                (thin if h[1] is not None and h[1] <= FACING else edge).setdefault(i, []).append((h[0], h[1], q))
        if pulls:
            main, blocked, low = pulls[0], [], []
            for q, n in P:
                dr = max(math.degrees(math.asin(min(1.0, abs(n.dot(d))))) for d in pulls)
                if dr < 5.0:
                    low.append((dr, q)); continue
                d = main if n.dot(main) > 0 else main * -1
                if s.first(q + d * 2e-3, d, 2e-3) and not any(not s.first(q + n * 2e-3 + e * 2e-3, e, 2e-3) for p in pulls[1:] for e in (p, p * -1)):
                    blocked.append(q)
            if blocked:
                under[i] = (len(blocked), len(P), blocked[0])
            if low and f.geom_type != GeomType.PLANE:
                m = min(low, key=lambda t: t[0]); flat[i] = (m[0], len(low), len(P), m[1], f.geom_type.name.lower())
    gate = [x[len(quality.REVIEW):] if x.startswith(quality.REVIEW) else x for x in (quality.part_issues(part) if gate is None else gate)]
    area = lambda I: sum(F[i].area for i in I)         # noqa: E731

    def strong(d):
        return {i: v for i, v in d.items() if len(v) > 1 or seen[i][1] == 1}
    told = set()
    for x in gate:
        if re.search(r"^thin wall|wall [\d.]+ under the", x) and "near (" in x:
            i, off = _flagged(F, x)                    # the face whose one point raised this
            if i is None or i not in seen:
                r.flags.append((_cut(x), "UNRESOLVED", "the face behind this flag could not be measured")); continue
            told.add(i)
            m = re.search(r"(?:< |under the )([\d.]+)", x)
            k = float(m.group(1)) * 0.999 if m else lim          # the limit this message names
            low = [(h[0], h[1], q) for h, q in deep[i] if h and h[0] < k]
            t, e, n = [z for z in low if z[1] is not None and z[1] <= FACING], [z for z in low if z[1] is None or z[1] > FACING], seen[i][1]
            air = f"the gate's point is {off:.4f} off the face, so it measured something else; " if off > 1e-5 else ""
            if len(t) > 1 or t and n == 1:
                w, a, q = min(t, key=lambda z: z[0])
                r.flags.append((_cut(x), "CONFIRMED", f"{air}{len(t)} of {n} points on that face, {F[i].area:.4f} sq in; thinnest {w:.4f} near {_xyz(q)}"))
            elif t:
                r.flags.append((_cut(x), "UNRESOLVED", f"{air}1 of {n} points on that face"))
            elif e:
                w, a, q = min(e, key=lambda z: z[0])
                r.flags.append((_cut(x), "UNRESOLVED", f"{air}{len(e)} of {n} points are thin against a sharp edge or a taper: {w:.4f} near {_xyz(q)}, "
                                f"surfaces {'?' if a is None else round(a)} deg from parallel"))
            else:
                least = min((h[0] for h, _ in deep[i] if h), default=None)
                r.flags.append((_cut(x), "UNRESOLVED", f"{air}none of {n} points on that face is under the limit, least depth {least if least is None else round(least, 4)}"))
        elif "undercut" in x:
            i, off = _flagged(F, x)
            if i is None or i not in seen:
                r.flags.append((_cut(x), "UNRESOLVED", "the face behind this flag could not be measured")); continue
            k = under.get(i, (0, seen[i][1], None))
            r.flags.append((_cut(x), "CONFIRMED" if k[0] > 1 or k[0] == k[1] else "UNRESOLVED",
                            f"{k[0]} of {k[1]} points on the named face are blocked, {F[i].area:.4f} sq in"))
        elif "knife edge" in x:
            r.flags.append((_cut(x), *_knives(part.shape)))
        elif "draft" in x and "round" not in x:
            r.flags.append((_cut(x), "CONFIRMED", "a flat face has one draft angle everywhere: the gate's one point is enough"))
    t = {i: v for i, v in strong(thin).items() if i not in told}
    if t:
        w, a, q = min((min(v, key=lambda z: z[0]) for v in t.values()), key=lambda z: z[0])
        r.missed.append(f"wall {w:.4f} (limit {lim:.3f}) near {_xyz(q)}; {len(t)} face(s), {area(t):.3f} sq in")
    t = {i: v for i, v in strong(edge).items() if i not in told}
    if t:
        w, a, q = min((min(v, key=lambda z: z[0]) for v in t.values()), key=lambda z: z[0])
        steep = [z[1] for v in t.values() for z in v if z[1] is not None]
        r.missed.append(f"UNRESOLVED taper: {len(t)} face(s), {area(t):.3f} sq in, run under {lim:.3f} against a surface "
                        f"{min(steep, default=0):.0f} to {max(steep, default=0):.0f} deg from parallel, thinnest {w:.4f} near {_xyz(q)}: a sharp edge or a wedge, look at it")
    w = _wedges(part.shape)
    if w and not any("knife edge" in x for x in gate):
        r.missed.append(f"UNRESOLVED taper: {w[0]} edge(s) run out to nothing at {w[1]:.0f} to {WEDGE:.0f} deg, past the gate's knife-edge limit, "
                        f"sharpest near {_xyz(w[2])}: the material there is under any wall limit for a short way in")
    full = [i for i in under if under[i][0] > 1]
    if full:
        i = max(full, key=lambda j: F[j].area * under[j][0] / under[j][1])
        r.missed.append(f"{len(full)} face(s), those flagged included, have some points that no pull direction reaches, most area near {_xyz(under[i][2])} "
                        f"({under[i][0]} of {under[i][1]} points)")
    curved = {i: v for i, v in flat.items() if v[0] < 0.5 and v[4] != "cylinder"}
    if curved:
        i = min(curved, key=lambda j: curved[j][0]); v = curved[i]
        r.missed.append(f"{len(curved)} curved face(s) reach under 0.5 deg of draft somewhere, e.g. {v[0]:.2f} deg on {v[1]} of {v[2]} points of a {v[4]} face near "
                        f"{_xyz(v[3])} (the gate reads draft on flat faces only)")
    if len(F) > 400:
        late = [i for i in list(strong(thin)) if i >= 400]
        r.missed.append(f"faces past the 400th are never probed for wall by the gate: {len(F) - 400} here, {len(late)} with a thin wall")
    return r


def _flagged(F, x):
    """(index of the face whose sample point a message names, how far that point is off the face)"""
    from build123d import Vector
    from .dfm import _face_point
    m = re.search(r"near \((-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\)", x)
    if not m:
        return None, 0.0
    q = Vector(*map(float, m.groups()))
    best = min(range(len(F)), key=lambda i: (F[i].center() - q).length)
    if (F[best].center() - q).length > 0.0088:         # printed to 0.01: not a face centre, so it came from _face_point
        near = [(p - q).length for f in F for p in [_face_point(f)] if p is not None]
        ix = [i for i, f in enumerate(F) if _face_point(f) is not None]
        return (ix[near.index(min(near))], 0.0) if near and min(near) <= 0.0088 else (None, 0.0)
    return best, F[best].distance_to(F[best].center())


def _cut(x, n=110):
    return x if len(x) <= n else x[:n - 3] + "..."


def _knives(shape, n=5):
    """sharp edges checked at n places along each, not only the middle"""
    from .quality import _edge_faces, _normal, KNIFE_DEG, TINY_EDGE
    good, lone, worst = 0, 0, None
    for lst in _edge_faces(shape).values():
        if len(lst) != 2 or lst[0][0].length < TINY_EDGE:
            continue
        (e, a), (_, b) = lst
        hit = 0
        for k in range(n):
            p = e.position_at((k + 0.5) / n); na, nb = _normal(a, p), _normal(b, p)
            if na is None or nb is None:
                continue
            ang = math.degrees(math.acos(max(-1.0, min(1.0, na.dot(nb)))))
            if ang > 180.0 - KNIFE_DEG:
                hit += 1
                if worst is None or 180 - ang < worst[0]:
                    worst = (180 - ang, p)
        good += hit > 1; lone += hit == 1
    if good:
        return "CONFIRMED", f"{good} edge(s) sharp along more than one point; sharpest {worst[0]:.0f} deg near {_xyz(worst[1])}"
    return ("UNRESOLVED", f"{lone} edge(s) sharp at a single point") if lone else ("UNRESOLVED", "no edge measures sharp at the points tried")


def _wedges(shape):
    """(how many outside edges are sharper than WEDGE, the sharpest in deg, where), measured at the middle of each edge"""
    from .quality import _edge_faces, _normal, TINY_EDGE
    n, worst = 0, None
    for lst in _edge_faces(shape).values():
        if len(lst) != 2 or lst[0][0].length < TINY_EDGE:
            continue
        (e, a), (_, b) = lst
        p = e.position_at(0.5); na, nb = _normal(a, p), _normal(b, p)
        if na is None or nb is None:
            continue
        inside = 180.0 - math.degrees(math.acos(max(-1.0, min(1.0, na.dot(nb)))))
        if inside < WEDGE and not shape.is_inside(p + (na + nb).normalized() * 1e-3):
            n += 1
            if worst is None or inside < worst[0]:
                worst = (inside, p)
    return (n, *worst) if n else None
