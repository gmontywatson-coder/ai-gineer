"""Claude's 3D Builds as the viewer and as the package-stage sketchpad. The plugin stays the source of truth.

Viewer (after any pass):
    m.export(out)                                   # writes <module>_full.step, with each material's color
    viewer_asm(m, "seq_s4.step", "project/main.asm.txt")
        -> a 3D Builds main.asm that opens that STEP part by part, with every part's material and density, so
           the page's mass matches the plugin's. Import the STEP into a 3D Builds design (its --import), save, and
           the person can click, circle, section, explode and measure any part. Nothing they do there changes the
           build: a comment is feedback for the next pass.

Package stage (before detail):
    package_partdown(m, "project/")                 # every plain box and cylinder becomes a part with its sizes
                                                    # as params; anything else rides along as a fixed STEP
    ... the person drags sizes and positions on the page ...
    vals = read_package("project/")                 # {pn: {param: inches}} read back from the saved files
    changes = apply_package(m, vals)                # rebuilds those envelopes in the Module, lists what moved
    m.package_check()                               # the plugin's hard checks judge the layout they chose
Write the frozen values into the SPEC (the build decides which SPEC entry each one is); the detailed build then
reads them from there like any other number.
"""
import math, os, re

from .standards import MATERIALS

KGM3_PER_LBIN3 = 27679.9
_PD_NAME = {"AL": "Aluminum", "FE": "Steel", "TI": "Titanium", "MG": "Magnesium", "ZN": "Zinc", "BRZ": "Bronze",
            "PA12": "PA12", "PC": "Polycarbonate", "XYZ": "PETG", "ABS": "ABS", "PCABS": "PC-ABS", "PA66": "PA66 GF30",
            "POM": "Acetal", "PP": "Polypropylene", "PBT": "PBT GF30", "PE": "HDPE", "TPU": "TPU", "PEEK": "PEEK",
            "RES": "Resin", "RUB": "Rubber", "SC": "Space claim"}


def body_name(label):
    """The name 3D Builds gives a STEP body: lower case, runs of other characters as one underscore."""
    return re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")


def _mat(code):
    name = _PD_NAME.get(code, code)
    dens = MATERIALS.get(code, ("", 0.1))[1] * KGM3_PER_LBIN3
    return f'["{name}", {max(dens, 1):.0f} kg/m3]'


def viewer_asm(m, step_name, path=None, title=None):
    """A main.asm that shows the plugin's full STEP part by part, each with its material and the plugin's density."""
    use = "opened_" + body_name(os.path.splitext(step_name)[0])
    mats = [f"    {body_name(p.full_name)}: {_mat(p.mat)}" for p in m.parts]
    txt = (f'partdown 2\nassembly "{(title or m.name)}" {{\n'
           f'  // why: shown from the plugin\'s export; edit the build, not this file\n'
           f'  use {use} = assembly("{step_name}", material: [\n' + ",\n".join(mats) + "\n  ])\n"
           f"  joint at_{use} = fixed(world, {use}.world, same_way: true)\n}}\n")
    if path:
        open(path, "w").write(txt)
    return txt


# ---------------- package stage ----------------
def _prim(shape, tol=1e-4):
    """('box', dict) or ('cyl', dict) for an axis-aligned box or solid cylinder, else (None, None). Inches."""
    try:
        sols = shape.solids()
        if len(sols) != 1:
            return None, None
        s = sols[0]
        bb = s.bounding_box()
        dx, dy, dz = bb.max.X - bb.min.X, bb.max.Y - bb.min.Y, bb.max.Z - bb.min.Z
        faces = s.faces()
        kinds = sorted(f.geom_type.name for f in faces)
        V = s.volume
        if len(faces) == 6 and all(k == "PLANE" for k in kinds) and abs(V - dx * dy * dz) < tol * max(1, V):
            return "box", dict(x=(bb.min.X + bb.max.X) / 2, y=(bb.min.Y + bb.max.Y) / 2, z0=bb.min.Z, w=dx, d=dy, h=dz)
        if len(faces) == 3 and kinds.count("CYLINDER") == 1 and kinds.count("PLANE") == 2:
            for ax, (a, b, L) in (("z", (dx, dy, dz)), ("x", (dy, dz, dx)), ("y", (dx, dz, dy))):
                if abs(a - b) < 1e-5 and abs(V - math.pi * (a / 2) ** 2 * L) < 1e-3 * max(1, V):
                    c = dict(x=(bb.min.X + bb.max.X) / 2, y=(bb.min.Y + bb.max.Y) / 2, z=(bb.min.Z + bb.max.Z) / 2)
                    start = {"z": bb.min.Z, "x": bb.min.X, "y": bb.min.Y}[ax]
                    return "cyl", dict(axis=ax, c=c, start=start, dia=a, length=L)
    except Exception:
        pass
    return None, None


