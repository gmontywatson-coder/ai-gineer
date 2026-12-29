"""Cut plate, bent sheet and tube checks (references/knowledge/sheet-plate-tube/checks.md). Data block pasted from
the research; values the research lists to verify stay as they are, marked in its sources.md."""
import math
from build123d import GeomType, Vector

from .standards import PROCESS

# sheet/plate/tube data for dfm.py (inches). Ratios are x t unless marked abs.
PLATE_CUT = {
    "laser":     dict(hole_min_t=0.3, hole_rec_t=0.5, hole_abs=0.020, bridge_min_t=0.35, bridge_rec_t=0.5,
                      edge_min_t=0.3, inside_r=0.0, max_t=1.0),
    "laser_co2": dict(hole_min_t=0.5, hole_rec_t=1.0, hole_abs=0.040, bridge_min_t=1.0, bridge_rec_t=1.0,
                      edge_min_t=1.0, inside_r=0.0, max_t=0.5, bad_mat=("pc", "pvc")),
    "waterjet":  dict(hole_min_t=0.0, hole_rec_t=1.0, hole_abs=0.065, bridge_min_t=1.0, bridge_rec_t=2.0,
                      edge_min_t=1.0, inside_r=0.020, max_t=6.0),
    "plasma":    dict(hole_min_t=1.0, hole_rec_t=1.5, hole_abs=0.25, bridge_min_t=1.5, bridge_rec_t=2.0,
                      edge_min_t=1.5, inside_r=0.06, max_t=2.0, review_mat=("6061", "5052", "7075")),
    "router":    dict(hole_min_t=0.0, hole_rec_t=1.0, hole_abs=None, bridge_min_t=1.0, bridge_rec_t=1.5,
                      edge_min_t=1.0, inside_r=None, max_t=0.375),   # hole_abs and inside_r from Part.bit
    "punch":     dict(hole_min_t={"al": 0.75, "steel": 1.0, "ss": 2.0}, hole_rec_t=1.2, hole_abs=0.030,
                      bridge_min_t=2.0, bridge_rec_t=2.0, edge_min_t=2.0, inside_r_t=0.5, max_t=0.25),
}
LASER_TOL = [(0.040, 0.005), (0.080, 0.007), (0.125, 0.008), (0.250, 0.010), (0.375, 0.017),
             (0.500, 0.020), (0.750, 0.045)]           # OSH Cut 6061, upper bound
SLOT_TAB_CLEAR = {"laser": (0.004, 0.008), "waterjet": (0.006, 0.012), "router": (0.005, 0.010)}  # per side
SHEET_VENDOR = {"scs": {"5052": {0.040: (0.45, 0.024, 0.255, 0.472), 0.063: (0.42, 0.035, 0.255, 0.472),
                                 0.080: (0.48, 0.038, 0.255, 0.630), 0.090: (0.37, 0.032, 0.255, 0.630),
                                 0.100: (None, 0.125, 0.368, 0.630), 0.125: (None, 0.125, 0.368, 0.630),
                                 0.187: (None, 0.250, 0.620, 0.984), 0.250: (None, 0.250, 1.150, 1.575)},
                        "no_bend": ("6061", "7075"), "max_angle": 130, "hems": False}}
BEND_ALLOY = {"5052": 1.0, "mild": 1.0, "304": 1.0, "6061-T6": 6.0, "6061-T4": 2.0, "7075": None}  # min r/t
BEND_KEEPOUT = dict(hole_t=2.5, slot_t=4.0, fail_t=2.0)       # x t, plus r
RELIEF = dict(w_min=0.030, w_t=1.0, depth_extra=0.020)        # depth = r + t + extra
TUBE = dict(pocket_end=1.0, pocket_end_fail=0.5, pocket_web_wall=2.0, pocket_web_abs=0.125, hole_ring=0.5, tele_overlap=(0.20, 0.25))
WELD = dict(haz=1.0, haz_fail=0.5, ksi_6061_welded=24.0)
FINISH = {"ano2": 0.0009, "ano3": 0.002, "powder": 0.005, "chem": 0.0}  # max growth per side

