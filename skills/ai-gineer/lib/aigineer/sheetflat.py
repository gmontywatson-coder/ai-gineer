"""Unfold a bent sheet part and check that it can really be cut flat and bent on a press brake. Inches.

A bent part is made backwards: a flat blank is cut first, then bent one line at a time. So the 3D model is only
believable if its flat pattern exists and the brake can reach every bend. This module unfolds the solid (it does not
trust any flat pattern the model claims) and checks what the shop will meet:
- the flat pattern overlaps itself (two tabs or flanges that land on the same spot of the blank): cannot be cut;
- two parts of the blank closer than a cut can separate (kerf) or than a web can survive;
- a bend that ends inside material with no relief cut: tears or bulges at the bend end;
- a flange too short for the brake to hold, a hole or slot so close to a bend that it stretches;
- a bend that is not a straight line (a cone, a twist, a compound curve): not a press-brake bend;
- a folded corner modeled with no bend radius, or uneven thickness: not sheet metal at all;
- a channel narrower than its own flanges: the brake tooling may not fit, check the bend order;
- then the flat blank goes through the same cut rules as any plate (hole size, edge distance).

The unfold follows one skin of the sheet across its tangent bends: each flat face gets the rigid move that lays it
in the base face's plane, and each bend becomes a strip as long as its neutral line (K factor). It handles any tree
of flanges; a part whose skin closes on itself (a welded box) is reported as not unfoldable as one blank.
"""
import math
from dataclasses import dataclass, field

import numpy as np
from build123d import GeomType, Face, Wire, Vector, Matrix, Edge

K_DEFAULT = 0.44          # air-bending K factor (est); a vendor's own table wins
KERF = 0.010              # smallest gap a laser or waterjet can leave between two cut edges (est)
MIN_FLANGE_T = 4.0        # flange beyond the bend, x thickness, that a brake can hold (est; vendor table wins)


def _np(v):
    return np.array([v.X, v.Y, v.Z], dtype=float)


def _adjacency(shape):
    """faces list, {i: set(j)} over shared edges, {(i, j): edge}."""
    faces = shape.faces()
    buckets = {}
    for i, f in enumerate(faces):
        for e in f.edges():
            m = e.position_at(0.5)
            key = (round(m.X, 4), round(m.Y, 4), round(m.Z, 4), round(e.length, 4))
            buckets.setdefault(key, []).append((i, e))
    adj = {i: set() for i in range(len(faces))}
    shared = {}
    for lst in buckets.values():
        for x in range(len(lst)):
            for y in range(x + 1, len(lst)):
                (i, ei), (j, ej) = lst[x], lst[y]
                if i != j and ei.wrapped.IsSame(ej.wrapped):
                    adj[i].add(j); adj[j].add(i)
                    shared[(i, j)] = shared[(j, i)] = ei
    return faces, adj, shared


def _normal(face, p):
    try:
        return _np(face.normal_at(Vector(*p)))
    except Exception:
        return _np(face.normal_at())


def _tangent(fa, fb, e):
    p = _np(e.position_at(0.5))
    na, nb = _normal(fa, p), _normal(fb, p)
    return abs(abs(float(na @ nb)) - 1.0) < 2e-3


@dataclass
class Flat:
    ok: bool
    t: float = 0.0
    K: float = K_DEFAULT
    faces: dict = field(default_factory=dict)      # face index -> flat build123d Face (in the XY plane)
    bends: list = field(default_factory=list)      # dicts: parent, child, cyl, ri, angle, L, q1, a, t1, s range, M
    blank: object = None                           # union of the flat faces
    reason: str = ""
    adj: dict = field(default_factory=dict)


def _frame_matrix(rows, origin):
    """4x4 that maps x -> rows @ (x - origin)."""
    R = np.array(rows, dtype=float)
    T = -R @ np.asarray(origin, float)
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = T
    return M


def _apply(M, p):
    return (M[:3, :3] @ p) + M[:3, 3]


def _to_bd(M):
    return Matrix([list(map(float, M[0])), list(map(float, M[1])), list(map(float, M[2])), [0.0, 0.0, 0.0, 1.0]])


def thickness(shape, faces=None):
    """Sheet thickness from the concentric bend pairs, else from the closest parallel plane pair."""
    from .sheet import bends as _bends
    bs = _bends(shape)
    if bs:
        return float(np.median([b[1] for b in bs]))
    pl = [f for f in shape.faces() if f.geom_type == GeomType.PLANE and f.area > 1e-4]
    best = None
    for i, a in enumerate(pl):
        na, ca = _np(a.normal_at()), _np(a.center())
        for b in pl[i + 1:]:
            nb = _np(b.normal_at())
            if abs(abs(na @ nb) - 1) < 1e-4:
                d = abs((_np(b.center()) - ca) @ na)
                if d > 1e-4 and (best is None or d < best):
                    best = d
    return best or 0.0


