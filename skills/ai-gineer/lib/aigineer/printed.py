"""Printed-part checks (additive-and-selection/checks.md, P1 to P16, and the process-volume check in section 4).
Numbers live in PRINT; tags and the reasons are in references/knowledge/additive-and-selection/rules.md.
(gen) values in the research stay estimates; tune them here."""
import math
from build123d import GeomType, Vector

PRINTED = ("fdm", "fdm_cf", "sla", "sls_pa12", "sls_pa11", "sls_pa11cf", "mjf_pa12",
           "lpbf_ti", "lpbf_al", "binder_jet", "metal_fff", "cff")
FLOOR = dict(fdm=0.020, fdm_cf=0.020, sla=0.008, sls_pa12=0.024, sls_pa11=0.024, sls_pa11cf=0.024, mjf_pa12=0.020,
             lpbf_ti=0.016, lpbf_al=0.016, binder_jet=0.030, metal_fff=0.020, cff=0.020)   # printability floor
PRINT = {   # ovh = least overhang from the build plane without support (deg); None = powder holds it up
    "fdm":      dict(wall=0.047, hole=0.080, pin=0.200, ovh=45, bridge=0.20, escape=None, tol=0.010, tol_in=0.0,
                     env=(10.0, 10.0, 10.0), hhole=0.25),
    "fdm_cf":   dict(wall=0.059, hole=0.080, pin=0.200, ovh=45, bridge=0.20, escape=None, tol=0.010, tol_in=0.0,
                     env=(13.4, 12.6, 13.4), hhole=0.25),
    "sla":      dict(wall=0.060, hole=0.020, pin=0.024, ovh=10, bridge=1.14, escape=0.030, tol=0.003, tol_in=0.003,
                     env=(7.9, 4.9, 8.3)),
    "sls_pa12": dict(wall=0.040, hole=0.060, pin=0.031, ovh=None, escape=0.14, tol=0.012, tol_in=0.003,
                     env=(6.3, 6.3, 11.6)),
    "sls_pa11": dict(wall=0.040, hole=0.060, pin=0.031, ovh=None, escape=0.14, tol=0.012, tol_in=0.003,
                     env=(6.3, 6.3, 11.6)),
    "sls_pa11cf": dict(wall=0.059, hole=0.060, pin=0.031, ovh=None, escape=0.14, tol=0.012, tol_in=0.003,
                       env=(6.3, 6.3, 11.6)),
    "mjf_pa12": dict(wall=0.039, hole=0.020, pin=0.020, ovh=None, escape=0.079, tol=0.010, tol_in=0.002,
                     env=(14.0, 11.0, 14.0)),
    "lpbf_ti":  dict(wall=0.040, hole=0.040, pin=0.039, ovh=40, ovh_big=50, bridge=0.040, hhole=0.24, hhole_fail=0.39,
                     escape=0.08, tol=0.005, tol_in=0.002, env=(9.8, 9.8, 12.8), stock=(0.020, 0.040)),
    "lpbf_al":  dict(wall=0.040, hole=0.040, pin=0.039, ovh=45, ovh_big=50, bridge=0.040, hhole=0.24, hhole_fail=0.39,
                     escape=0.08, tol=0.005, tol_in=0.002, env=(9.8, 9.8, 12.8), stock=(0.020, 0.040)),
    "binder_jet": dict(wall=0.030, hole=0.030, pin=0.080, ovh=60, bridge=0.79, hhole=0.24, hhole_fail=0.39,
                       escape=0.06, tol=0.020, tol_in=0.01, env=(5.9, 3.9, 2.0)),
    "metal_fff": dict(wall=0.035, hole=0.050, pin=0.120, ovh=45, escape=None, tol=0.010, tol_in=0.0,
                      env=(9.25, 2.69, 2.73)),
    "cff":      dict(wall=0.040, hole=0.060, pin=0.120, ovh=45, bridge=0.20, escape=None, tol=0.005, tol_in=0.0,
                     env=(12.6, 5.2, 6.0)),
}
AXES = [Vector(*v) for v in ((0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))]
# Process vs yearly volume (selection.md section 4, [X4][X10][X48]): (least, most) units a year where it pays.
VOLUME_BAND = {"fdm": (0, 2000), "sls_pa12": (0, 2000), "mjf_pa12": (0, 5000), "sla": (0, 2000), "lpbf_ti": (0, 2000),
               "die_cast": (5000, None), "inj_mold": (5000, None), "mim": (20000, None),
               "cnc_mill": (0, 2000), "cnc_lathe": (0, 20000)}


def _faces_normals(f, n=3):
    pts = []
    for i in range(n):
        for j in range(n):
            u, v = (i + 0.5) / n, (j + 0.5) / n
            try:
                pts.append(f.normal_at(u, v))
            except Exception:
                pass
    return pts