def _p(name, v, label):
    return f'  param {name}: length = {v:.4f} inch "{label}"'


def _part_text(p, kind, g):
    from .render import COLORS
    dens = max(MATERIALS.get(p.mat, ("", 0.1))[1] * KGM3_PER_LBIN3, 1)
    L = ["partdown 2", f'part "{p.full_name}" {{', f'  material "{_PD_NAME.get(p.mat, p.mat)}" (density: {dens:.0f} kg/m3)',
         f'  color "{COLORS.get(p.mat, "#999999")}"',
         "  bought" if p.process == "bought" else f'  made by {"print" if p.mat in ("PA12", "XYZ", "RES") else "machine"}',
         f"  // why: a package envelope from the plugin; the plugin reads these params back"]
    if kind == "box":
        L += [_p("x", g["x"], "Center x"), _p("y", g["y"], "Center y"), _p("z0", g["z0"], "Bottom"),
              _p("w", g["w"], "Width (x)"), _p("d", g["d"], "Depth (y)"), _p("h", g["h"], "Height (z)"),
              "  sketch plan on xy(z0) { outline = rect(w, d, center: [x, y]) }", "  body = extrude(plan, h)"]
    else:
        ax = g["axis"]
        c = g["c"]
        L += [_p(k, c[k], f"Axis {k}") for k in "xyz" if k != ax]
        L += [_p("start", g["start"], f"Start along {ax}"), _p("dia", g["dia"], "Diameter"),
              _p("length", g["length"], "Length")]
        if ax == "z":
            L += ["  sketch plan on xy(start) { outline = circle(d: dia, center: [x, y]) }"]
        elif ax == "x":
            L += ["  sketch plan on yz(start) { outline = circle(d: dia, center: [y, z]) }"]
        else:                                   # xz(k) lies at y = -k and extrudes toward -y
            L += ["  sketch plan on xz(-(start + length)) { outline = circle(d: dia, center: [x, z]) }"]
        L += ["  body = extrude(plan, length)"]
    L += ["  frame origin = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])", "}"]
    return "\n".join(L) + "\n"


def package_partdown(m, project_dir, title=None, fixed_step="package_fixed.step"):
    """Write the Module's plain layout as 3D Builds files: one editable part per box or cylinder envelope (its
    position and size as params, in inches), every other part in one fixed STEP. Returns the file names written."""
    from build123d import Compound, export_step, Unit
    os.makedirs(project_dir, exist_ok=True)
    files, uses, fixed = [], [], []
    for p in m.parts:
        shape = p.simple if getattr(p, "simple", None) is not None else p.shape
        kind, g = _prim(shape)
        if kind is None:
            fixed.append(p)
            continue
        fn = body_name(p.pn) + ".part"
        open(os.path.join(project_dir, fn + ".txt"), "w").write(_part_text(p, kind, g))
        files.append(fn + ".txt")
        n = body_name(p.pn) if body_name(p.pn)[:1].isalpha() else "p_" + body_name(p.pn)
        uses += [f'  use {n} = part("{fn}")', f"  joint at_{n} = fixed(world, {n}.origin, same_way: true)"]
    if fixed:
        sh = []
        for p in fixed:
            s = p.simple if getattr(p, "simple", None) is not None else p.shape
            s.label = p.full_name
            sh.append(s)
        stp = os.path.join(project_dir, "_" + fixed_step)
        export_step(Compound(children=sh), stp, unit=Unit.IN)
        files.append("_" + fixed_step + "  (import this with the 3D Builds --import; it stays fixed)")
        uses += [f'  use fixed_parts = assembly("{fixed_step}")',
                 "  joint at_fixed_parts = fixed(world, fixed_parts.world, same_way: true)"]
    nm = title or (m.name if "package" in m.name.lower() else m.name + " package")
    txt = (f'partdown 2\nassembly "{nm}" {{\n'
           "  // why: the package stage; sizes dragged here go back into the SPEC through the plugin\n"
           + "\n".join(uses) + "\n}\n")
    open(os.path.join(project_dir, "main.asm.txt"), "w").write(txt)
    files.append("main.asm.txt")
    return files