def unfold(shape, t=None, K=K_DEFAULT):
    """Flat pattern of a bent sheet solid. Returns Flat; Flat.ok False with a reason when it can't be unfolded."""
    from .checkrun import own
    shape = own(shape)                       # laying faces flat writes extra curves onto the edges they came from: never the part's
    faces, adj, shared = _adjacency(shape)
    t = t or thickness(shape)
    if t <= 0:
        return Flat(False, reason="no sheet thickness found")
    planes = [i for i, f in enumerate(faces) if f.geom_type == GeomType.PLANE]
    if not planes:
        return Flat(False, t, K, reason="no flat face")
    root = max(planes, key=lambda i: faces[i].area)
    # one skin: everything reachable from the root across tangent edges
    skin, stack = {root}, [root]
    while stack:
        i = stack.pop()
        for j in adj[i]:
            if j not in skin and _tangent(faces[i], faces[j], shared[(i, j)]):
                skin.add(j); stack.append(j)
    bad = [i for i in skin if faces[i].geom_type not in (GeomType.PLANE, GeomType.CYLINDER)]
    if bad:
        g = faces[bad[0]].geom_type.name.lower()
        return Flat(False, t, K, reason=f"a bend that is not a straight line ({g} face): not a press-brake bend")
    f0 = faces[root]
    c0 = _np(f0.center()); n0 = _normal(f0, c0)
    u0 = np.cross(n0, [0, 0, 1.0]) if abs(n0[2]) < 0.9 else np.cross(n0, [1.0, 0, 0])
    u0 /= np.linalg.norm(u0); v0 = np.cross(n0, u0)
    M = {root: _frame_matrix([u0, v0, n0], c0)}
    flat = Flat(True, t, K, adj=adj)
    flat.faces[root] = f0.transform_shape(_to_bd(M[root]))
    # walk plane -> cylinder -> plane
    queue = [root]
    seen = {root}
    while queue:
        q = queue.pop(0)
        for c in adj[q]:
            if c not in skin or c in seen or faces[c].geom_type != GeomType.CYLINDER:
                continue
            cyl = faces[c]
            ax = cyl.axis_of_rotation
            a = _np(ax.direction); a /= np.linalg.norm(a); p0 = _np(ax.position)
            R = cyl.radius
            e1 = shared[(q, c)]
            q1 = _np(e1.position_at(0.5))
            nxt = [p for p in adj[c] if p in skin and p != q and faces[p].geom_type == GeomType.PLANE]
            if not nxt:
                cc = [p for p in adj[c] if p in skin and p != q and faces[p].geom_type == GeomType.CYLINDER]
                if cc:
                    return Flat(False, t, K, reason="two bends meet with no flat between them: unfold by hand")
                continue
            p = nxt[0]
            e2 = shared[(c, p)]
            q2 = _np(e2.position_at(0.5))
            r1 = (q1 - p0) - a * ((q1 - p0) @ a); r2 = (q2 - p0) - a * ((q2 - p0) @ a)
            r1h, r2h = r1 / np.linalg.norm(r1), r2 / np.linalg.norm(r2)
            th = math.acos(max(-1.0, min(1.0, float(r1h @ r2h))))
            sgn = 1.0 if a @ np.cross(r1h, r2h) > 0 else -1.0
            t1, t2 = sgn * np.cross(a, r1h), sgn * np.cross(a, r2h)
            n1, n2 = np.cross(a, t1), np.cross(a, t2)
            # skin normal points away from the axis on the outer skin: then the inner radius is R - t
            nq = _normal(faces[q], q1)
            outer = (nq @ r1h) > 0
            ri = R - t if outer else R
            ri = max(ri, 0.0)
            L = th * (ri + K * t)
            q2a = q2 + a * ((q1 - q2) @ a)
            Rm = np.column_stack([a, t1, n1]) @ np.column_stack([a, t2, n2]).T
            Tm = q1 + t1 * L - Rm @ q2a
            step = np.eye(4); step[:3, :3] = Rm; step[:3, 3] = Tm
            M[p] = M[q] @ step
            # the bend strip in the flat: walk its outline in order and unroll each point
            def unroll(x):
                rx = (x - p0) - a * ((x - p0) @ a)
                phi = math.atan2(float(sgn * (a @ np.cross(r1h, rx))), float(r1h @ rx))
                phi = min(max(phi, 0.0), th)
                y = q1 + a * ((x - q1) @ a) + t1 * (L * phi / th if th > 1e-9 else 0.0)
                return _apply(M[q], y)
            ow = cyl.outer_wire()
            pts = []
            for e in ow.order_edges() if hasattr(ow, "order_edges") else ow.edges():
                n = 2 if e.geom_type.name == "LINE" else 12
                seg = [unroll(_np(e.position_at(k / n))) for k in range(n + 1)]
                if pts and np.linalg.norm(seg[0] - pts[-1]) > np.linalg.norm(seg[-1] - pts[-1]):
                    seg = seg[::-1]
                pts += seg if not pts else seg[1:]
            s_all = [((_np(v) - q1) @ a) for v in cyl.vertices()]
            clean = [pts[0]]
            for v in pts[1:]:
                if np.linalg.norm(v - clean[-1]) > 1e-6:
                    clean.append(v)
            try:
                strip = Face(Wire.make_polygon([Vector(*v) for v in clean], close=True))
            except Exception:
                strip = None
            if strip is not None:
                flat.faces[c] = strip
            flat.faces[p] = faces[p].transform_shape(_to_bd(M[p]))
            flat.bends.append(dict(parent=q, child=p, cyl=c, ri=ri, angle=math.degrees(th), L=L,
                                   q1=_apply(M[q], q1), a=M[q][:3, :3] @ a, t1=M[q][:3, :3] @ t1,
                                   s=(min(s_all), max(s_all)), M=M[q], q1_3d=q1, a3=a, t1_3d=t1,
                                   t2_3d=t2, q2_3d=q2a, nq=nq))
            seen |= {c, p}
            queue.append(p)
    missing = [i for i in skin if i not in seen and faces[i].geom_type == GeomType.PLANE]
    if missing:
        flat.ok = False
        flat.reason = "part of the sheet is not reached through bends from the base face (a closed box or a weld): " \
                      "it is not one blank"
    try:
        blank = None
        for f in flat.faces.values():
            blank = f if blank is None else blank.fuse(f)
        flat.blank = blank.clean() if blank is not None else None
    except Exception:
        flat.blank = None
    flat.faces_3d = faces
    return flat


