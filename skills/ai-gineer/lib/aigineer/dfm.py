"""Design-for-manufacture checks that run on every made part (part_issues calls dfm_issues).

Why this exists: parts passed the geometry gate (one clean solid, true curves) and still could
not be made: sharp inside corners an end mill can't cut, die-cast walls with no draft, angled features that need
extra setups, holes too deep for their size, no datums or tolerances on parts that locate bearings. These checks
read the solid itself, by process, and say what a shop would say. Background and numbers: references/dfm.md.

Per-part inputs (Part fields): process, tool_axes (milling directions, default: the part's thinnest axis, both
ways), pull (die cast / molded draw direction, default +z), gdt (datum and tolerance callouts).
Numbers are (est) shop defaults from public DFM guides; tune them in DFM below, never per part.
"""
import math
import re
from build123d import GeomType, Vector
from .kernel import forget_probe, probe_of

DFM = dict(
    inside_r_min=0.005,       # guide: absolute minimum inside corner radius (tiny tools, slow, special order)
    inside_r_rec=0.030,       # guide: recommended inside corner radius (standard tooling)
    deep_pocket_r_rec=0.060,  # guide: recommended for deep pockets (less tool deflection)
    hole_ld_review=6.0,       # drilled hole depth / dia above this asks for a look (peck / gun drill)
    hole_ld_fail=12.0,
    draft_min_deg=0.5,        # die cast / molded walls along the pull need at least this (1 to 2 deg typical)
    angled_review=2,          # milled features not on a part axis: this many or more asks for a look (setups)
)
MILLED = ("cnc_mill", "cnc", "router", "cnc_mill_5ax", "cnc_mill_3p2", "manual_mill")
TURNED = ("cnc_lathe", "mill_turn", "swiss", "manual_lathe")
TOOL_R = (1 / 64, 1 / 32, 1 / 16, 3 / 32, 1 / 8, 3 / 16, 1 / 4, 5 / 16, 3 / 8, 1 / 2)   # stock end mill radii
MACH = dict(            # machining/checks.md [M1][M3][M4][M5]
    r_depth=(3.0, 5.0),       # corner r vs pocket wall depth: r < d/3 review, r < d/5 fail
    radius_family=3,          # more distinct inside radii than this: review (each is a tool change)
    turn_r_min=0.008,         # lathe inside corner: under this review; insert nose 1/64 [T16][T26]
)
PLATE = ("waterjet", "router", "laser", "laser_co2", "plasma", "punch", "sheet_metal")   # sheet.py rules by process
SHEET = dict(hole_min_t=1.0, edge_min_t=2.0, bend_r_min_t=1.0, flange_min_t=4.0, hole_to_bend_t=2.0)  # HCL, NASA 3.4.1
PULLED = ("die_cast", "molded", "inj_mold", "printed_mold", "urethane_cast", "sand_cast", "sand_print",
          "investment_cast", "perm_mold", "mim", "forged", "pm_sinter")
TOL_CHEAP = 0.005             # guide: standard machining tolerance (baseline cost)
TOL_COSTLY = 0.002            # guide: tighter than this costs +25-50% lead time; 0.0005 is +100-200%
AXES = (Vector(1, 0, 0), Vector(0, 1, 0), Vector(0, 0, 1))


def _par(a, b, tol=1e-3):
    return abs(abs(a.normalized().dot(b.normalized())) - 1.0) < tol


def default_tool_axes(shape):
    bb = shape.bounding_box()
    ext = [bb.size.X, bb.size.Y, bb.size.Z]
    return [AXES[ext.index(min(ext))]]


def _edge_map(shape):
    m = {}
    for f in shape.faces():
        for e in f.edges():
            m.setdefault(hash(e), []).append((e, f))
    return m


def _in(shape, q):
    """shape.is_inside(q), without loading the shape again for every point"""
    return probe_of(shape).inside(q)


def _concave(shape, p, na, nb, eps=2e-3):
    """True if the edge at p is an inside (concave) corner: both points pushed off the edge along the two
    normal differences land in material. Convex edges: both land outside."""
    d1, d2 = na - nb, nb - na
    if d1.length < 1e-6:
        return False
    try:
        return _in(shape, p + d1.normalized() * eps) and _in(shape, p + d2.normalized() * eps)
    except Exception:
        return False


def _way_in(shape, starts, out):
    """True only when every start point is in the air and nothing is above it along out. Anything the kernel can't answer is a no."""
    try:
        return all(probe_of(shape).clear(q, out) for q in starts)
    except Exception:
        return False


def _from_another_side(shape, points, normals, along, axes):
    """A part milled from several sides: can this inside corner be the foot of a wall, where a cutter coming from another listed side leaves
    it by itself? normals: the two faces' outward normals at the corner. One of them has to be the floor of such a cut (it faces a listed
    direction, and the corner runs square to it), and that cutter has to get in: nothing above the floor, at the corner and one small
    tool diameter out from the wall, at every point given. One listed direction means no other side, so nothing is let off."""
    if not axes or len(axes) < 2:
        return False
    for floor, wall in (normals, normals[::-1]):
        if abs(floor.dot(wall)) > 0.02 or _par(floor, along) or not any(_par(floor, a, 2e-3) for a in axes):
            continue
        if _way_in(shape, [p + floor * 2e-3 + wall * w for p in points for w in (2e-3, DFM["inside_r_rec"], 2 * DFM["inside_r_rec"])], floor):
            return True
    return False


def _foot_fillet(shape, f, ax, r, axes):
    """The same question for a rounded corner: is this fillet the foot of a wall (cut by the corner of the tool), not a corner the tool's side goes round?"""
    try:
        ln = [e for e in f.edges() if e.geom_type == GeomType.LINE and _par(e.position_at(1) - e.position_at(0), ax.direction, 2e-3)]
        if len(ln) != 2:
            return False
        n = [f.normal_at(e.position_at(0.5)).normalized() for e in ln]
        mid = [ax.position + ax.direction * (ln[0].position_at(t) - ax.position).dot(ax.direction) for t in (0.05, 0.5, 0.95)]     # the fillet's own axis
        for floor, wall in ((n[0], n[1]), (n[1], n[0])):
            if abs(floor.dot(wall)) < 0.02 and any(_par(floor, a, 2e-3) for a in axes) and not _par(floor, ax.direction):
                if _way_in(shape, [c + wall * w for c in mid for w in (0.0, 2 * DFM["inside_r_rec"])], floor):
                    return True
    except Exception:
        pass
    return False


def sharp_inside_corners(shape, axes, limit=4000):
    """Concave straight edges between two flat faces that run along a milling axis: an end mill can't cut them. On a part milled from several
    sides, not the ones another listed side cuts as the foot of a wall."""
    hits = []
    for i, (k, lst) in enumerate(_edge_map(shape).items()):
        if i > limit:
            break
        if len(lst) != 2:
            continue
        (e, fa), (_, fb) = lst
        if e.geom_type != GeomType.LINE or fa.geom_type != GeomType.PLANE or fb.geom_type != GeomType.PLANE:
            continue
        d = e.position_at(1) - e.position_at(0)
        if d.length < 1e-4 or (axes is not None and not any(_par(d, a, 2e-3) for a in axes)):
            continue
        p = e.position_at(0.5)
        try:
            na, nb = fa.normal_at(p), fb.normal_at(p)
        except Exception:
            continue
        if abs(na.dot(nb)) > 0.999:
            continue
        if _concave(shape, p, na, nb) and not _from_another_side(shape, [e.position_at(t) for t in (0.05, 0.5, 0.95)], (na, nb), d, axes):
            hits.append(p)
    return hits