def support_area(shape, build, ovh):
    """Down-facing area steeper than ovh from the build plane (not on the bed): needs support."""
    bb = shape.bounding_box()
    low = min(bb.min.X * build.X + bb.min.Y * build.Y + bb.min.Z * build.Z,
              bb.max.X * build.X + bb.max.Y * build.Y + bb.max.Z * build.Z)
    lim = math.sin(math.radians(90 - ovh))       # n . -build above this = too flat
    area = 0.0
    for f in shape.faces():
        fb = f.bounding_box()
        lo_f = min(fb.min.X * build.X + fb.min.Y * build.Y + fb.min.Z * build.Z,
                   fb.max.X * build.X + fb.max.Y * build.Y + fb.max.Z * build.Z)
        ns = _faces_normals(f) if f.geom_type != GeomType.PLANE else [f.normal_at(f.center())]
        if not ns:
            continue
        bad = sum(1 for n in ns if -n.dot(build) > lim)
        if bad == 0:
            continue
        if f.geom_type == GeomType.PLANE and lo_f - low < 0.005:
            continue                               # sits on the bed
        area += f.area * bad / len(ns)
    return area


def _holes(shape):
    """Full round holes (concave) and pins (convex): (kind, dia, axis dir, point)."""
    from .dfm import _cyl
    out = []
    for f in shape.faces():
        if f.geom_type != GeomType.CYLINDER:
            continue
        ax, r = _cyl(f)
        if ax is None or not r:
            continue
        bb = f.bounding_box(); d = ax.direction
        h = abs(bb.size.X * d.X) + abs(bb.size.Y * d.Y) + abs(bb.size.Z * d.Z)
        if h < 1e-4 or f.area / (r * h) < 6.0:   # nearly a full circle
            continue
        c = f.center()
        p_axis = ax.position + d * (c - ax.position).dot(d)
        try:
            kind = "pin" if shape.is_inside(p_axis) else "hole"
        except Exception:
            continue
        out.append((kind, 2 * r, d, c))
    return out


def cups(shape, build, layers=48):
    """Where a layer closes a ring round empty space while the part grows along `build` in a resin tank: it can pull on the film like a suction cup,
    and hold resin. A section every 1/layers of the height, so a smaller one can be missed, and it knows nothing of vents drilled later.
    -> [words], the same words for the same cup"""
    from build123d import Face, Plane, Rectangle
    d = Vector(*build).normalized(); b = shape.bounding_box(); c = [Vector(x, y, z) for x in (b.min.X, b.max.X) for y in (b.min.Y, b.max.Y) for z in (b.min.Z, b.max.Z)]
    h = [p.dot(d) for p in c]; lo, hi = min(h), max(h); n = max(8, int(layers)); size = 4 * (b.max - b.min).length; mid = b.center(); found = []
    for i in range(n):
        at = lo + (hi - lo) * (i + 0.5) / n
        sec = shape & (Plane(origin=mid + d * (at - mid.dot(d)), z_dir=d) * Rectangle(size, size))
        for f in (sec.faces() if sec else []):
            for w in f.inner_wires():
                q = abs(Face(w).area); p = w.center() - d * w.center().dot(d)
                if q < 0.003:
                    continue
                old = next((k for k in found if k["last"] == i - 1 and (k["at"] - p).length < 0.5 * math.sqrt(q)), None)
                if old:
                    old.update(last=i, most=max(old["most"], q), at=p)
                else:
                    found.append(dict(first=i, last=i, most=q, at=p))
    s = (hi - lo) / n
    return [f"closed ring from {k['first'] * s:.2f} to {(k['last'] + 1) * s:.2f} in above the {'plate, starting on the plate' if k['first'] == 0 else 'plate'}, {k['most']:.3f} sq in inside: "
            "a suction cup and trapped resin unless it is vented and drains. Look at it in the slicer" for k in found]