def _hull2d(pts):
    """Convex hull of points in the flat (z ~ 0): a bend strip is a convex quad."""
    P = sorted({(round(p[0], 7), round(p[1], 7)) for p in pts})
    if len(P) < 3:
        return [(x, y, 0.0) for x, y in P]
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return [(x, y, 0.0) for x, y in lo[:-1] + hi[:-1]]


def _inside(blank, x, y):
    try:
        return blank.is_inside(Vector(x, y, 0.0)) if hasattr(blank, "is_inside") else False
    except Exception:
        return False


def _area(s):
    try:
        return sum(f.area for f in s.faces()) if s is not None else 0.0
    except Exception:
        return 0.0


def flat_issues(part, K=None, min_flange=None):
    """Gate lines for a bent part (process sheet_metal). Fails: an overlapping blank, a bend that isn't straight,
    a folded corner with no radius. Reviews: tight gaps, unrelieved bend ends, short flanges, holes near bends,
    narrow channels."""
    from .quality import REVIEW
    from .sheet import bends as _bends, BEND_KEEPOUT, RELIEF, SHEET_VENDOR, _vendor, _alloy
    shape = part.shape
    tag = "SHEET FLAT:"
    out = []
    bs = _bends(shape)
    t = thickness(shape)
    if not bs:
        # a part sold as bent with no bend radius anywhere: folded plates unioned at a sharp corner
        big = [f for f in shape.faces() if f.geom_type == GeomType.PLANE and f.area > 20 * t * t]
        dirs = []
        for f in big:
            n = _np(f.normal_at())
            if not any(abs(abs(n @ d) - 1) < 1e-3 for d in dirs):
                dirs.append(n)
        if len(dirs) > 1:
            out.append(f"{tag} the sheet folds at a sharp corner with no bend radius: a brake can't make that. Model "
                       f"each fold as a bend with the vendor's inside radius so the flat pattern exists")
        return out
    vend = _vendor(part)
    if K is None:
        K = K_DEFAULT
        if vend == "scs" and "5052" in _alloy(part):
            tab = SHEET_VENDOR["scs"]["5052"]; tk = min(tab, key=lambda k: abs(k - t))
            if tab[tk][0]:
                K = tab[tk][0]
            min_flange = min_flange or tab[tk][2]
    min_flange = min_flange or MIN_FLANGE_T * t
    fl = unfold(shape, t, K)
    if not fl.ok:
        out.append(f"{tag} cannot unfold: {fl.reason}")
        return out
    idx = list(fl.faces)
    adj = fl.adj
    # 1. overlap and near-overlap of non-neighbor regions of the blank
    worst = None
    near = None
    for i_, i in enumerate(idx):
        for j in idx[i_ + 1:]:
            if j in adj[i]:
                continue
            fi, fj = fl.faces[i], fl.faces[j]
            try:
                inter = fi.intersect(fj)
                ar = _area(inter)
            except Exception:
                ar = 0.0
            if ar > 1e-5:
                c = fi.center()
                if worst is None or ar > worst[0]:
                    worst = (ar, i, j)
                continue
            try:
                d = fi.distance_to(fj)
            except Exception:
                continue
            # neighbors two steps apart (plane - bend - plane) touch along the strip edge: skip those
            if any(k in adj[i] and k in adj[j] for k in adj[i]):
                continue
            if d < max(t, KERF) and (near is None or d < near[0]):
                near = (d, i, j)
    if worst:
        ar, i, j = worst
        out.append(f"{tag} the flat pattern overlaps itself by {ar:.3f} sq in: two tabs or flanges land on the same "
                   f"spot of the blank, so it can't be cut and folded. Shorten or notch one of them, move one to "
                   f"another edge, or split the part and join the pieces")
    if near:
        d, i, j = near
        msg = (f"{tag} two edges of the blank are {d:.3f} apart (sheet {t:.3f}): ")
        if d < KERF:
            out.append(msg + "closer than a cut can separate them. Open the gap to at least the thickness")
        else:
            out.append(REVIEW + msg + "the web between them is thinner than the sheet and the cut may burn or tear "
                       "it. Open it to at least the thickness")
    # 2. per bend: relief, flange length, holes near the bend, angle
    blank = fl.blank
    relief = []
    for b in fl.bends:
        q1, a, t1, L = b["q1"], b["a"], b["t1"], b["L"]
        smin, smax = b["s"]
        # just inside the parent flat, just past each end of the bend: material there means the bend line ends
        # in the sheet and nothing frees it (no relief notch)
        dl = max(0.25 * t, 0.005)
        ends = [q1 - t1 * dl + a * (smin - dl), q1 - t1 * dl + a * (smax + dl)]
        if blank is not None:
            stuck = [e for e in ends if _inside(blank, e[0], e[1])]
            if stuck:
                relief.append((len(stuck), max(RELIEF["w_min"], RELIEF["w_t"] * t), b["ri"] + t + RELIEF["depth_extra"]))
        # flange beyond the bend, measured on the child face away from the bend line
        fc = fl.faces_3d[b["child"]]
        ext = max(((_np(v) - b["q2_3d"]) @ b["t2_3d"]) for v in fc.vertices()) if fc.vertices() else 0.0
        if ext < min_flange * 0.999:
            msg = (f"{tag} a flange is {ext:.3f} long past its bend; a press brake needs about {min_flange:.3f} "
                   f"({'vendor' if vend else 'about 4x thickness, est'}) to hold it")
            out.append((REVIEW + msg) if ext >= 0.5 * min_flange else msg + ": it can't be bent as drawn")
        if b["angle"] > 135.0:
            out.append(REVIEW + f"{tag} a {b['angle']:.0f} deg bend is past what most shops brake in one hit "
                       "(hems and tight returns need special tooling); check with the shop")
    if relief:
        n = sum(r[0] for r in relief); w = max(r[1] for r in relief); dep = max(r[2] for r in relief)
        out.append(REVIEW + f"{tag} {n} bend end(s) run into the sheet with no relief: the corner tears or bulges. "
                   f"Cut a relief at least {w:.3f} wide and {dep:.3f} deep there, or end the bend at an edge")
    # 3. holes and slots too close to a bend line (they stretch)
    keep = BEND_KEEPOUT["hole_t"] * t
    fail = BEND_KEEPOUT["fail_t"] * t
    near_holes = []
    for b in fl.bends:
        q1, a, t1, L = b["q1"], b["a"], b["t1"], b["L"]
        lines = [Edge.make_line(Vector(*(q1 + a * b["s"][0])), Vector(*(q1 + a * b["s"][1]))),
                 Edge.make_line(Vector(*(q1 + t1 * L + a * b["s"][0])), Vector(*(q1 + t1 * L + a * b["s"][1])))]
        for k in (b["parent"], b["child"]):
            f = fl.faces.get(k)
            if f is None:
                continue
            for w in f.inner_wires():
                near_holes.append((min(w.distance_to(ln) for ln in lines), keep + b["ri"]))
    cross = [x for x in near_holes if x[0] < 1e-4]
    bad = [x for x in near_holes if 1e-4 <= x[0] < fail]
    soft = [x for x in near_holes if fail <= x[0] < x[1]]
    if bad:
        d, lim = min(bad)
        out.append(f"{tag} {len(bad)} hole(s) or slot(s) as close as {d:.3f} to a bend line (sheet {t:.3f}): they "
                   f"tear or oval when bent. Keep them at least {lim:.3f} away, or cut a relief slot along the bend")
    if soft:
        d, lim = min(soft)
        out.append(REVIEW + f"{tag} {len(soft)} hole(s) or slot(s) as close as {d:.3f} to a bend line, under the "
                   f"{lim:.3f} (2.5x t + bend radius) that keeps them round")
    if cross:
        out.append(REVIEW + f"{tag} {len(cross)} cut(s) run into a bend line: the bend follows the cut and the flange "
                   "goes soft there. Fine only as a deliberate relief")
    # 4. channel narrower than its own flanges: brake tooling and bend order
    by_parent = {}
    for b in fl.bends:
        by_parent.setdefault(b["parent"], []).append(b)
    for pid, lst in by_parent.items():
        for i_, b1 in enumerate(lst):
            for b2 in lst[i_ + 1:]:
                if abs(abs(b1["a3"] @ b2["a3"]) - 1) > 1e-3:
                    continue
                side1 = np.sign(b1["t2_3d"] @ b1["nq"]); side2 = np.sign(b2["t2_3d"] @ b2["nq"])
                if side1 != side2 or side1 == 0:
                    continue
                gap = abs((b2["q1_3d"] - b1["q1_3d"]) @ b1["t1_3d"])
                h = []
                for b in (b1, b2):
                    fc = fl.faces_3d[b["child"]]
                    h.append(max(((_np(v) - b["q2_3d"]) @ b["t2_3d"]) for v in fc.vertices()))
                if gap < max(h):
                    out.append(REVIEW + f"{tag} a channel {gap:.3f} wide has flanges up to {max(h):.3f} tall: the "
                               "second bend may hit the first flange or the brake punch. Check the bend order and "
                               "tooling with the shop, or make the channel wider than its flanges")
    # 5. the blank as a cut plate: hole sizes, edge distance
    if blank is not None:
        try:
            from types import SimpleNamespace
            from build123d import extrude
            from .sheet import sheet_issues
            plate = extrude(blank, amount=t)
            cut = sheet_issues(SimpleNamespace(shape=plate, grade=part.grade, note=part.note, vendor=part.vendor,
                                               mat=part.mat, process="laser"), "laser")
            out += [x.replace("DFM laser:", f"{tag} blank (laser):") for x in cut]
        except Exception:
            pass
    return out