def _cyl(face):
    try:
        ax = face.axis_of_rotation if hasattr(face, "axis_of_rotation") else None
    except Exception:
        ax = None
    try:
        r = face.radius
    except Exception:
        r = None
    return ax, r


def _drilled(shape, ax, r, f):
    """A round hole that something else breaks into is still a hole: somewhere along this face the bore is whole all the way round."""
    d = ax.direction
    u = d.cross(Vector(1, 0, 0)) if abs(d.X) < 0.9 else d.cross(Vector(0, 1, 0)); u = u.normalized(); v = d.cross(u)
    zs = [(e.position_at(t) - ax.position).dot(d) for e in f.edges() for t in (0.0, 0.5)]
    try:
        for t in (0.1, 0.5, 0.9):
            c = ax.position + d * (min(zs) + (max(zs) - min(zs)) * t)
            ring = [u * math.cos(k * math.pi / 6) + v * math.sin(k * math.pi / 6) for k in range(12)]
            if all(_in(shape, c + q * (r + 2e-3)) for q in ring) and not any(_in(shape, c + q * (r - 2e-3)) for q in ring):
                return True
    except Exception:
        pass
    return False


def small_inside_radii(shape, axes, r_lim):
    """Concave partial cylinders (corner fillets) along a milling axis with radius under r_lim."""
    out = []
    for f in shape.faces():
        if f.geom_type != GeomType.CYLINDER:
            continue
        ax, r = _cyl(f)
        if ax is None or r is None or r >= r_lim:
            continue
        if axes is not None and not any(_par(ax.direction, a, 2e-3) for a in axes):
            continue
        c = f.center()
        # partial cylinder only (a full hole is drilled, not milled into a corner)
        circ = [e for e in f.edges() if e.geom_type == GeomType.CIRCLE]
        if circ and all(abs(e.length - 2 * math.pi * r) < 1e-4 for e in circ):
            continue
        # concave when the axis lies outside the material
        p_axis = ax.position + ax.direction * (c - ax.position).dot(ax.direction)
        try:
            if not _in(shape, p_axis) and not (axes and len(axes) > 1 and _foot_fillet(shape, f, ax, r, axes)) and not _drilled(shape, ax, r, f):
                out.append((r, c))
        except Exception:
            continue
    return out


def deep_holes(shape):
    """Full cylindrical holes (concave, 360 deg) with depth / dia over the review ratio."""
    out = []
    for f in shape.faces():
        if f.geom_type != GeomType.CYLINDER:
            continue
        ax, r = _cyl(f)
        if ax is None or not r:
            continue
        circ = [e for e in f.edges() if e.geom_type == GeomType.CIRCLE and abs(e.length - 2 * math.pi * r) < 1e-4]
        if len(circ) < 2:
            continue
        c = f.center()
        p_axis = ax.position + ax.direction * (c - ax.position).dot(ax.direction)
        try:
            if _in(shape, p_axis):
                continue        # axis inside material: a boss, not a hole
        except Exception:
            continue
        zs = [(e.center() - ax.position).dot(ax.direction) for e in circ]
        depth = max(zs) - min(zs)
        ld = depth / (2 * r)
        if ld > DFM["hole_ld_review"]:
            out.append((ld, 2 * r, f.center()))
    return out


def zero_draft_walls(shape, pulls, min_deg):
    """Flat walls with no draft on a die cast / molded part: normal at right angles to the main pull AND to
    every side-action pull (slides, cores). Returns (count, area sq in)."""
    area, n = 0.0, 0
    s = math.sin(math.radians(min_deg))
    for f in shape.faces():
        if f.geom_type != GeomType.PLANE:
            continue
        try:
            nrm = f.normal_at(f.center())
        except Exception:
            continue
        if all(abs(nrm.dot(q.normalized())) < s * 0.999 for q in pulls) and \
                not any(_par(nrm, q, 1e-3) for q in pulls[1:]):
            area += f.area; n += 1
    return n, area


def angled_features(shape):
    """Flat faces and hole axes not on the part's x/y/z: each new direction is another setup (or 5-axis)."""
    dirs = []
    for f in shape.faces():
        try:
            if f.geom_type == GeomType.PLANE:
                d = f.normal_at(f.center())
                per = sum(e.length for e in f.edges())
                if per > 0 and 2 * f.area / per < 0.06:      # an edge-break chamfer strip, cut by the chamfer tool
                    continue
            elif f.geom_type == GeomType.CYLINDER:
                ax, r = _cyl(f)
                if ax is None:
                    continue
                if r is not None and r < 0.04 and not any(e.geom_type == GeomType.CIRCLE and
                                                          abs(e.length - 2 * math.pi * r) < 1e-4 for e in f.edges()):
                    continue                                 # an edge-break round, not a hole
                d = ax.direction
            else:
                continue
        except Exception:
            continue
        if any(_par(d, a, 1e-3) for a in AXES):
            continue
        if not any(_par(d, q, 1e-3) for q in dirs):
            dirs.append(d)
    return dirs


def plate_issues(shape, proc):
    """Kept for old callers: the plate and sheet rules now live in sheet.py (sheet_issues), by process."""
    from .sheet import sheet_issues
    from types import SimpleNamespace
    return sheet_issues(SimpleNamespace(shape=shape, grade="", note="", vendor="", mat="AL"), proc)

# ---------------- die casting (CWM/NADCA spec guide, Hotean DFM guide, NADCA-style guidelines) ----------------
# Per alloy, by material code (inches): min wall small / large casting [DC-G table], recommended band and thick limit
# [Hotean p10: Al 2.5-4 mm, max 6; Mg and Zn 1.5-3 mm, max 3.5 and 4], smallest cored hole [DC-G].
CAST_ALLOY = {
    "MG": dict(wall_min=0.040, wall_min_large=0.100, wall_rec=(0.060, 0.120), thick=0.138, cored_min=0.080),
    "AL": dict(wall_min=0.040, wall_min_large=0.080, wall_rec=(0.100, 0.160), thick=0.236, cored_min=0.080),
    "ZN": dict(wall_min=0.015, wall_min_large=0.035, wall_rec=(0.060, 0.120), thick=0.157, cored_min=0.050),
}
CAST = dict(
    large_part=6.0,           # (est) a casting this long or longer counts as "large" for the wall table
    draft_fail=0.5,           # deg: under this a wall has no real draft (gate: fail)
    draft_ext=1.0,            # deg: Hotean minimum, outside walls (rec 1.5 to 2; textured +0.5 to 1)
    draft_int=2.0,            # deg: Hotean minimum, inside walls and cores (rec 3 to 5; NADCA precision 0.75 on 5 in)
    inside_r_min=0.020,       # Hotean: R 0.5 mm absolute minimum inside corner (gate: fail)
    inside_r_rec=0.040,       # review under this; recommended 0.06 to 0.12 (1/3 of cavity depth)
    flat_review=15.5,         # sq in: a flat face bigger than 4 x 4 in with no ribs warps (Hotean)
    cast_hole_min=0.20,       # Hotean: cast through holes 5 mm and up; smaller are drilled after
    tol_std=0.010,            # NADCA standard linear, first inch (+0.001 per added inch); precision 0.002 costs extra
    stock=(0.030, 0.050),     # machining stock on faces and bores (0.8 to 1.2 mm); over 0.08 wastes the dense skin
)


