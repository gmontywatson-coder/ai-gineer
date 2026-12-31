"""Part quality gate: catches what makes a part 'rough' even when it is one valid solid.
Run by Module.check / export on every part; problems go in the report and the build is not 'clean' until
each one is fixed or declared with a reason (Module.accept_quality).

What it looks for (thresholds in inches, est; change them here, not per part):
- faceted curves: runs of flat faces meeting at small angles (a curve built from straight segments).
- knife edges / sharp points: two faces meeting at under ~25 deg (slivers, spikes, 'floating points').
- tiny faces and edges: boolean leftovers under 0.003 in / 1e-5 sq in that no shop can make.
- thin walls: any spot where the part is thinner than its process minimum (sampled, est).
- missing torque transfer: a gear, pulley, sprocket or wheel with no declared drive feature.
- bought parts without a real source: no vendor STEP and no catalog link, or an estimated envelope.
- a made part with no role, a heavy-metal closeout with no named reason, an unfinished mount,
  or a structural safety factor so high the section is just unused mass (references/decisions.md).
- exterior corners that are still the raw meeting of two flats, and a part with too many radii
  or two radii almost the same (references/form.md).
"""
import math
from collections import defaultdict
from build123d import GeomType

FACET_DEG = (0.5, 25.0)       # two flat faces meeting at this angle are a facet edge
FACET_MIN = 3                 # this many facet edges in one part = faceted curve
KNIFE_DEG = 25.0              # interior angle below this = knife edge / spike
SF_FAIL = 1.0                 # under 1 is never ok (fails the gate)
SF_REVIEW = 2.0               # under 2 is sometimes ok (listed for review, does not fail)
SF_HIGH = 4.0                 # above this, a sized structure is heavier than the load band (review)
REVIEW = "REVIEW: "           # prefix for flags that ask for a decision instead of failing the part
TINY_EDGE = 0.003
TINY_FACE = 1e-5
MIN_WALL = {"lpbf_ti": 0.016, "sls_pa12": 0.024, "fdm": 0.020, "die_cast": 0.015, "inj_mold": 0.020, "molded": 0.020, "cnc_mill": 0.030,
            "cnc_lathe": 0.030, "waterjet": 0.060, "wire_edm": 0.015, "router": 0.060, "sheet_metal": 0.030, "laser": 0.040, "bought": 0.0,
            "printed_mold": 0.020, "urethane_cast": 0.020, "sand_cast": 0.080, "sand_print": 0.080,
            "investment_cast": 0.025, "perm_mold": 0.090, "mim": 0.030, "forged": 0.10, "pm_sinter": 0.050}
VENDOR_WORDS = ("motor", "servo", "bearing", "wheel", "encoder")      # a profile may add product names (profiles.words)
ROTATING_WORDS = ("gear", "pulley", "sprocket", "wheel", "pinion", "crown", "bevel", "worm", "idler")
ROLES = ("structure", "mechanism", "closeout")
HEAVY = {"die_cast", "sand_cast", "sand_print", "perm_mold", "investment_cast", "forged",
         "cnc_mill", "cnc", "cnc_lathe", "manual_mill"}
METAL = {"MG", "AL", "ZN", "FE", "TI"}

# Valid engineering exceptions to the role and form rules. Each one is a part whose edges or job are set by
# its function or its process, not by the house style:
# - toothed parts (gears, racks, ratchets, pawls, splines, dogs, including teeth cut on a shaft or hub):
#   tooth flanks, tips and engagement edges are form-cut and must stay sharp; tip break is a drawing note.
# - electronics (PCB, FR4): board edges are routed or V-scored; a board has no structural role in the module.
# - cut plate, sheet and tube (laser, waterjet, plasma, router, punch, sheet metal, tube): the face-to-side edges
#   are deburred per the drawing note, not modeled as chamfers; only the plan corners are checked.
# - a functional sharp edge the part names in its note ("sharp edge: <why>"), e.g. a seal or scraper lip, a
#   datum edge, a knife-edge seal, a timing edge: listed for review instead of failing.
TOOTH_WORDS = ROTATING_WORDS + ("rack", "ratchet", "pawl", "spline", "dog", "detent", "escapement", "tooth",
                                "teeth")
