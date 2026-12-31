"""The mesh screen for working checks: which faces of two solids come near each other, and the distance between just those.

The kernel's exact distance compares every face of one solid with every face of the other: 23 s for a printed rim
against its tread. Most of that proves that faces inches apart are inches apart. Here a fine display mesh of each solid
finds, in milliseconds, the faces that could be within reach, and the kernel measures those faces exactly.

This is advice, not proof, so only Module.check_changed uses it. A full check (Module.check, the package check, every export)
leaves out only what is sure to be too far apart (within.py). What the screen rests on:
- a mesh must have triangles on each face and match the exact area, and the true surface and edges are SAMPLED once between
  mesh points to see how far the mesh strays. That stray, doubled, widens the search on both sides. A sample is not a bound: a
  surface could stray further between the samples than at them. No case of that has been found, and none has been ruled out;
- a mesh that fails any of this is not used, and the pair gets the kernel's full solid-to-solid distance;
- a solid buried whole inside another has no nearby faces, so every body of each part is tested for that as well.
AIGINEER_FULL_DISTANCE=1 turns the screen off in the working check too, and makes that check reuse nothing."""
import math, os

from .kernel import cls

DEFL = 0.002            # mesh deflection asked for (in)
ANG = 0.35              # and angular deflection (rad)
MAX_STRAY = 0.02        # a mesh that strays further than this from the true surface is not used
MANY = 4000             # face pairs in reach beyond which an overlap test is quicker than a distance
AREA_TOL = 0.02         # mesh area against exact area
STATS = dict(meshes=0, refused=0)


def enabled():
    return os.environ.get("AIGINEER_FULL_DISTANCE", "") not in ("1", "yes", "true")


def mesh(shape):
    """Mesh facts for a shape: dict(stray=, faces=, boxes=, count= (triangles) per face, points=[one vertex per body]) or None if it can't be trusted.
    Kept with the exact body it was made for; the mesh itself sits on the kernel shape, so a moved copy shares it."""
    from .fingerprint import _get
    return _get(shape, "near_mesh", lambda: _mesh(shape))


def _mesh(shape):
    STATS["meshes"] += 1
    try:
        m = _mesh_checked(shape)
    except Exception:
        m = None
    if m is None:
        STATS["refused"] += 1
    return m