# ---------------- pulled parts other than die casting: molded, cast, forged, sintered ----------------
# Sourced: references/knowledge/cast-mold-form/ (rules.md, checks.md; source keys in sources.md). Numbers inches, deg.
# Resin wall range (least, most) [PL-wall], [FV-guide]: by material code.
MOLD_RESIN = {
    "ABS": (0.045, 0.140), "PCABS": (0.040, 0.140), "PC": (0.040, 0.150), "PA66": (0.040, 0.115),  # PA66 = 30% GF
    "PA": (0.030, 0.115), "POM": (0.030, 0.120), "PP": (0.025, 0.150), "PBT": (0.080, 0.250),
    "PEEK": (0.039, 0.118), "TPU": (0.025, 0.125), "PE": (0.030, 0.200),
}
MOLD = dict(            # injection molding extras [PL-guide], [FV-guide]
    rib_t=(0.4, 0.6),         # rib thickness / wall: 0.6-0.7 review, over 0.7 sinks (fail)
    boss_od_id=(2.0, 3.0),    # boss OD / hole
    snap_strain={"PC": 0.04, "PCABS": 0.025, "PC_GF": 0.02},   # once; x0.6 if reused. POM, PA, PP: unknown (ask the
                              # resin maker), so the gate lists snaps in those resins for review
    printed_mold_resins=("PP", "PE", "TPU", "POM", "ABS"),        # PA6 review; PA66, PC, PEEK fail [FL-pim-cond]
)
# Per process: draft (fail, outside min, inside min) or None = no draft needed; inside radius (min, rec) as
# ("t", k) = k x nominal wall; walls (fail, rec_lo, rec_hi) or "resin"; wall ratio (review, fail) = thinnest /
# thickest probe; tol(size) = what the process holds as made; stock = machining stock per face.
PULL = {
    "inj_mold":     dict(draft=(0.5, 1.0, 1.0), r=(("t", 0.25), ("t", 0.5)), walls="resin", ratio=(1.5, 2.5),
                         tol=lambda L: 0.005, src="PL-wall PL-draft FV-guide"),
    "printed_mold": dict(draft=(2.0, 3.0, 3.0), r=(("t", 0.25), ("t", 0.5)), walls="resin", ratio=(1.5, 2.0),
                         tol=lambda L: 0.006, src="FL-pim FL-imcost"),
    "urethane_cast": dict(draft=None, r=(0.040, 0.125), walls=(0.020, 0.040, 0.160), ratio=None,
                          tol=lambda L: max(0.015, 0.003 * L), src="FL-vac SS-ure"),
    "sand_cast":    dict(draft=(0.5, 1.0, 2.0), r=(0.06, ("t", 0.5)), walls={"AL": 0.10, "MG": 0.13, "FE": 0.13},
                         ratio=(2.0, 3.0), tol=lambda L: 0.079 if L < 1 else 0.102 if L < 1.6 else 0.126 if L < 4 else 0.157,
                         stock=(0.06, 0.12), src="EE-sand SFSA TFG"),
    "sand_print":   dict(draft=None, r=(0.06, ("t", 0.5)), walls={"AL": 0.10, "MG": 0.13, "FE": 0.13},
                         ratio=(2.0, 3.0), tol=lambda L: 0.079 if L < 1 else 0.102 if L < 1.6 else 0.126 if L < 4 else 0.157,
                         stock=(0.06, 0.12), src="MC-print SFSA"),
    "investment_cast": dict(draft=None, r=(0.010, 0.030), walls=(0.030, 0.060, None), ratio=(4.0, 6.0),
                            tol=lambda L: 0.010 + 0.005 * max(0.0, L - 1), stock=(0.016, 0.028), src="MD-inv ICI SIG"),
    "perm_mold":    dict(draft="depth", r=(0.030, 0.06), walls=(0.12, 0.180, None), ratio=(2.0, 3.0),
                         tol=lambda L: 0.015 + 0.003 * max(0.0, L - 1), stock=(0.045, 0.06), src="BAT-pm"),
    "mim":          dict(draft=(0.0, 0.0, 0.5), r=(0.010, 0.015), walls=(0.040, 0.040, 0.25), wall_max=0.5,
                         ratio=(2.0, 3.0), tol=lambda L: max(0.002, 0.004 * L), src="MIMA MD-mim MDDI-mim"),
    "forged":       dict(draft="forged", r=(0.065, 0.13), walls={"AL": 0.19, "FE": 0.20, "TI": 0.20}, ratio=(4.0, 6.0),
                         tol=lambda L: 0.031, stock=(0.05, 0.10), src="FIA EE-forge NIST-al"),
    "pm_sinter":    dict(draft=None, press=True, r=(0.0, 0.0), walls=(0.060, 0.060, None), ratio=None,
                         tol=lambda L: 0.002, src="MPIF-dc AZ-pm PMC"),
}
PULL["molded"] = PULL["inj_mold"]               # old name still works
PERM_DRAFT = ((0.125, 10.0), (0.5, 7.0), (1.0, 5.0), (5.0, 3.0), (12.0, 2.0))   # draw depth in, min deg [BAT-pm]
NO_CHECK_YET = ("extrusion", "impact_ext")       # rules in references; 2D profile checks not built yet


def _hits_along(shape, p, d, eps=2e-3):
    """True if a ray from p (pushed off by eps) along d hits the solid again."""
    from build123d import Axis
    try:
        d = d.normalized()
        q = p + d * eps
        for h in shape.find_intersection_points(Axis(q, d)):
            if (h[0] - q).dot(d) > eps:
                return True
    except Exception:
        pass
    return False


def _ray(shape, q, d, eps=2e-4):
    """Distance from q along d to the first surface hit (None if none)."""
    from build123d import Axis
    try:
        ds = [(h[0] - q).dot(d) for h in shape.find_intersection_points(Axis(q, d))]
        ds = [x for x in ds if x > eps]
        return min(ds) if ds else None
    except Exception:
        return None


def _face_point(f):
    """A point that is on the face itself (a ring face's centre is in its hole)."""
    for uv in ((0.5, 0.5), (0.25, 0.5), (0.75, 0.5), (0.5, 0.25), (0.5, 0.75), (0.1, 0.1), (0.9, 0.9)):
        try:
            p = f.position_at(*uv)
            if f.distance_to(p) < 1e-5:
                return p
        except Exception:
            continue
    return None


def wall_probe(shape, limit=400, types=None):
    """Local wall thickness at a point on each face (est): go in along the normal to the far side, then take the
    shortest chord through that mid point along the normal and x, y, z. Returns [(thickness, point)]."""
    out = []
    for f in shape.faces()[:limit]:
        if types and f.geom_type not in types:
            continue
        p = _face_point(f)
        if p is None:
            continue
        try:
            n = f.normal_at(p).normalized()
        except Exception:
            continue
        d = _ray(shape, p - n * 1e-4, -n)
        if not d:
            continue
        m = p - n * (d / 2 + 1e-4)
        t = d
        for D in (Vector(1, 0, 0), Vector(0, 1, 0), Vector(0, 0, 1)):
            a, b = _ray(shape, m, D, 0), _ray(shape, m, -D, 0)
            if a and b:
                t = min(t, a + b)
        if t > 0.005:                               # under this is a grazing ray on a tangent edge, not a wall
            out.append((t, p))
    return out


