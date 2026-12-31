"""The kernel's distance between two whole solids, when all that matters is whether it is under a limit.

Shape.distance_to asks two things: is a corner of one solid inside the other, and how far is each face, edge and corner of one from each of the
other's. Between a planet gear and its ring that is 221 faces against 437, and nearly all of it proves that teeth on opposite sides of the ring are
inches apart. A check needs the distance only when it is under a limit, so this asks the kernel the same two things, less what can't matter:
- two faces that are sure to be the limit or more apart (bounds.py). Their edges and corners are too;
- a corner outside the sure box of a body: it can't be inside that body;
- all but one of the corners of a face that is sure to stay clear of the other solid's skin: it doesn't cross it, so they are all inside or all outside.
Everything else is measured by the kernel on the real faces. So an answer under the limit is the whole solids' answer, and "not under it" is
proved. That is the difference from nearby.py, which finds its faces with a mesh, and why a full check may use this and not that.
Where the kernel gives no answer the caller measures the whole solids, and AIGINEER_FULL_DISTANCE=1 has it do so every time."""
from . import bounds
from .kernel import cls
from .nearby import _compound, _shift

INSIDE = 1e-3                              # how the kernel's own distance between two single bodies asks whether a corner is inside


def under(a, b, limit, off=(0.0, 0.0, 0.0)):
    """a shifted by off, against b. -> (distance, distance) if it is under limit, else (None, a distance they are sure to be apart).
    Raises Unfinished when the kernel has no answer."""
    import numpy as np
    A, B = bounds.faces(a).shifted(off), bounds.faces(b)
    far = bounds.apart(A, B)
    if _corner_inside(a, b, far, off) or _corner_inside(b, a, far.T, [-x for x in off]):
        return 0.0, 0.0
    near = far < limit
    if not near.any():
        return None, float(far.min())
    I, J = near.any(1), near.any(0)
    loc = _shift(off) if any(off) else None
    x = cls("BRepExtrema", "BRepExtrema_DistShapeShape")()
    x.LoadS1(_compound([A.of[i].wrapped if loc is None else A.of[i].wrapped.Moved(loc) for i in np.flatnonzero(I)]))
    x.LoadS2(_compound([B.of[i].wrapped for i in np.flatnonzero(J)]))
    x.Perform()
    if not x.IsDone():
        raise Unfinished
    d = x.Value()
    far[np.ix_(I, J)] = d                               # every face taken was measured against every other one taken
    return (d, d) if d < limit else (None, float(far.min()))


def _corner_inside(a, b, far, off):
    """Is a corner of a, shifted by off, inside a body of b? far: how far each face of a is sure to be from each of b's."""
    import numpy as np
    P, of = _corners(a)
    P = P + np.array(off, dtype=float)
    boxes = [(x, (P >= x[:3]).all(1) & (P <= x[3:]).all(1)) for x, _ in _bodies(b)]
    if not any(i.any() for _, i in boxes):
        return False
    group = np.arange(len(P))
    for f in np.flatnonzero((far > 2 * INSIDE).all(1)):          # corners joined through such faces share one answer
        g = np.unique(group[of[f]])
        if len(g) > 1:
            group[np.isin(group, g[1:])] = g[0]
    ask = np.zeros(len(P), bool); ask[np.unique(group, return_index=True)[1]] = True
    Pnt, IN = cls("gp", "gp_Pnt"), cls("TopAbs", "TopAbs_State").TopAbs_IN
    for (_, i), (_, body) in zip(boxes, _bodies(b)):
        for p in P[i & ask]:
            body.Perform(Pnt(*map(float, p)), INSIDE)
            if body.State() == IN:
                return True
    return False


def _corners(s):
    """(every corner, the numbers of the corners of each face in turn)"""
    from .fingerprint import _get

    def make():
        import numpy as np
        T, at, P, of = cls("BRep", "BRep_Tool"), {}, [], []
        for f in bounds.faces(s).of:
            q = []
            for v in f.vertices():
                p = T.Pnt_s(v.wrapped); k = (p.X(), p.Y(), p.Z())
                if k not in at:
                    at[k] = len(P); P.append(k)
                q.append(at[k])
            of.append(q)
        return np.array(P, dtype=float).reshape(-1, 3), of
    return _get(s, "corners", make)


def _bodies(s):
    from .fingerprint import _get
    import numpy as np
    return _get(s, "bodies", lambda: [(np.array(bounds.box(x)), cls("BRepClass3d", "BRepClass3d_SolidClassifier")(x.wrapped)) for x in s.solids()])


class Unfinished(Exception):
    """The kernel gave no distance for these faces."""