CUT = tuple(PLATE_CUT)                                  # laser, laser_co2, waterjet, plasma, router, punch
TUBES = ("tube_laser",)                                 # and any process whose row says family="tube" (is_tube)


def is_tube(proc):
    return proc in TUBES or PROCESS.get(proc, {}).get("family") == "tube"


def _alloy(part):
    t = ((part.grade or "") + " " + (part.note or "")).lower()
    for k in ("6061-t6", "6061-t4", "6061", "7075", "5052", "304", "mild", "pvc", "acrylic"):
        if k in t:
            return k
    return {"AL": "al", "FE": "mild", "PC": "pc"}.get(part.mat, part.mat.lower())


def _vendor(part):
    t = ((part.vendor or "") + " " + (part.note or "")).lower()
    return "scs" if ("sendcutsend" in t or "scs" in t) else ""


def _bit(part):
    import re
    m = re.search(r"bit\s*(0?\.\d+)", (part.note or "").lower())
    return float(m.group(1)) if m else 0.125


def _thin_axis(shape):
    bb = shape.bounding_box()
    ext = [bb.size.X, bb.size.Y, bb.size.Z]
    t = min(ext)
    return t, (Vector(1, 0, 0), Vector(0, 1, 0), Vector(0, 0, 1))[ext.index(t)], bb


def _through_holes(shape, ax):
    from .dfm import _cyl, _par
    out = []
    mid = shape.bounding_box().center()
    for f in shape.faces():
        if f.geom_type != GeomType.CYLINDER:
            continue
        a, r = _cyl(f)
        if a is None or not r or not _par(a.direction, ax, 2e-3):
            continue
        circ = [e for e in f.edges() if e.geom_type == GeomType.CIRCLE and abs(e.length - 2 * math.pi * r) < 1e-4]
        if len(circ) < 2:
            continue
        c = a.position + a.direction * (mid - a.position).dot(a.direction)
        try:
            if shape.is_inside(c):
                continue
        except Exception:
            continue
        out.append((2 * r, c))
    return out


def _edge_clear(shape, c, ax, R):
    u = ax.cross(Vector(1, 0, 0)) if abs(ax.X) < 0.9 else ax.cross(Vector(0, 1, 0)); u = u.normalized()
    v = ax.cross(u)
    pts = [c + (u * math.cos(k * math.pi / 8) + v * math.sin(k * math.pi / 8)) * R for k in range(16)]
    try:
        return all(shape.is_inside(p) for p in pts)
    except Exception:
        return True


def bends(shape):
    """Bends of a sheet part: concentric partial cylinder pairs -> (inside r, t, point)."""
    from .dfm import _cyl, _par
    cyl = []
    for f in shape.faces():
        if f.geom_type != GeomType.CYLINDER:
            continue
        a, r = _cyl(f)
        if a is None or not r or r > 2.0:
            continue
        circ = [e for e in f.edges() if e.geom_type == GeomType.CIRCLE and abs(e.length - 2 * math.pi * r) < 1e-4]
        if circ:
            continue
        cyl.append((a, r, f.center()))
    out = []
    for i, (a, r, c) in enumerate(cyl):
        for a2, r2, c2 in cyl[i + 1:]:
            if not _par(a.direction, a2.direction, 1e-3):
                continue
            d = a2.position - a.position
            off = d - a.direction * d.dot(a.direction)
            if off.length < 1e-3 and abs(r2 - r) > 0.01:
                out.append((min(r, r2), abs(r2 - r), c))
    return out