def cast_issues(part, proc):
    """Die-cast rules: draft (outside / inside / cores), undercuts, inside fillets, walls by alloy, thick spots,
    big flat faces, small cast holes, and callouts tighter than a casting holds. Background: references/dfm.md.
    Other pulled processes (molding, sand, investment, forging, ...) use pull_issues."""
    from .quality import REVIEW
    R, mold, tag = CAST, False, "cast"
    shape = part.shape
    probs = []
    machined = "cnc" in (part.process or "") or "mill" in (part.process or "")
    pl = getattr(part, "pull", None) or (0, 0, 1)
    pulls = [Vector(*q).normalized() for q in (pl if isinstance(pl[0], (tuple, list)) else (pl,))]
    main = pulls[0]
    fail_ext = fail_int = rev_ext = rev_int = 0
    a_fail = 0.0
    straight, under, flat = [], [], []
    R_ = R
    for f in shape.faces():
        gt = f.geom_type
        try:
            p = f.center(); n = f.normal_at(p)
        except Exception:
            continue
        if gt == GeomType.CYLINDER:
            ax, r = _cyl(f)
            if ax is not None and any(_par(ax.direction, q, 1e-3) for q in pulls):
                straight.append((2 * r if r else 0, f.area))
            continue
        if gt != GeomType.PLANE:
            continue
        dr = max(math.degrees(math.asin(min(1.0, abs(n.dot(q))))) for q in pulls)
        if any(_par(n, q, 1e-3) for q in pulls[1:]):
            dr = 90.0                                  # face of a slide: formed by the slide's end
        if dr < 5.0:                                   # a wall along the draw
            inner = _hits_along(shape, p, n)
            if dr < R["draft_fail"] - 0.01:
                a_fail += f.area
                if inner: fail_int += 1
                else: fail_ext += 1
            elif inner and dr < R["draft_int"] - 0.01:
                rev_int += 1
            elif not inner and dr < R["draft_ext"] - 0.01:
                rev_ext += 1
            continue
        # undercut: the die half this face looks at can't pull straight away from it, and no slide reaches it
        s = 1.0 if n.dot(main) > 0 else -1.0
        if _hits_along(shape, p, main * s):
            p2 = p + n * 2e-3
            if not any(not _hits_along(shape, p2, q) or not _hits_along(shape, p2, -q) for q in pulls[1:]):
                under.append((f.area, p))
        if _par(n, main, 1e-3) and f.area > R["flat_review"]:
            flat.append(f.area)
    if fail_ext + fail_int:
        probs.append(f"DFM {tag}: {fail_ext + fail_int} wall(s), {a_fail:.2f} sq in, have no draft ({fail_ext} outside, "
                     f"{fail_int} inside): give outside walls {R['draft_ext']} deg or more (1.5 to 2 rec), inside "
                     f"walls and cores {R['draft_int']} or more ({'1.5 to 2' if mold else '3 to 5'} rec); or say pull= "
                     "with the slide directions")
    if rev_ext + rev_int:
        parts = ([f"{rev_ext} outside wall(s) under {R['draft_ext']} deg"] if rev_ext else []) + \
                ([f"{rev_int} inside wall(s) under {R['draft_int']} deg"] if rev_int else [])
        probs.append(REVIEW + f"DFM {tag}: {' and '.join(parts)} draft: they stick and wear the {'mold' if mold else 'die'}; "
                     "fine on long precision walls only")
    if under:
        a, p = max(under, key=lambda t: t[0])
        probs.append(f"DFM {tag}: {len(under)} face(s) can't be reached from either {'mold' if mold else 'die'} half (undercut), e.g. near "
                     f"({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f}): reshape, or plan a slide and add its direction to pull= "
                     "(each slide is +50 to 100% die cost)")
    if True:
        if straight:
            holes = [d for d, _ in straight if d]
            msg = (f"DFM {tag}: {len(straight)} round wall(s) along the pull are straight (bores, bosses, pins), "
                   f"{min(holes) if holes else 0:.3f} dia and up")
            if machined:
                probs.append(REVIEW + msg + f": fine for bores machined after (leave {CAST['stock'][0]} to "
                             f"{CAST['stock'][1]} stock per side and mark them machined in gdt); cast ones need 2 to 3 deg")
            else:
                probs.append(msg + ": cast cores need 2 to 3 deg draft, or drill / bore them after")
        small = [d for d, _ in straight if d and d < CAST["cast_hole_min"]]
        if small and not machined:
            probs.append(REVIEW + f"DFM {tag}: {len(small)} hole(s) under {CAST['cast_hole_min']} dia: drill them after "
                         "(cast a dimple), small cores bend and break")
        # inside corners: any direction on a casting
        sharp = sharp_inside_corners(shape, None)
        if sharp:
            p = sharp[0]
            probs.append(f"DFM {tag}: {len(sharp)} sharp inside corner(s) (hot tears, cracks, poor fill): fillet "
                         f"{CAST['inside_r_min']} at least, 0.06 to 0.12 rec, e.g. near ({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f})")
        rad = small_inside_radii(shape, None, CAST["inside_r_rec"])
        bad = [x for x in rad if x[0] < CAST["inside_r_min"]]
        if bad:
            probs.append(f"DFM {tag}: {len(bad)} inside fillet(s) under {CAST['inside_r_min']} (hot tear risk)")
        elif rad:
            probs.append(REVIEW + f"DFM {tag}: {len(rad)} inside fillet(s) down to {min(x[0] for x in rad):.3f}, under "
                         f"{CAST['inside_r_rec']}: 0.06 to 0.12 (about 1/3 of the depth) fills and lasts better")
        # walls by alloy
        al = CAST_ALLOY.get(part.mat)
        walls = wall_probe(shape)
        if al and walls:
            w, p = min(walls, key=lambda t: t[0])
            big = max(shape.bounding_box().size.X, shape.bounding_box().size.Y, shape.bounding_box().size.Z) >= CAST["large_part"]
            if w < al["wall_min"] * 0.999:
                probs.append(f"DFM {tag}: wall {w:.3f} under the {al['wall_min']} least for {part.mat} near "
                             f"({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f}) (won't fill)")
            elif big and w < al["wall_min_large"] * 0.999:
                probs.append(REVIEW + f"DFM {tag}: wall {w:.3f} on a large {part.mat} casting (table least "
                             f"{al['wall_min_large']}, rec {al['wall_rec'][0]} to {al['wall_rec'][1]}) near "
                             f"({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f}): check fill with the caster")
            thick = [t for t in wall_probe(shape, types=(GeomType.PLANE,)) if t[0] > al["thick"]]   # corners read thick
            if thick:
                w, p = max(thick, key=lambda t: t[0])
                probs.append(REVIEW + f"DFM {tag}: {len(thick)} thick spot(s) up to {w:.3f} (over {al['thick']} for "
                             f"{part.mat}) near ({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f}): porosity and slow cooling; core it out "
                             "or split into thin walls and ribs (ribs 50 to 70% of the wall, 3x wall tall at most)")
    if flat:
        probs.append(REVIEW + f"DFM {tag}: {len(flat)} flat face(s) over {R['flat_review']:.0f} sq in across the pull "
                     "(largest {:.1f}): add ribs or a slight crown so it doesn't warp".format(max(flat)))
    for g in getattr(part, "gdt", ()) or ():
        tl = _tightest(g)
        if tl is not None and tl < R["tol_std"] * 0.8 and "machin" not in g.lower() and not mold:
            probs.append(REVIEW + f"GD&T cast: '{g}' asks for +/-{tl:.4f}; as cast holds about +/-0.010 (NADCA "
                         f"standard) or +/-0.002 precision at extra cost: say 'machined' and leave {CAST['stock'][0]} "
                         f"to {CAST['stock'][1]} stock")
    return probs