PCB_PROCS = ("pcb_fab", "pcb")
PCB_MATS = ("FR4",)
CUT_PROCS = ("laser", "laser_co2", "waterjet", "plasma", "router", "punch", "sheet_metal", "tube_laser")      # and any tube process a profile brings (sheet.is_tube)


def process_issues(part):
    """A process the library has no row for gets none of that process's checks: say so, never pass it over."""
    from .standards import PROCESS
    from . import profiles
    if part.process == "bought" or part.kit or part.internal or part.mat == "SC":
        return []
    first = (part.process or "").split("+")[0].strip()
    lost = next((p for p in map(str.strip, (part.process or "").split("+")) if p not in PROCESS and profiles.needs(p)), "")
    if lost:
        return [f"PROCESS: '{lost}' belongs to the fabrication profile '{profiles.needs(lost)}', which isn't in force: its "
                f"checks did not run. Call use_profile('{profiles.needs(lost)}') or name another process"]
    from .dfm import MILLED, TURNED
    from .printed import PRINTED
    if first in PROCESS or first in MIN_WALL or first in HEAVY or first in PCB_PROCS + CUT_PROCS or first in tuple(MILLED) + tuple(TURNED) + tuple(PRINTED):
        return []
    return [REVIEW + f"PROCESS: the library has no rules for '{first or 'no process given'}': only the checks every part gets were run. "
            "Name one of standards.PROCESS, or say how this one was checked"]


def is_toothed(part):
    import re
    nm = (part.name or "").lower()
    return any(k in nm for k in TOOTH_WORDS) or bool(re.search(r"\b\d+\s*t\b", nm))


def is_pcb(part):
    proc = (part.process or "").split("+")[0].strip()
    return proc in PCB_PROCS or part.mat in PCB_MATS or "pcb" in (part.name or "").lower()


def _procs(part):
    return [x.strip() for x in (part.process or "").split("+")]


def _governor(part):
    """The governor named in the note ('governor: stiffness ...'), lower case, or ''."""
    note = (part.note or "").lower()
    i = note.find("governor:")
    return note[i + 9:].split(";")[0].strip() if i >= 0 else ""


def _edge_faces(shape):
    m = defaultdict(list)
    for f in shape.faces():
        for e in f.edges():
            m[hash(e)].append((e, f))
    return m


def _normal(face, pt):
    try:
        return face.normal_at(pt)
    except Exception:
        return None


def geometry_issues(shape):
    """Return dict of counts and a few example locations."""
    out = dict(facet_edges=0, knife_edges=0, tiny_edges=0, tiny_faces=0, examples=[])
    for f in shape.faces():
        if f.area < TINY_FACE:
            out["tiny_faces"] += 1
            if len(out["examples"]) < 6:
                c = f.center(); out["examples"].append(f"tiny face at ({c.X:.3f}, {c.Y:.3f}, {c.Z:.3f})")
    for key, lst in _edge_faces(shape).items():
        e = lst[0][0]
        if e.length < TINY_EDGE:
            out["tiny_edges"] += 1
            if len(out["examples"]) < 6:
                c = e.center(); out["examples"].append(f"tiny edge {e.length:.4f} at ({c.X:.3f}, {c.Y:.3f}, {c.Z:.3f})")
            continue
        if len(lst) != 2:
            continue
        (e, fa), (_, fb) = lst
        p = e.position_at(0.5)
        na, nb = _normal(fa, p), _normal(fb, p)
        if na is None or nb is None:
            continue
        ang = math.degrees(math.acos(max(-1.0, min(1.0, na.dot(nb)))))      # angle between outward normals
        if fa.geom_type == GeomType.PLANE and fb.geom_type == GeomType.PLANE and FACET_DEG[0] < ang < FACET_DEG[1]:
            out["facet_edges"] += 1
        if ang > 180.0 - KNIFE_DEG:
            # normals nearly opposite: either a knife edge (convex) or a crack-like slit (concave); both are bad
            out["knife_edges"] += 1
            if len(out["examples"]) < 6:
                out["examples"].append(f"knife edge {180 - ang:.0f} deg at ({p.X:.3f}, {p.Y:.3f}, {p.Z:.3f})")
    return out