def sheet_issues(part, proc):
    from .quality import REVIEW
    shape = part.shape
    out = []
    tag = f"DFM {proc}:"
    alloy = _alloy(part)
    proc_in = proc
    cutp = "laser" if proc == "sheet_metal" else proc
    if cutp in CUT and not (proc == "sheet_metal" and bends(shape)):
        P = PLATE_CUT[cutp]
        t, ax, bb = _thin_axis(shape)
        if cutp == "router":
            bit = _bit(part)
            hole_min, hole_rec, inside = bit, bit + 0.010, bit / 2
        else:
            hm = P["hole_min_t"]
            if isinstance(hm, dict):
                hm = hm["ss" if alloy == "304" else "steel" if part.mat == "FE" else "al"]
            hole_min = max(hm * t, P["hole_abs"] or 0)
            hole_rec = max(P["hole_rec_t"] * t, hole_min)
            inside = P.get("inside_r") if P.get("inside_r") is not None else P.get("inside_r_t", 0) * t
            if hm == 0 and cutp != "punch":
                hole_min = P["hole_abs"] or 0
        holes = _through_holes(shape, ax)
        small = [d for d, _ in holes if d < hole_min * 0.999]
        soft = [d for d, _ in holes if hole_min * 0.999 <= d < hole_rec * 0.999]
        if small:
            out.append(f"{tag} {len(small)} hole(s) down to {min(small):.3f} dia, under the {hole_min:.3f} it cuts "
                       f"clean at {t:.3f} thick: cut a pilot and drill after")
        elif soft:
            out.append(REVIEW + f"{tag} {len(soft)} hole(s) down to {min(soft):.3f} dia, under the {hole_rec:.3f} "
                       "recommended: taper or rough wall; drill or ream if it matters")
        fail_e = [(d, c) for d, c in holes if not _edge_clear(shape, c, ax, d / 2 + P["edge_min_t"] * t * 0.98)]
        rev_e = [(d, c) for d, c in holes if (d, c) not in fail_e and not _edge_clear(shape, c, ax, d / 2 + 2 * t * 0.98)]
        if fail_e:
            d, c = fail_e[0]
            out.append(f"{tag} {len(fail_e)} hole(s) under {P['edge_min_t']}x thickness from an edge, e.g. {d:.3f} "
                       f"dia at ({c.X:.2f}, {c.Y:.2f}, {c.Z:.2f}): the web tears or burns through")
        elif rev_e:
            d, c = rev_e[0]
            out.append(REVIEW + f"{tag} {len(rev_e)} hole(s) closer than 2x thickness ({2 * t:.3f}) to an edge, "
                       f"e.g. {d:.3f} dia at ({c.X:.2f}, {c.Y:.2f}, {c.Z:.2f}): weak if loaded")
        if inside:
            from .dfm import small_inside_radii, sharp_inside_corners
            sharp = sharp_inside_corners(shape, [ax])
            small_r = small_inside_radii(shape, [ax], inside)
            if small_r and not sharp:
                msg = (f"{tag} {len(small_r)} inside corner(s) under R{inside:.3f}"
                       + (f" (the {_bit(part):.3f} bit can't cut them)" if proc == "router" else ""))
                out.append(msg if proc == "router" else REVIEW + msg)
        if t > P["max_t"] * 1.001 and not (proc == "router" and part.mat not in ("AL", "FE", "TI")):
            out.append(f"{tag} {t:.3f} thick is past the {P['max_t']} this process cuts")
        if proc in ("laser", "laser_co2") and alloy in ("pc", "pvc"):
            out.append(f"{tag} {alloy.upper()} on a laser burns and gives off toxic fumes (PVC) or chars (PC): "
                       "waterjet or router it")
        if proc == "plasma" and part.mat == "AL":
            out.append(REVIEW + f"{tag} aluminum on plasma: rough, dross; waterjet or laser it, or plan to machine edges")
    if proc == "sheet_metal":
        vend = _vendor(part)
        bs = bends(part.shape)
        if bs and ("7075" in alloy or (vend == "scs" and "6061" in alloy)):
            out.append(f"{tag} {alloy} " + ("doesn't bend (cracks)" if "7075" in alloy else
                       "isn't bent by SendCutSend") + ": use 5052-H32 for bent parts")
        elif bs and alloy == "6061-t6":
            bad = [b for b in bs if b[0] < 6.0 * b[1]]
            if bad:
                r, t, c = bad[0]
                out.append(f"{tag} 6061-T6 bent at R{r:.3f} on {t:.3f} cracks (needs R{6 * t:.3f}, 6x t): use 5052-H32 "
                           "or 6061-T4/O and heat treat after")
        elif bs and alloy == "6061":
            out.append(REVIEW + f"{tag} 6061 bent: say the temper; T6 cracks under R 6x t, use 5052-H32 if you can")
        for r, t, c in ([] if vend == "scs" else bs):
            if r < 0.999 * t * BEND_ALLOY.get("5052", 1.0) and "5052" in alloy:
                out.append(REVIEW + f"{tag} bend R{r:.3f} under the {t:.3f} thickness: cracks on the outside")
                break
        if vend == "scs" and bs and "5052" in alloy:
            tab = SHEET_VENDOR["scs"]["5052"]
            for r, t, c in bs:
                tk = min(tab, key=lambda k: abs(k - t))
                if abs(tk - t) > 0.006:
                    out.append(f"{tag} {t:.3f} sheet isn't a SendCutSend bend thickness ({', '.join(f'{k:.3f}' for k in tab)})")
                    break
                vr = tab[tk][1]
                if abs(r - vr) > 0.25 * vr:
                    out.append(REVIEW + f"{tag} bend R{r:.3f}, but SendCutSend bends {tk:.3f} 5052 at R{vr:.3f} "
                               f"(min flange {tab[tk][2]:.3f}): model their radius so the flat pattern matches")
                    break
    if proc == "sheet_metal":
        from .sheetflat import flat_issues
        out += flat_issues(part)
    if PROCESS.get(proc, {}).get("grid"):
        out += tube_issues(part, proc, PROCESS[proc]["grid"])
    return out