def _pulls(part):
    pl = getattr(part, "pull", None) or (0, 0, 1)
    return [Vector(*q).normalized() for q in (pl if isinstance(pl[0], (tuple, list)) else (pl,))]


def _need_draft(R, part, shape, main):
    """(fail, outside min, inside min) in deg for this part, or None if the process needs no draft."""
    d = R["draft"]
    if d is None:
        return None
    if d == "depth":                                   # permanent mold: by draw depth [BAT-pm]
        bb = shape.bounding_box()
        depth = abs(bb.size.X * main.X) + abs(bb.size.Y * main.Y) + abs(bb.size.Z * main.Z)
        need = PERM_DRAFT[-1][1]
        for dd, a in PERM_DRAFT:
            if depth <= dd:
                need = a
                break
        return (min(need, 1.0), need, need)
    if d == "forged":                                  # Al 3 out, steel 5, inside +2 [FIA], [EE-forge2]
        out = 3.0 if part.mat in ("AL", "MG") else 5.0
        return (1.0, out, out + 2.0)
    return d


def _radius(v, nom):
    return v[1] * nom if isinstance(v, tuple) else v


def pull_issues(part, proc):
    """Pulled parts other than die casting: injection molding (and printed molds), urethane casting, sand and printed
    sand, investment, permanent mold, MIM, forging, press-and-sinter powder metal. Rules and sources:
    references/knowledge/cast-mold-form/ (checks.md is the spec; PULL holds its numbers)."""
    from .quality import REVIEW
    R = PULL[proc]
    shape = part.shape
    probs = []
    pulls = _pulls(part)
    main = pulls[0]
    machined = any(k in (part.process or "") for k in ("cnc", "mill", "lathe"))
    need = _need_draft(R, part, shape, main)
    fail_n = fail_a = rev_ext = rev_int = 0
    straight, under, side, press_bad = [], [], [], 0
    for f in shape.faces():
        try:
            p = f.center(); n = f.normal_at(p).normalized()
        except Exception:
            continue
        if f.geom_type == GeomType.CYLINDER:
            ax, r = _cyl(f)
            if ax is not None and any(_par(ax.direction, q, 1e-3) for q in pulls):
                bb = f.bounding_box(); d = ax.direction
                h = abs(bb.size.X * d.X) + abs(bb.size.Y * d.Y) + abs(bb.size.Z * d.Z)
                if r and h > 1e-4 and f.area / (r * h) > math.pi:     # a hole or boss, not a corner fillet
                    straight.append(2 * r)
                continue
            if ax is not None and r and f.area / (r * max(1e-4, f.bounding_box().diagonal / 2)) > 1.0 \
                    and not any(_par(ax.direction, q, 1e-3) for q in pulls):
                bb = f.bounding_box(); d = ax.direction
                h = abs(bb.size.X * d.X) + abs(bb.size.Y * d.Y) + abs(bb.size.Z * d.Z)
                if h > 1e-4 and f.area / (r * h) > math.pi:            # full round across the pull: side hole/boss
                    side.append((2 * r, f.center()))
                    continue
        dr = max(math.degrees(math.asin(min(1.0, abs(n.dot(q))))) for q in pulls)
        if any(_par(n, q, 1e-3) for q in pulls[1:]):
            dr = 90.0
        if dr < 5.0 and f.geom_type == GeomType.PLANE:
            if need:
                inner = _hits_along(shape, p, n)
                if dr < need[0] - 0.01:
                    fail_n += 1; fail_a += f.area
                elif dr < (need[2] if inner else need[1]) - 0.01:
                    if inner: rev_int += 1
                    else: rev_ext += 1
            continue
        if dr < 5.0:
            continue
        sgn = 1.0 if n.dot(main) > 0 else -1.0
        if _hits_along(shape, p, main * sgn):
            if R.get("press"):
                press_bad += 1
                continue
            p2 = p + n * 2e-3
            if not any(not _hits_along(shape, p2, q) or not _hits_along(shape, p2, -q) for q in pulls[1:]):
                under.append(p)
    tag = f"DFM {proc}:"
    if need and fail_n:
        probs.append(f"{tag} {fail_n} wall(s), {fail_a:.2f} sq in, under {need[0]} deg draft: outside walls {need[1]} "
                     f"deg or more, inside {need[2]} (or say pull= with the slide directions)")
    if need and rev_ext + rev_int:
        bits = ([f"{rev_ext} outside wall(s) under {need[1]} deg"] if rev_ext else []) + \
               ([f"{rev_int} inside wall(s) under {need[2]} deg"] if rev_int else [])
        probs.append(REVIEW + f"{tag} {' and '.join(bits)} draft: they drag on ejection; fine on short walls only")
    if side:
        d, c = side[0]
        if R.get("press"):
            probs.append(f"{tag} {len(side)} round feature(s) across the press axis, e.g. {d:.3f} dia near "
                         f"({c.X:.2f}, {c.Y:.2f}, {c.Z:.2f}): can't be pressed; drill after (MPIF)")
        elif proc not in ("urethane_cast", "investment_cast", "sand_print"):
            probs.append(REVIEW + f"{tag} {len(side)} round feature(s) across the pull, e.g. {d:.3f} dia near "
                         f"({c.X:.2f}, {c.Y:.2f}, {c.Z:.2f}): fine on the parting line, else it needs a side core "
                         "(add it to pull=) or drilling after")
    if under and not R.get("press"):
        p = under[0]
        if R["draft"] is None and proc in ("urethane_cast", "investment_cast", "sand_print"):
            pass                                       # soft or one-shot molds take undercuts
        else:
            probs.append(f"{tag} {len(under)} face(s) can't be reached along the pull (undercut), e.g. near "
                         f"({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f}): reshape, use a pass-through core, or add a slide to pull=")
    if press_bad:
        probs.append(f"{tag} {press_bad} face(s) not visible along the press axis: side holes, cross holes and "
                     "undercuts can't be pressed; machine them after or reshape (MPIF)")
    if straight and need and not machined:
        hs = [d for d in straight if d]
        probs.append(REVIEW + f"{tag} {len(straight)} round wall(s) along the pull have no draft "
                     f"({min(hs) if hs else 0:.3f} dia and up): draft cores and bosses, or machine them after")
    # walls
    walls = wall_probe(shape, limit=500)
    if walls:
        ws = sorted(t for t, _ in walls)
        nom = ws[len(ws) // 2]
        w, p = min(walls, key=lambda t: t[0])
        wv = R["walls"]
        lo = hi = None; rec = None
        if wv == "resin":
            lo, hi = MOLD_RESIN.get(part.mat, (0.030, 0.150))
        elif isinstance(wv, dict):
            lo = wv.get(part.mat)
        elif wv:
            lo, rec, hi = wv
        if lo and w < lo * 0.999:
            soft = wv == "resin" and w >= lo * 0.8
            probs.append((REVIEW if soft else "") + f"{tag} wall {w:.3f} under the {lo} least for {part.mat} near "
                         f"({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f}) (won't fill)")
        elif rec and w < rec * 0.999:
            probs.append(REVIEW + f"{tag} wall {w:.3f} under the {rec} recommended near ({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f})")
        if hi and nom > hi:
            probs.append(REVIEW + f"{tag} nominal wall about {nom:.3f}, over {hi}: long cycle and sink; core it out")
        if R.get("wall_max") and ws[-1] > R["wall_max"]:
            probs.append(f"{tag} section {ws[-1]:.3f} over {R['wall_max']}: core it out")
        if R.get("ratio"):
            flat = [t for t in wall_probe(shape, limit=500, types=(GeomType.PLANE,))]
            rv, rf = R["ratio"]
            big = [t for t in flat if t[0] > rv * nom and t[0] > 0.08]
            if big:
                w2, p2 = max(big, key=lambda t: t[0])
                probs.append(("" if w2 > rf * nom else REVIEW) + f"{tag} {len(big)} thick spot(s) up to {w2:.3f} "
                             f"(nominal {nom:.3f}) near ({p2.X:.2f}, {p2.Y:.2f}, {p2.Z:.2f}): sink and voids; core it "
                             f"out, keep neighbouring walls within {rv}:1")
        # inside corners
        rmin, rrec = _radius(R["r"][0], nom), _radius(R["r"][1], nom)
        rrec = max(rrec, rmin)
        if rrec:
            sharp = sharp_inside_corners(shape, None)
            if sharp:
                p = sharp[0]
                probs.append(f"{tag} {len(sharp)} sharp inside corner(s): radius {rmin:.3f} at least, {rrec:.3f} rec, "
                             f"e.g. near ({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f})")
            else:
                rad = small_inside_radii(shape, None, rrec)
                bad = [x for x in rad if x[0] < rmin * 0.999]
                if bad:
                    probs.append(f"{tag} {len(bad)} inside radius(es) under {rmin:.3f}")
                elif rad:
                    probs.append(REVIEW + f"{tag} {len(rad)} inside radius(es) down to {min(x[0] for x in rad):.3f}, "
                                 f"under the {rrec:.3f} recommended")
    # process extras
    bb = shape.bounding_box()
    L = max(bb.size.X, bb.size.Y, bb.size.Z)
    if proc == "mim":
        from .standards import MATERIALS
        oz = shape.volume * (MATERIALS.get(part.mat, ("", 0.284))[1] or 0.284) * 16
        if L > 3.9 or oz > 7.0:
            probs.append(f"{tag} {L:.2f} in long, about {oz:.1f} oz: MIM is for parts under 3.9 in and 3.5 oz (7 max)")
        elif oz > 3.5:
            probs.append(REVIEW + f"{tag} about {oz:.1f} oz: MIM is best under 3.5 oz")
    if proc == "pm_sinter":
        hgt = abs(bb.size.X * main.X) + abs(bb.size.Y * main.Y) + abs(bb.size.Z * main.Z)
        od = max(v for v in (bb.size.X, bb.size.Y, bb.size.Z))
        od = sorted((bb.size.X, bb.size.Y, bb.size.Z))[-1] if hgt < od else sorted((bb.size.X, bb.size.Y, bb.size.Z))[-2]
        if od and hgt / od > 8:
            probs.append(f"{tag} height/OD {hgt / od:.1f}: over 8 doesn't press evenly")
        elif od and hgt / od > 2.5:
            probs.append(REVIEW + f"{tag} height/OD {hgt / od:.1f}: over 2.5 (hollow) or 4 (solid) presses unevenly")
    if proc == "printed_mold" and part.mat not in MOLD["printed_mold_resins"]:
        probs.append(("" if part.mat in ("PA66", "PC", "PEEK") else REVIEW) + f"{tag} {part.mat} on a printed mold: "
                     "use PP, PE, TPU, POM or ABS (PA66, PC and PEEK kill the mold in a few shots)")
    if proc in ("inj_mold", "molded", "printed_mold") and "snap" in (part.name + " " + part.note).lower() \
            and part.mat not in MOLD["snap_strain"]:
        probs.append(REVIEW + f"{tag} snap fit in {part.mat}: no public allowable strain for this resin (unknown); "
                     "get the resin maker's number before sizing the hook")
    if proc in ("inj_mold", "molded") and any(k in (part.name + " " + part.note).lower() for k in ("bearing", "bore")) \
            and not any(k in " ".join(getattr(part, "gdt", ()) or ()).lower() for k in ("sleeve", "insert", "ream", "machin")):
        probs.append(REVIEW + f"{tag} bearing seat in plastic with no metal sleeve, insert or reamed bore in gdt")
    for g in getattr(part, "gdt", ()) or ():
        tl = _tightest(g)
        if tl is not None and tl < R["tol"](L) * 0.8 and "machin" not in g.lower():
            probs.append(REVIEW + f"GD&T {proc}: '{g}' asks for +/-{tl:.4f}; as made holds about +/-{R['tol'](L):.3f} "
                         f"at {L:.1f} in: mark it machined" + (f" and leave {R['stock'][0]} to {R['stock'][1]} stock"
                                                              if R.get("stock") else ""))
    return probs


def needs_gdt(part):
    """A made part that locates something (a fit, a bearing seat, a press, a mesh) needs datums and tolerances."""
    t = (part.note + " " + part.name).lower()
    return bool(part.allow) or any(k in t for k in ("fit", "press", "bearing", "seat", "bore", "mesh", "dowel"))


def corner_depths(shape, axes):
    """Concave corner fillets along a tool axis: (r, depth of the wall it bounds, point)."""
    out = []
    for f in shape.faces():
        if f.geom_type != GeomType.CYLINDER:
            continue
        ax, r = _cyl(f)
        if ax is None or not r or r > 1.0 or (axes is not None and not any(_par(ax.direction, a, 2e-3) for a in axes)):
            continue
        circ = [e for e in f.edges() if e.geom_type == GeomType.CIRCLE]
        if circ and all(abs(e.length - 2 * math.pi * r) < 1e-4 for e in circ):
            continue
        c = f.center()
        p_axis = ax.position + ax.direction * (c - ax.position).dot(ax.direction)
        try:
            if _in(shape, p_axis) or (axes and len(axes) > 1 and _foot_fillet(shape, f, ax, r, axes)) or _drilled(shape, ax, r, f):
                continue
        except Exception:
            continue
        bb = f.bounding_box(); d = ax.direction
        h = abs(bb.size.X * d.X) + abs(bb.size.Y * d.Y) + abs(bb.size.Z * d.Z)
        out.append((r, h, c))
    return out


def machining_issues(part, proc):
    """machining/checks.md: corner r vs depth (MILL-03/07), radius equal to a stock tool (MILL-04), radius family
    (MILL-05), lathe inside corners (TURN-03)."""
    from .quality import REVIEW
    shape = part.shape
    out = []
    axes = None
    if proc in MILLED:
        axes = [Vector(*a) for a in part.tool_axes] if getattr(part, "tool_axes", None) else default_tool_axes(shape)
    cd = corner_depths(shape, axes)
    if proc in MILLED and cd:
        lo, hi = MACH["r_depth"]
        bad = [x for x in cd if x[1] > hi * x[0] and x[1] > 0.25]
        soft = [x for x in cd if lo * x[0] < x[1] <= hi * x[0] and x[1] > 0.25]
        for lst, sev, k in ((bad, "", hi), (soft, REVIEW, lo)):
            if lst:
                r, h, c = max(lst, key=lambda t: t[1] / t[0])
                out.append(sev + f"DFM {proc}: {len(lst)} corner(s) with radius under depth/{k:.0f}, e.g. R{r:.3f} on a "
                           f"{h:.3f} deep wall near ({c.X:.2f}, {c.Y:.2f}, {c.Z:.2f}): the tool that fits is {h / (2 * r):.0f}x "
                           f"its diameter deep; make it R{h / lo:.3f} or more")
        exact = sorted({round(x[0], 4) for x in cd if any(abs(x[0] - t) < 5e-4 for t in TOOL_R)})
        if exact:
            out.append(REVIEW + f"DFM {proc}: corner radius {', '.join(f'{r:.4f}' for r in exact)} equals a stock "
                       "tool radius: the tool chatters in the corner; make it 8 to 30% bigger")
    radii = sorted({round(x[0], 3) for x in cd if x[0] < 0.3})          # fillets, not turned bores
    if len(radii) > MACH["radius_family"]:
        out.append(REVIEW + f"DFM {proc}: {len(radii)} different inside radii ({', '.join(f'{r:.3f}' for r in radii[:6])}"
                   f"{'...' if len(radii) > 6 else ''}): each is a tool change; use 3 at most (one radius family)")
    if proc in MILLED:                                 # corners at a slant to the tool: a wall meeting a slope (toolfit.py)
        from .toolfit import corners
        lo, hi = MACH["r_depth"]
        slant = corners(shape, axes, lo)
        for lst, sev in (([x for x in slant if x["depth"] > hi * x["tool"]], ""), ([x for x in slant if x["depth"] <= hi * x["tool"]], REVIEW)):
            if lst:
                x = lst[0]; c = x["p"]; d = x["axis"]
                out.append(sev + f"DFM {proc}: {len(lst)} inside corner(s) where a wall meets a slope, e.g. R{x['r']:.3f} near ({c.X:.2f}, {c.Y:.2f}, "
                           f"{c.Z:.2f}), {x['slant']:.0f} deg off a tool coming along ({-d.X:.0f}, {-d.Y:.0f}, {-d.Z:.0f}): on a slope that steep the tool's own "
                           f"radius makes the corner, not its bottom edge. The biggest that fits is R{x['tool']:.3f}, {x['depth']:.2f} deep "
                           f"({x['depth'] / (2 * max(x['tool'], 1e-6)):.1f}x its diameter); make the corner about R{x['depth'] / (lo if sev else hi):.2f}, make it shallower, or name a "
                           "tool direction that sees it square (tool_axes=)")
    if proc in TURNED:
        tiny = [x for x in small_inside_radii(shape, None, MACH["turn_r_min"]) ]
        if tiny:
            out.append(REVIEW + f"DFM {proc}: {len(tiny)} inside radius(es) under {MACH['turn_r_min']}: a 1/64 nose "
                       "insert leaves 0.016; model 0.016 or add a relief groove")
    return out


def gdt_issues(part, proc):
    """String checks on gdt= and grade=: GDT-02, GDT-03, GDT-08 (load=), GDT-10 (coat masks), MILL-20 / HOLE-12
    (cut or drilled bores that carry a fit)."""
    from .quality import REVIEW
    out = []
    g = [x for x in (getattr(part, "gdt", ()) or ())]
    low = [x.lower() for x in g]
    for x, l in zip(g, low):
        if "concentric" in l or "symmetry" in l:
            out.append(f"GD&T: '{x}': concentricity and symmetry were removed in Y14.5-2018; use runout or position")
        if any(k in l for k in ("runout", "perpendicular", "parallel", "angularity")) and "|" not in x \
                and "datum" not in l and not re.search(r"\b(to|from|rel) [a-d]\b", l):
            out.append(f"GD&T: '{x}': orientation and runout need a datum reference (e.g. |A|)")
    fit_words = ("bore", "press", "slip", "fit", "seat", "dowel", "thread", "tap")
    fits = [x for x, l in zip(g, low) if any(k in l for k in fit_words)]
    grade = (part.grade or "").lower() + " " + (part.note or "").lower()
    if fits and any(k in grade for k in ("anodi", "powder", "paint", "cerakote", "plate", "nickel")) \
            and not any(k in " ".join(low) + grade for k in ("mask", "after coat", "after anod", "post-coat")):
        out.append(f"GD&T: {len(fits)} fit or thread callout(s) on a coated part with no mask: say 'mask' (or size "
                   "for coating growth) so anodize or powder doesn't close the fit")
    from .sheet import is_tube
    if proc in PLATE + ("drill_press",) or is_tube(proc):
        cut = [x for x, l in zip(g, low) if any(k in l for k in ("bearing", "dowel", "press", "slip", "bore"))
               and not any(k in l for k in ("ream", "bore on", "bored", "finish", "machin", "mill"))]
        if cut:
            out.append(f"GD&T: '{cut[0]}' is a fit on a {proc} part: cut it 0.010 to 0.030 under and ream or bore it "
                       "(say so in the callout)")
    load = (getattr(part, "load", "") or "").lower()
    if load:
        for x, l in zip(g, low):
            if "bore" in l and "outer_rot" in load and any(k in l for k in ("slip", "housing_slip", "h7", "h6", "clearance")):
                out.append(f"GD&T: '{x}': the outer ring turns with this bore (load=outer_rotating): it needs a press "
                           "band (housing_rotating), a slip bore lets the ring creep and wear the seat")
            if "bore" in l and "outer_rot" not in load and "housing_rotating" in l:
                out.append(REVIEW + f"GD&T: '{x}': press band on a bore whose outer ring doesn't turn: "
                           "housing_stationary is enough")
    elif any("bearing" in l and "bore" in l for l in low) and any(k in (part.name + " " + part.note).lower()
                                                               for k in ("idler", "gear", "pulley", "sprocket", "wheel")):
        out.append(REVIEW + "GD&T: bearing bore in a rotating part: say load= (outer_rotating if the part turns on a "
                   "fixed stud, so the bore gets a press band)")
    return out


FINISH_WORDS = ("anodi", "powder", "paint", "oxide", "zinc", "nickel", "bead", "raw", "mill finish", "as machined",
                "passivat", "cerakote", "chem film", "alodine", "plated", "none", "polish", "brushed")


def element_issues(part, proc):
    """design-and-elements/checks.md: PT-15 torque path, FA-13 split lock washers, ID-13 finish callout, FA-07 washers
    on magnesium, PT-01 gear undercut (from the tooth count in the name)."""
    from .quality import REVIEW
    out = []
    name = (part.name or "").lower()
    note = (part.note or "").lower()
    drive = (getattr(part, "drive", "") or "").lower()
    if drive and ("set screw" in drive or "setscrew" in drive) and not any(
            k in drive for k in ("hex", "key", "spline", "bolt", "pin", "flat", "square", "press", "clamp", "weld")):
        out.append("ELEMENTS: torque goes through set screws only: they walk loose under shock; use a hex, key, "
                   "spline, bolt circle or clamp, set screws only to hold position")
    if "split lock" in name or ("lock washer" in name and "nord" not in name and "wedge" not in name):
        out.append("ELEMENTS: split lock washers don't hold under vibration: use Loctite 243, a nyloc nut or a "
                   "wedge-lock pair")
    if part.process != "bought" and part.mat in ("AL", "FE", "TI", "MG", "ZN", "BRZ") and \
            not any(k in (part.grade or "").lower() + " " + note for k in FINISH_WORDS):
        out.append(REVIEW + "ELEMENTS: no finish in grade= (anodize, powder, black oxide, raw ...): pick one; "
                   "it sets fit growth, color and corrosion")
    if part.mat == "MG" and "washer" not in note:
        out.append(REVIEW + "ELEMENTS: magnesium part: put hardened steel washers under screw heads and nuts "
                   "(it creeps and gall corrodes against steel); say so in note=")
    m = re.search(r"\b(\d+)\s*t\b", name)
    if m and any(k in name for k in ("gear", "pinion", "idler")) and not any(k in name for k in ("rack", "bevel", "crown", "face")):
        n = int(m.group(1))
        if n < 17 and not any(k in note for k in ("shift", "undercut ok", "14.5")) and part.process != "bought":
            out.append(REVIEW + f"ELEMENTS: {n} teeth at 20 deg undercuts (17 at least without it): add profile shift, "
                       "more teeth, or accept a weaker root and say 'undercut ok' in note=")
    return out


def dfm_issues(part):
    forget_probe()
    try:
        return _dfm_issues(part)
    finally:
        forget_probe()


def _dfm_issues(part):
    from .quality import REVIEW
    probs = []
    proc = (part.process or "").split("+")[0].strip()
    if part.process == "bought" or part.kit or part.internal:
        return probs
    shape = part.shape
    if proc in MILLED:
        axes = [Vector(*a) for a in part.tool_axes] if getattr(part, "tool_axes", None) else default_tool_axes(shape)
        sharp = sharp_inside_corners(shape, axes)
        if sharp:
            p = sharp[0]
            probs.append(f"DFM: {len(sharp)} sharp inside corner(s) along the cutter axis (an end mill leaves "
                         f"a radius): add a fillet of {DFM['inside_r_rec']} or more, e.g. near "
                         f"({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f})")
        small = small_inside_radii(shape, axes, DFM["inside_r_rec"])
        bad = [x for x in small if x[0] < DFM["inside_r_min"]]
        if bad:
            probs.append(f"DFM: {len(bad)} inside radius(es) under {DFM['inside_r_min']} (no standard tool)")
        elif small:
            r = min(x[0] for x in small)
            probs.append(REVIEW + f"DFM: {len(small)} inside radius(es) down to {r:.3f}, under the "
                         f"{DFM['inside_r_rec']} that standard tools cut fast; fine only if it has to be")
        ang = angled_features(shape)
        if len(ang) >= DFM["angled_review"]:
            probs.append(REVIEW + f"DFM: features on {len(ang)} directions off the part axes: extra setups or "
                         "5-axis; align them or split the part if you can")
    from .sheet import sheet_issues, is_tube
    if proc in PLATE or is_tube(proc):
        probs += sheet_issues(part, proc)
    if proc in MILLED + TURNED:
        probs += machining_issues(part, proc)
    probs += gdt_issues(part, proc)
    from .printed import PRINTED, printed_issues, volume_issues
    if proc in PRINTED:
        probs += printed_issues(part, proc)
    probs += volume_issues(part, proc)
    probs += element_issues(part, proc)
    if proc in MILLED + TURNED + PULLED:
        for ld, d, c in deep_holes(shape)[:1]:
            msg = f"DFM: hole {d:.3f} dia is {ld:.0f}x deep near ({c.X:.2f}, {c.Y:.2f}, {c.Z:.2f})"
            probs.append(msg if ld > DFM["hole_ld_fail"] else REVIEW + msg + " (peck drill; shorten if you can)")
    if proc == "die_cast":
        probs += cast_issues(part, proc)
    elif proc in PULL:
        probs += pull_issues(part, proc)
    elif proc in PULLED:
        pl = getattr(part, "pull", None) or (0, 0, 1)
        pulls = [Vector(*q) for q in (pl if isinstance(pl[0], (tuple, list)) else (pl,))]
        n, a = zero_draft_walls(shape, pulls, DFM["draft_min_deg"])
        if n:
            probs.append(f"DFM: {n} wall(s), {a:.2f} sq in, have no draft along the pull ({proc} needs "
                         f"{DFM['draft_min_deg']} deg or more, 1 to 2 typical) or say pull= (main draw first, then slide directions) for this part")
    if needs_gdt(part) and not getattr(part, "gdt", ()):
        probs.append(REVIEW + "GD&T: locates other parts but has no datums or tolerances (gdt=: datum A/B/C, "
                     "fit limits, position of hole patterns); see references/dfm.md")
    for g in getattr(part, "gdt", ()) or ():
        tl = _tightest(g)
        if tl is not None and tl < TOL_COSTLY / 2 and "why:" not in g.lower():
            probs.append(REVIEW + f"GD&T: '{g}' asks for +/-{tl:.4f}; under +/-0.001 costs 2 to 4x, "
                         "add 'why: ...' if it has to be")
    return probs


def _tightest(s):
    import re
    vals = [float(x) for x in re.findall(r"(?:\+/-|±)\s*(0?\.\d+)", s)]
    return min(vals) if vals else None


# ---------------- drawing callouts (GD&T) helpers ----------------
def fit_callout(feature, nominal, fit):
    """'B: 1.6250 bore -0.0005/-0.0012 (housing_rotating)': limits from standards.FIT_BANDS by size."""
    from .standards import fit_band
    (lo, hi), past = fit_band(fit, nominal)
    return (f"{feature} {nominal:.4f} {hi:+.4f}/{lo:+.4f} ({fit}" + (", est: past the table, confirm with the bearing "
            "maker" if past else "") + ")")


def position_callout(n, size, tol=0.005, datums="A|B"):
    """Hole pattern by true position, the shop-friendly way: '4x #10-32 position dia 0.005 |A|B|'."""
    return f"{n}x {size} position dia {tol:.3f} |{datums}|"


def drawing_notes(mod):
    """Text for DRAWINGS.md: one block per made part with process, material, datums and tolerances."""
    from .standards import PROCESS
    L = ["# Drawing notes (datums, fits and tolerances per made part)", "",
         "General: unless stated, +/-0.005 on machined sizes, +/-0.010 on printed, process note per part; break "
         "sharp outside edges 0.005-0.015; inside corners at the tool radius stated. The model is the master for "
         "untoleranced shape; these callouts govern where stated.", ""]
    for p in mod.parts:
        if p.process == "bought" or p.kit or p.internal or p.mat == "SC":
            continue
        proc = p.process.split("+")[0].strip()
        L.append(f"## {p.full_name}")
        L.append(f"- Process: {p.process} (tol +/-{PROCESS.get(proc, {}).get('tol', '?')}); grade: {p.grade or '-'}")
        if proc == "die_cast":
            L.append(f"- Die casting: alloy {p.grade or p.mat}; draw {getattr(p, 'pull', None) or (0, 0, 1)} (main first, "
                     "then slides). As cast +/-0.010 first inch +0.001/in (NADCA standard) unless stated; draft 1.5 "
                     "deg outside / 3 inside unless shown; inside fillets R0.06 unless shown. Show the parting line and "
                     "ejector pin faces; flash and gate vestige to 0.015. Features marked machined: 0.03 to 0.05 stock, "
                     "located from datums in the same die half. Say before or after coating on coated sizes.")
        for g in (p.gdt or ()):
            L.append(f"- {g}")
        if not p.gdt:
            L.append("- (no callouts yet)")
        L.append("")
    return "\n".join(L) + "\n"