def min_wall_sample(shape, n=24):
    """Rough thin-wall probe: from sample points on each face, cast inward and measure the distance to the
    opposite side (est; catches obvious slivers, not a full thickness analysis)."""
    from build123d import Vector, Axis
    thin = []
    for f in shape.faces()[:400]:
        try:
            p = f.center()
            nrm = f.normal_at(p)
            hits = shape.find_intersection_points(Axis(p - nrm * 1e-4, -nrm))
            ds = sorted((h[0] - p).length for h in hits if (h[0] - p).length > 2e-4)
            if ds:
                thin.append((ds[0], p))
        except Exception:
            continue
    return min(thin, key=lambda t: t[0]) if thin else None



def _fill(shape):
    """Fraction of the bounding box that is material. A shell is low. A chunk is high."""
    try:
        bb = shape.bounding_box()
        box = abs(bb.size.X * bb.size.Y * bb.size.Z)
        if box < 1e-9:
            return 0.0
        return shape.volume / box
    except Exception:
        return 0.0


def role_issues(part):
    """One body, one job. A closeout is not primary structure. An interface is finished or it is not a part.
    Mass past the load band is a defect, same as mass under it. references/decisions.md."""
    if part.process == "bought" or part.kit or part.internal or part.mat == "SC" or is_pcb(part):
        return []
    proc = (part.process or "").split("+")[0].strip()
    role = (getattr(part, "role", "") or "").lower()
    probs = []
    if role not in ROLES:
        msg = ("no role=: structure (carries a load or a datum), mechanism (moves or transmits torque), "
               "or closeout (keeps something in or out, and carries no load). One body, one role")
        probs.append(msg if proc in HEAVY else REVIEW + msg)
        return probs
    why = getattr(part, "why", "") or ""
    if role == "closeout" and proc in HEAVY and part.mat in METAL and not why:
        probs.append("closeout is heavy metal with no why=: use the lightest process that meets the barrier "
                     "(sheet, a molding, or a thin ribbed shell). Metal only when the barrier itself takes a "
                     "named load, and that reason goes in why=")
    if role == "structure" and getattr(part, "sf", None) is None and "governor" not in (part.note or "").lower():
        probs.append(REVIEW + "structure has no sf= and no governor in the note. Name what sets the section: "
                     "stress, stiffness, a fit, a catalog size, or a process minimum (references/decisions.md). "
                     "If you cannot name it, shrink the section until one bites")
    shell = {"die_cast", "sand_cast", "sand_print", "perm_mold", "investment_cast", "inj_mold", "molded", "forged"}
    if role in ("structure", "closeout") and proc in shell:
        f = _fill(part.shape)
        if f > 0.45:
            probs.append(REVIEW + f"material fills {f:.0%} of the bounding box on a shell process: "
                         "put the section at the extreme fiber and delete the core. Filling the envelope is not a design")
    nm, note = part.name.lower(), (part.note or "").lower()
    if any(w in nm for w in ("mount", "bracket")) and not any(w in note for w in ("pattern", "bolt", "screw", "pilot", "slot")):
        probs.append(REVIEW + "interface not finished: vendor fastener pattern, pilot or removal feature, "
                     "a member that takes the load into the primary structure, and broken edges. "
                     "A plate with holes is not a part yet")
    return probs