def tube_issues(part, proc, grid):
    """Tube drilled to a shop's grid: hole stations on the pitch from the first one, in the drill sizes that shop keeps.
    grid: the row a fabrication profile gives the process (profiles.py): pitch, first, off (how far off counts), holes."""
    from .quality import REVIEW
    from .dfm import _cyl
    shape = part.shape
    bb = shape.bounding_box()
    ext = [bb.size.X, bb.size.Y, bb.size.Z]
    L = max(ext); i = ext.index(L)
    long = (Vector(1, 0, 0), Vector(0, 1, 0), Vector(0, 0, 1))[i]
    lo = (bb.min.X, bb.min.Y, bb.min.Z)[i]
    off, odd = [], []
    seen = set()
    for f in shape.faces():
        if f.geom_type != GeomType.CYLINDER:
            continue
        a, r = _cyl(f)
        if a is None or not r or abs(a.direction.dot(long)) > 0.01:
            continue
        pos = round((a.position - Vector(*([0, 0, 0]))).dot(long) - lo, 4)
        key = (pos, round(2 * r, 3))
        if key in seen:
            continue
        seen.add(key)
        k = (pos - grid["first"]) / grid["pitch"]
        if abs(k - round(k)) * grid["pitch"] > grid["off"]:
            off.append(pos)
        if not any(abs(2 * r - h) < 0.003 for d in grid["holes"].values() for h in d):
            odd.append(2 * r)
    out = []
    if off:
        out.append(REVIEW + f"DFM {proc}: {len(off)} hole station(s) off the {grid['pitch']:g} grid (e.g. {off[0]:.3f} from the end; "
                   f"grid is {grid['first']:g}, {grid['first'] + grid['pitch']:g}, ...): fine if on purpose, say why")
    if odd:
        out.append(REVIEW + f"DFM {proc}: hole size {sorted(set(round(d, 3) for d in odd))[0]:.3f} isn't "
                   + " or ".join(f"{n} ({'/'.join(f'{h:.3f}' for h in d)})" for n, d in grid["holes"].items()) + ": needs another drill")
    return out