def printed_issues(part, proc):
    from .quality import REVIEW
    from .dfm import wall_probe, _tightest
    P = PRINT[proc]
    shape = part.shape
    out = []
    tag = f"DFM {proc}:"
    # P1 / P3 build direction and support
    if P.get("ovh"):
        areas = {i: support_area(shape, a, P["ovh"]) for i, a in enumerate(AXES)}
        best = min(areas, key=areas.get)
        if getattr(part, "build", None):
            b = Vector(*part.build).normalized()
            a_b = support_area(shape, b, P["ovh"])
        else:
            b, a_b = AXES[best], areas[best]
        bname = f"({b.X:+.0f}, {b.Y:+.0f}, {b.Z:+.0f})"
        if a_b > 0.05:
            better = areas[best] < a_b / 1.5
            out.append(REVIEW + f"{tag} built along {bname}: {a_b:.2f} sq in overhangs past {P['ovh']} deg and needs "
                       "support (scarred faces)" + (f"; building along ({AXES[best].X:+.0f}, {AXES[best].Y:+.0f}, "
                                                    f"{AXES[best].Z:+.0f}) needs {areas[best]:.2f}" if better else ""))
    else:
        b = Vector(*part.build).normalized() if getattr(part, "build", None) else Vector(0, 0, 1)
    # P2 walls
    walls = wall_probe(shape, limit=400)
    if walls:
        w, p = min(walls, key=lambda t: t[0])
        if w < FLOOR[proc]:
            out.append(f"{tag} wall {w:.3f} under the {FLOOR[proc]} it can print near ({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f})")
        elif w < P["wall"]:
            out.append(REVIEW + f"{tag} wall {w:.3f} under the {P['wall']} structural least near "
                       f"({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f})")
    # P5 / P6 holes and pins
    hs = _holes(shape)
    small = [h for h in hs if h[0] == "hole" and h[1] < P["hole"]]
    if small:
        d = min(h[1] for h in small)
        out.append(("" if d < P["hole"] / 2 else REVIEW) + f"{tag} {len(small)} hole(s) down to {d:.3f} dia, under "
                   f"{P['hole']}: model them undersize and drill after")
    pins = [h for h in hs if h[0] == "pin" and h[1] < P["pin"]]
    if pins:
        out.append(REVIEW + f"{tag} {len(pins)} pin(s) down to {min(h[1] for h in pins):.3f} dia, under {P['pin']}: "
                   "weak and rough; use a steel dowel")
    after = any(k in (part.note or "").lower() + " ".join(getattr(part, "gdt", ()) or ()).lower()
                for k in ("machin", "bore after", "bored", "ream", "finish"))
    if P.get("hhole"):
        side = [h for h in hs if h[0] == "hole" and abs(h[2].dot(b)) < 0.707 and h[1] > P["hhole"]]
        if side:
            d = max(h[1] for h in side)
            sev = "" if P.get("hhole_fail") and d > P["hhole_fail"] and not after else REVIEW
            out.append(sev + f"{tag} {len(side)} sideways hole(s) up to {d:.3f} dia across the build: the roof sags; "
                       "teardrop or diamond roof, turn the hole vertical, or bore it after")
    # P7 enclosed voids
    if P.get("escape"):
        try:
            sols = shape.solids() if hasattr(shape, "solids") else [shape]
            inner = sum(max(0, len(s.shells()) - 1) for s in sols)
        except Exception:
            inner = 0
        if inner:
            out.append(f"{tag} {inner} closed cavity(ies): powder or resin stays trapped; add 2 escape holes of "
                       f"{P['escape']} dia or more")
    # P16 envelope
    bb = shape.bounding_box()
    hgt = abs(bb.size.X * b.X) + abs(bb.size.Y * b.Y) + abs(bb.size.Z * b.Z)
    flat = sorted([s for s, a in ((bb.size.X, b.X), (bb.size.Y, b.Y), (bb.size.Z, b.Z)) if abs(a) < 0.5], reverse=True)
    ex, ey, ez = P["env"]
    env_xy = sorted((ex, ey), reverse=True)
    if P.get("ovh") is None:                      # powder: any orientation in the bed
        fits = all(a <= e for a, e in zip(sorted((bb.size.X, bb.size.Y, bb.size.Z)), sorted(P["env"])))
    else:
        fits = hgt <= ez and all(f <= e for f, e in zip(flat, env_xy))
    if not fits:
        out.append(f"{tag} {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} in doesn't fit the {ex} x {ey} x {ez} "
                   "build volume: split it or turn it")
    # P9 tolerance
    L = max(bb.size.X, bb.size.Y, bb.size.Z)
    band = P["tol"] + P.get("tol_in", 0) * L
    for g in getattr(part, "gdt", ()) or ():
        tl = _tightest(g)
        if tl is not None and tl < band * 0.8 and not any(k in g.lower() for k in ("ream", "bored", "bore after", "machin", "drill", "finish")):
            out.append(REVIEW + f"GD&T {proc}: '{g}' asks for +/-{tl:.4f}; as printed holds about +/-{band:.3f}: "
                       "ream, bore or machine it after (say so)"
                       + (f", modelled with {P['stock'][0]} to {P['stock'][1]} stock" if P.get("stock") else ""))
    return out


def volume_issues(part, proc):
    """Section 4: is the process in its economic band for the yearly volume (part.volume)?"""
    from .quality import REVIEW
    v = getattr(part, "volume", 0) or 0
    if not v or proc not in VOLUME_BAND:
        return []
    lo, hi = VOLUME_BAND[proc]
    if hi and v > hi:
        return [REVIEW + f"PROCESS: {proc} at {v:,} a year is past its band (up to {hi:,}): price molding, casting or "
                "powder metal (references/process-select.md)"]
    if v < lo:
        return [REVIEW + f"PROCESS: {proc} at {v:,} a year: the tool won't pay back under about {lo:,}; machine or "
                "print it until volume is there"]
    return []