def flat_png(part, path, K=None):
    """Picture of the flat blank: each flat face and bend strip outlined, overlaps shaded. For the review."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fl = unfold(part.shape, K=K or K_DEFAULT)
    fig, ax = plt.subplots(figsize=(8, 6)); ax.set_aspect("equal"); ax.axis("off")
    for k, f in fl.faces.items():
        for w in [f.outer_wire()] + list(f.inner_wires()):
            xs, ys = [], []
            for e in w.edges():
                for j in range(9):
                    p = e.position_at(j / 8); xs.append(p.X); ys.append(p.Y)
            ax.plot(xs, ys, color="k" if k not in [b["cyl"] for b in fl.bends] else "tab:blue", lw=0.8)
    keys = list(fl.faces)
    for i_, i in enumerate(keys):
        for j in keys[i_ + 1:]:
            if j in fl.adj.get(i, ()):
                continue
            try:
                inter = fl.faces[i].intersect(fl.faces[j])
                for f in (inter.faces() if inter is not None else []):
                    if f.area > 1e-5:
                        pts = [f.outer_wire().position_at(k / 64) for k in range(65)]
                        ax.fill([q.X for q in pts], [q.Y for q in pts], color="tab:red", alpha=0.5)
            except Exception:
                pass
    ax.set_title(f"flat pattern (bends in blue, overlaps in red), t {fl.t:.3f}, K {fl.K}", fontsize=9)
    fig.savefig(path, dpi=120); plt.close(fig)
    return fl


def flat_dxf(part, path, K=None):
    """Write the flat blank as DXF for the vendor (bend lines not drawn). Returns the Flat."""
    from build123d import ExportDXF
    fl = unfold(part.shape, K=K or K_DEFAULT)
    if fl.ok and fl.blank is not None:
        ex = ExportDXF()
        ex.add_shape(fl.blank)
        ex.write(path)
    return fl