def _mesh_checked(shape):
    """The mesh facts, measured on a mesh made for this body."""
    from . import fingerprint as fp
    BRep_Tool, Loc = cls("BRep", "BRep_Tool"), cls("TopLoc", "TopLoc_Location")
    Surf, Curve = cls("BRepAdaptor", "BRepAdaptor_Surface"), cls("BRepAdaptor", "BRepAdaptor_Curve")
    PLANE = cls("GeomAbs", "GeomAbs_SurfaceType").GeomAbs_Plane
    LINE = cls("GeomAbs", "GeomAbs_CurveType").GeomAbs_Line
    cls("BRepMesh", "BRepMesh_IncrementalMesh")(shape.wrapped, DEFL, False, ANG, False)
    import numpy as np
    stray, area = 0.0, 0.0
    placed, boxes, count = [], [], []
    for f in shape.faces():
        loc = Loc()
        t = BRep_Tool.Triangulation_s(f.wrapped, loc)
        if t is None or t.NbTriangles() == 0:
            return None                                # a face with no mesh would be invisible to the search
        n = t.NbTriangles()
        X = [(p.X(), p.Y(), p.Z()) for p in (t.Node(i) for i in range(1, t.NbNodes() + 1))]
        W = X if loc.IsIdentity() else [(p.X(), p.Y(), p.Z()) for p in (t.Node(i).Transformed(loc.Transformation())
                                                                          for i in range(1, t.NbNodes() + 1))]
        w = np.array(W)
        placed.append(f.wrapped); boxes.append(np.concatenate([w.min(0), w.max(0)])); count.append(n)
        ad = Surf(f.wrapped, True)
        flat = ad.GetType() == PLANE
        inv = None if loc.IsIdentity() else loc.Transformation().Inverted()
        uv = None
        if not flat:
            if not t.HasUVNodes():
                return None
            uv = [(q.X(), q.Y()) for q in (t.UVNode(i) for i in range(1, t.NbNodes() + 1))]
        for k in range(1, n + 1):
            tri = t.Triangle(k)
            a, b, c = tri.Value(1) - 1, tri.Value(2) - 1, tri.Value(3) - 1
            A, B, C = X[a], X[b], X[c]
            ux, uy, uz = B[0] - A[0], B[1] - A[1], B[2] - A[2]
            vx, vy, vz = C[0] - A[0], C[1] - A[1], C[2] - A[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            nn = math.sqrt(nx * nx + ny * ny + nz * nz)
            area += nn / 2
            if flat or nn < 1e-12:
                continue
            # the true surface at the triangle's middle, against the triangle's plane
            q = ad.Value((uv[a][0] + uv[b][0] + uv[c][0]) / 3, (uv[a][1] + uv[b][1] + uv[c][1]) / 3)
            if inv is not None:
                q = q.Transformed(inv)
            d = abs((q.X() - A[0]) * nx + (q.Y() - A[1]) * ny + (q.Z() - A[2]) * nz) / nn
            if d > stray:
                stray = d
        # the true edges between mesh points: a hole's rim is a polygon in the mesh
        for e in f.edges():
            if BRep_Tool.Degenerated_s(e.wrapped):
                continue
            pg = BRep_Tool.PolygonOnTriangulation_s(e.wrapped, t, loc)
            if pg is None:
                return None
            cv = Curve(e.wrapped)
            if cv.GetType() == LINE:
                continue
            if not pg.HasParameters():
                return None
            ts = [pg.Parameter(i) for i in range(1, pg.NbNodes() + 1)]
            for a, b in zip(ts, ts[1:]):
                stray = max(stray, _off_chord(cv.Value(a), cv.Value(b), cv.Value((a + b) / 2)))
        if stray > MAX_STRAY:
            return None
    exact = fp.area(shape)
    if exact <= 0 or abs(area - exact) > AREA_TOL * exact:
        return None
    pts = []
    for s in shape.solids():
        v = s.vertices()
        if not v:
            return None
        pts.append((v[0].X, v[0].Y, v[0].Z))
    return dict(stray=stray, faces=placed, boxes=np.array(boxes), count=np.array(count), points=pts) if pts else None


def _off_chord(p, q, m):
    dx, dy, dz = q.X() - p.X(), q.Y() - p.Y(), q.Z() - p.Z()
    L2 = dx * dx + dy * dy + dz * dz
    ex, ey, ez = m.X() - p.X(), m.Y() - p.Y(), m.Z() - p.Z()
    if L2 < 1e-24:
        return math.sqrt(ex * ex + ey * ey + ez * ez)
    t = max(0.0, min(1.0, (ex * dx + ey * dy + ez * dz) / L2))
    return math.sqrt((ex - t * dx) ** 2 + (ey - t * dy) ** 2 + (ez - t * dz) ** 2)


# ---------------- the search ----------------
def reach(a, b, dist, boxes=None):
    """Faces of a and of b that could be within dist of each other: (faces, faces), ([], []) when there are none, or
    None when the meshes can't be trusted for this pair. boxes: the two bounding boxes, if already known."""
    import numpy as np
    ba, bb = boxes or (_box(a), _box(b))
    for again in (False, True):
        ma, mb = mesh(a), mesh(b)
        if ma is None or mb is None:
            return None
        tol = dist + 2 * ma["stray"] + 2 * mb["stray"] + 1e-4
        if gap(ba, bb) > tol:
            return [], []
        # only faces whose own box comes near the other part can matter; twice, as each side trims the other
        ia = np.flatnonzero(_gaps(ma["boxes"], np.array(bb)) <= tol)
        ib = np.flatnonzero(_gaps(mb["boxes"], np.array(ba)) <= tol)
        if len(ia) and len(ib):
            ia = ia[_gaps(ma["boxes"][ia], _hull(mb["boxes"][ib])) <= tol]
        if len(ia) and len(ib):
            ib = ib[_gaps(mb["boxes"][ib], _hull(ma["boxes"][ia])) <= tol]
        if not len(ia) or not len(ib):
            return [], []
        s = cls("BRepExtrema", "BRepExtrema_ShapeProximity")(tol)
        s.LoadShape1(_compound(_faces(ma, ia))); s.LoadShape2(_compound(_faces(mb, ib)))
        if s.ElementSet1().Size() == ma["count"][ia].sum() and s.ElementSet2().Size() == mb["count"][ib].sum():
            break
        if again:
            return None                                # it is not looking at the meshes that were checked
        for x in (a, b):                               # something dropped or replaced a mesh: make and check it again
            x.__dict__["_aig_memo"].pop("near_mesh", None)
    s.Perform()
    ka, kb = _keys(s.OverlapSubShapes1(), len(ia)), _keys(s.OverlapSubShapes2(), len(ib))
    if bool(ka) != bool(kb):
        return None
    return [s.GetSubShape1(k) for k in ka], [s.GetSubShape2(k) for k in kb]


def _gaps(boxes, b):
    """gap() of many boxes against one"""
    import numpy as np
    return np.maximum(boxes[:, :3] - b[3:], b[:3] - boxes[:, 3:]).max(1)


def _hull(boxes):
    import numpy as np
    return np.concatenate([boxes[:, :3].min(0), boxes[:, 3:].max(0)])


def _faces(m, idx):
    loc = m.get("at")
    return [m["faces"][i] if loc is None else m["faces"][i].Moved(loc) for i in idx]


def moved(s, off):
    """s shifted by off, knowing everything already measured on s (its mesh is shared, its box and points shift along)."""
    from build123d import Pos
    from .fingerprint import _memo
    m = mesh(s)
    out = Pos(*off) * s
    mm = _memo(out)
    if m is not None:
        import numpy as np
        mm["near_mesh"] = dict(m, points=[tuple(p[i] + off[i] for i in range(3)) for p in m["points"]],
                               boxes=m["boxes"] + np.array(list(off) * 2), at=_shift(off))
        mm["inside"] = lambda p, t=_inside(s): t(_P(p.X - off[0], p.Y - off[1], p.Z - off[2]))
    return out


def _shift(off):
    t = cls("gp", "gp_Trsf")()
    t.SetTranslation(cls("gp", "gp_Vec")(*map(float, off)))
    return cls("TopLoc", "TopLoc_Location")(t)


def shifted(box, off):
    return tuple(box[i] + off[i % 3] for i in range(6))


def gap(ba, bb):
    """Distance between two boxes along their widest-apart axis (never more than the distance between what's in them)."""
    return max(ba[0] - bb[3], bb[0] - ba[3], ba[1] - bb[4], bb[1] - ba[4], ba[2] - bb[5], bb[2] - ba[5])


def _keys(m, faces):
    """Ids in the kernel's result map. Its two Python bindings iterate it differently, so ask it id by id, and make
    sure every id it holds was found."""
    out, n = [], m.Extent()
    k = 0
    while len(out) < n:
        if k > faces:
            raise Untrusted
        if m.IsBound(k):
            out.append(k)
        k += 1
    return out


def _box(s):
    from .bounds import box
    return box(s)


def buried(a, b, boxes=None):
    """True if some body of one part starts inside the other (only then can they overlap with no surfaces near)."""
    ba, bb = boxes or (_box(a), _box(b))
    for p, q, bp in ((a, b, ba), (b, a, bb)):
        x0, y0, z0, x1, y1, z1 = bp
        for x, y, z in mesh(q)["points"]:
            if x0 - 1e-6 <= x <= x1 + 1e-6 and y0 - 1e-6 <= y <= y1 + 1e-6 and z0 - 1e-6 <= z <= z1 + 1e-6:
                if _inside(p)(_P(x, y, z)):
                    return True
    return False


class _P:
    __slots__ = ("X", "Y", "Z")

    def __init__(self, x, y, z):
        self.X, self.Y, self.Z = x, y, z


def _inside(shape):
    from .fingerprint import _get
    from .kernel import Inside
    return _get(shape, "inside", lambda: Inside(shape))


def _compound(faces):
    c = cls("TopoDS", "TopoDS_Compound")()
    b = cls("BRep", "BRep_Builder")()
    b.MakeCompound(c)
    for f in faces:
        b.Add(c, f)
    return c


def distance_within(a, b, dist, boxes=None, touching=False):
    """The exact distance between two solids if it is under dist, else None ("not under dist"). Raises Untrusted when
    the meshes can't be used: the caller then asks the kernel for the full distance.
    touching=True: the caller will measure the overlap of anything that touches, so when very many faces are in reach
    this returns 0.0 ("may touch") at once; the overlap decides, and the exact distance would only delay it."""
    r = reach(a, b, dist, boxes)
    if r is None:
        raise Untrusted
    if buried(a, b, boxes):
        return 0.0
    if not r[0]:
        return None
    if touching and len(r[0]) * len(r[1]) > MANY:
        return 0.0
    x = cls("BRepExtrema", "BRepExtrema_DistShapeShape")()
    x.LoadS1(_compound(r[0])); x.LoadS2(_compound(r[1]))
    x.Perform()
    if not x.IsDone():
        raise Untrusted
    d = x.Value()
    return d if d < dist else None


class Untrusted(Exception):
    """No mesh of this shape can be relied on for the search."""
