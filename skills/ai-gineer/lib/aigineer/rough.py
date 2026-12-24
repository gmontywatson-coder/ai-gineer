"""Rough-first clearance: a mesh lower bound on the distance between two solids, so the exact (slow) distance runs
only on pairs that could be close. The bound is safe, not a guess: every point of a part's surface lies within
(largest triangle circumradius + tessellation deflection) of one of its mesh vertices, so
    true distance >= nearest vertex-to-vertex distance - cover(A) - cover(B).
A pair whose bound already clears the rule is clear. One part fully inside the other has far-apart surfaces but
zero distance, so a pair is skipped only after a point of each is shown to be outside the other."""
import math

_MESH = {}


def _cover(shape, key, defl):
    hit = _MESH.get(key)
    if hit is not None:
        return hit
    import numpy as np
    from scipy.spatial import cKDTree
    verts, tris = shape.tessellate(defl, 0.5)
    P = np.array([(v.X, v.Y, v.Z) for v in verts])
    T = np.array(tris, dtype=int) if len(tris) else np.zeros((0, 3), dtype=int)
    R = 0.0
    if len(T):
        a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
        la, lb, lc = (np.linalg.norm(b - c, axis=1), np.linalg.norm(c - a, axis=1), np.linalg.norm(a - b, axis=1))
        area2 = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            circ = np.where(area2 > 1e-12, la * lb * lc / (2 * area2), np.maximum(np.maximum(la, lb), lc))
        # a sliver's circumradius is huge; the nearest vertex is never farther than the longest side
        R = float(np.max(np.minimum(circ, np.maximum(np.maximum(la, lb), lc))))
    hit = (cKDTree(P), P, R + 1.5 * defl)
    _MESH[key] = hit
    return hit


def lower_bound(a, b, ka, kb, defl=0.01):
    """Safe lower bound on the distance between solids a and b (in), or 0.0 when it cannot be shown."""
    try:
        ta, Pa, ca = _cover(a, ka, defl)
        tb, Pb, cb = _cover(b, kb, defl)
        d, _ = tb.query(Pa, k=1)
        lb = float(d.min()) - ca - cb
        if lb <= 0:
            return 0.0
        from build123d import Vector
        if a.is_inside(Vector(*Pb[0])) or b.is_inside(Vector(*Pa[0])):
            return 0.0
        return lb
    except Exception:
        return 0.0