def part_issues(part):
    """List of plain-language problems for one Part (empty = good part)."""
    probs = []
    g = geometry_issues(part.shape)
    if g["facet_edges"] >= FACET_MIN:
        probs.append(f"faceted curve: {g['facet_edges']} flat-to-flat edges under {FACET_DEG[1]:.0f} deg "
                     f"(build curves with arcs/splines: arc_sector, poly_prism smooth, revolve)")
    if g["knife_edges"]:
        probs.append(f"{g['knife_edges']} knife edge(s) / sharp point(s) under {KNIFE_DEG:.0f} deg")
    if g["tiny_edges"] or g["tiny_faces"]:
        probs.append(f"boolean leftovers: {g['tiny_edges']} edge(s) < {TINY_EDGE} in, {g['tiny_faces']} tiny face(s)")
    proc = (part.process or "").split("+")[0].strip()
    wmin = MIN_WALL.get(proc)
    if wmin and part.process != "bought" and not part.kit:
        w = min_wall_sample(part.shape)
        if w and w[0] < wmin:
            p = w[1]
            probs.append(f"thin wall {w[0]:.3f} in (< {wmin} for {proc}) near ({p.X:.2f}, {p.Y:.2f}, {p.Z:.2f})")
    nm = part.name.lower()
    if any(k in nm for k in ROTATING_WORDS) and part.process != "bought" and not part.kit \
            and part.group != "fixed" and not getattr(part, "drive", ""):
        probs.append("no torque transfer feature declared (drive=: hex bore, spline, bolt circle, key, pins, "
                     "integral with shaft, or 'idler' for a free gear)")
    if part.process != "bought" and not part.kit and part.mat != "SC" and not part.internal \
            and not getattr(part, "route", ""):
        probs.append(REVIEW + "no process route: say route='<process> <material>, <why it suits the quantity and the shop>' "
                     "(references/process-select.md) and shape the part for the process it is built for")
    src = getattr(part, "src", "") or ""
    if (part.process == "bought" or part.kit) and part.mat != "SC":
        if not (src.startswith("vendor STEP") or src.startswith("catalog")):
            probs.append("bought part without a real source: give src='vendor STEP <file>' or "
                         "'catalog <vendor> <PN> <link>'; ask the user for the STEP")
    text = (part.name + " " + part.note).lower()
    if "envelope" in text and not src.startswith("vendor STEP"):
        from .profiles import words
        what = getattr(part, "component", "") or next((k for k in VENDOR_WORDS + words("motor") if k in text), "")
        if what:
            probs.append("estimated envelope stands in for a motor/servo/bearing/wheel: ask the user for the vendor STEP")
        elif part.process == "bought" or part.kit or part.mat == "SC":
            probs.append(REVIEW + "estimated envelope: say what it stands for with component= ('motor', 'bearing', "
                         "'controller' ...), and ask the user for the vendor STEP where a fit or a clearance hangs on it")
    if src.startswith("vendor STEP"):
        from .hardware import VENDOR_VOL
        fn = src[len("vendor STEP"):].strip().split()[0] if src[len("vendor STEP"):].strip() else ""
        base = fn.split("/")[-1]
        if base in VENDOR_VOL and abs(part.shape.volume - VENDOR_VOL[base]) > 1e-3 * max(VENDOR_VOL[base], 1e-6):
            probs.append(f"vendor part changed from the STEP as supplied (volume {part.shape.volume:.4f} vs "
                         f"{VENDOR_VOL[base]:.4f}): never cut or modify a bought part (motor shafts stay as made)")
    probs += process_issues(part)
    from .dfm import dfm_issues
    probs += dfm_issues(part)
    probs += role_issues(part)
    probs += form_issues(part)
    sf = getattr(part, "sf", None)
    if sf is not None and sf < SF_FAIL:
        probs.append(f"safety factor {sf:.2f} under {SF_FAIL:.1f}: it fails on its load case")
    elif sf is not None and sf < SF_REVIEW:
        probs.append(REVIEW + f"safety factor {sf:.2f} (between {SF_FAIL:.0f} and {SF_REVIEW:.0f}): "
                     "sometimes fine, decide on the load case")
    elif sf is not None and sf > SF_HIGH and (getattr(part, "role", "") or "").lower() == "structure" \
            and not (_governor(part) and not _governor(part).startswith("stress")):
        probs.append(REVIEW + f"safety factor {sf:.1f} is above {SF_HIGH:.0f}: the section is heavier than the "
                     "load band. If a fit or a catalog size forces it, say so in the note. Otherwise remove material")
    return probs


# House radius family (in): edge break, local transition, shell. About 3x apart. references/form.md.
HOUSE_R = (0.030, 0.125, 0.375)


def _convex_plane_corner(shape, p, na, nb, eps=2e-3):
    """True when both offset probes land outside the solid: a convex corner, not a pocket."""
    d1, d2 = na - nb, nb - na
    if d1.length < 1e-6:
        return False
    try:
        return (not shape.is_inside(p + d1.normalized() * eps)
                and not shape.is_inside(p + d2.normalized() * eps))
    except Exception:
        return False