_NUM = re.compile(r"param\s+([a-z0-9_]+)\s*:\s*length\s*=\s*(-?[0-9.]+(?:e-?\d+)?)\s*(inch|in|mm|ft|cm)?\b")


def read_package(project_dir):
    """{pn file stem: {param: value in inches}} from every package part in a 3D Builds project folder (after the
    page has saved them, values may be in mm; both are read)."""
    out = {}
    for fn in sorted(os.listdir(project_dir)):
        if not fn.endswith(".part.txt"):
            continue
        txt = open(os.path.join(project_dir, fn)).read()
        if "the plugin reads these params back" not in txt:
            continue
        vals = {}
        for k, v, u in _NUM.findall(txt):
            v = float(v)
            vals[k] = v if u in ("inch", "in") else v * 12 if u == "ft" else v / 2.54 if u == "cm" else v / 25.4
        out[fn[:-len(".part.txt")]] = vals
    return out


def apply_package(m, vals, tol=1e-4):
    """Rebuild each package envelope in the Module from the values read back, and list what changed."""
    from .geom import box, cyl
    from build123d import Pos, Rot
    changes = []
    for p in m.parts:
        k = body_name(p.pn)
        if k not in vals:
            continue
        v = vals[k]
        shape = p.simple if getattr(p, "simple", None) is not None else p.shape
        kind, g = _prim(shape)
        if kind == "box":
            old = dict(x=g["x"], y=g["y"], z0=g["z0"], w=g["w"], d=g["d"], h=g["h"])
            new = {kk: v.get(kk, old[kk]) for kk in old}
            ns = box(new["x"] - new["w"] / 2, new["x"] + new["w"] / 2, new["y"] - new["d"] / 2,
                     new["y"] + new["d"] / 2, new["z0"], new["z0"] + new["h"])
        elif kind == "cyl":
            old = {k: g["c"][k] for k in "xyz" if k != g["axis"]}
            old.update(start=g["start"], dia=g["dia"], length=g["length"])
            new = {kk: v.get(kk, old[kk]) for kk in old}
            r, s0, L = new["dia"] / 2, new["start"], new["length"]
            ax = g["axis"]
            if ax == "z":
                ns = cyl(new["x"], new["y"], r, s0, s0 + L)
            elif ax == "x":
                ns = Pos(s0, new["y"], new["z"]) * Rot(0, 90, 0) * cyl(0, 0, r, 0, L)
            else:
                ns = Pos(new["x"], s0, new["z"]) * Rot(-90, 0, 0) * cyl(0, 0, r, 0, L)
        else:
            continue
        diff = {kk: (round(old[kk], 4), round(new[kk], 4)) for kk in old if abs(old[kk] - new[kk]) > tol}
        if diff:
            if getattr(p, "simple", None) is not None:
                p.simple = ns
            else:
                p.shape = ns
            changes.append((p.pn, diff))
    return changes


def write_frozen(vals, path):
    """The package as the person left it, as a Python file the SPEC can import (PACKAGE[pn][param], inches)."""
    with open(path, "w") as f:
        f.write('"""Package dimensions frozen at the package stage (inches). Source: the 3D Builds package design.\n'
                'The SPEC reads these; change them there or in a new package pass, not in the part code."""\n')
        f.write("PACKAGE = {\n")
        for k, v in sorted(vals.items()):
            f.write(f"    {k!r}: {{" + ", ".join(f"{kk!r}: {vv:.4f}" for kk, vv in sorted(v.items())) + "},\n")
        f.write("}\n")
    return path