def form_issues(part):
    """Squares and triangles meeting raw, and radii that are not one family.
    Gears and pulleys are skipped: a tooth is supposed to be sharp. references/form.md."""
    if part.process == "bought" or part.kit or part.internal or part.mat == "SC" or is_pcb(part):
        return []
    from .dfm import _drilled
    toothed = is_toothed(part)
    machined = any(p in ("cnc_mill", "cnc", "router", "cnc_mill_5ax", "cnc_mill_3p2", "manual_mill", "cnc_lathe",
                         "mill_turn", "swiss", "manual_lathe") for p in _procs(part))
    from .sheet import is_tube
    cut = all(p in CUT_PROCS or is_tube(p) for p in _procs(part))
    thin_ax = None
    if cut:
        bb = part.shape.bounding_box()
        ext = [bb.size.X, bb.size.Y, bb.size.Z]
        thin_ax = ext.index(min(ext))
    probs = []
    sharp_n, sharp_len = 0, 0.0
    radii = []
    try:
        faces = list(part.shape.faces())
    except Exception:
        return []
    for f in faces:
        if f.geom_type != GeomType.CYLINDER:
            continue
        try:
            r = f.radius
        except Exception:
            continue
        if r is None or r < 0.012 or r > 0.70:
            continue
        circ = [e for e in f.edges() if e.geom_type == GeomType.CIRCLE]
        if circ and all(abs(e.length - 2 * math.pi * r) < 1e-3 for e in circ):
            continue
        if any(e.length > 0.9 * math.pi * r for e in circ) and _drilled(part.shape, f.axis_of_rotation, r, f):
            continue                                   # a hole that something breaks into, not a radius somebody chose
        radii.append(round(float(r), 3))
    for lst in _edge_faces(part.shape).values():
        if len(lst) != 2:
            continue
        e, fa = lst[0][0], lst[0][1]
        fb = lst[1][1]
        if e.geom_type != GeomType.LINE or e.length < 0.15:
            continue
        if fa.geom_type != GeomType.PLANE or fb.geom_type != GeomType.PLANE:
            continue
        p = e.position_at(0.5)
        na, nb = _normal(fa, p), _normal(fb, p)
        if na is None or nb is None:
            continue
        ang = math.degrees(math.acos(max(-1.0, min(1.0, na.dot(nb)))))
        # ang is the angle between the face normals: 90 at a square corner, more when sharper. A 45 deg edge-break
        # chamfer meets each face at 45 (interior 135) and an obtuse facet under 70: both are left alone.
        if ang < 70 or ang > 160:
            continue
        if cut:
            # plate and sheet: the face-to-side edges are a deburr note; only plan corners (along the thickness) count
            d = e.position_at(1) - e.position_at(0)
            if abs((d.X, d.Y, d.Z)[thin_ax]) < 0.9 * e.length:
                continue
        if _convex_plane_corner(part.shape, p, na, nb):
            sharp_n += 1
            sharp_len += e.length
    named_sharp = "sharp edge:" in (part.note or "").lower()
    if (sharp_n >= 4 or sharp_len > 2.0) and not toothed:
        probs.append((REVIEW if named_sharp else "") + f"unbroken exterior corners ({sharp_n}, {sharp_len:.1f} in of edge): flats are meeting raw. "
                     "Break the edge (0.02 chamfer on a machined part) or roll the joint with the house radius "
                     "(R0.125 where a boss or plate meets a wall, R0.375 on a shell). references/form.md")
    uniq = sorted(set(radii))
    if len(uniq) > 3 and not machined and not toothed:    # machined parts: dfm.machining_issues counts radii
        shown = ", ".join(f"{r:.3f}" for r in uniq[:6])
        probs.append(REVIEW + f"radius family has {len(uniq)} sizes ({shown}): a module gets three, about 3x apart "
                     f"(house {HOUSE_R[0]}, {HOUSE_R[1]}, {HOUSE_R[2]}). Near-miss radii look like mistakes")
    for a, b in zip(uniq, uniq[1:]):
        if toothed:
            break           # root fillets and tip rounds come from the cutter
        if b > 0 and (b - a) / b < 0.30:
            probs.append(REVIEW + f"radii {a:.3f} and {b:.3f} are within 30% of each other: pick one")
            break
    return probs

