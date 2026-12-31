"""Quote-ready drawings: a one-page PDF that goes with the STEP. Inches. references/drawings.md says why.

A shop quotes from the STEP for geometry. The drawing carries only what the model cannot: material and finish,
the default tolerance block, threads, the few critical features with their tolerances and the reason for each,
and what to inspect. Every tolerance on it is a price, so the sheet is built to be loose:
- The default block is what the part's process holds at no premium. Nothing is tightened by habit.
- A feature is called out tighter only with a reason: a fit (bearing press, slip, dowel) or a stack-up that needs
  it (stackup.py). The reason prints next to the callout. A tight callout with no reason is flagged.
- A callout tighter than the process can hold at all is flagged: change the design (one setup, a datum that
  follows function, a slot or shim that absorbs the error) or add an operation (ream, finish-machine a print).

    from aigineer.drawing import drawing
    drawing(part, "out/C-01.pdf", stacks=[s1], finish="clear anodize type II", qty="4 prototypes",
            inspect="ballooned features only, hand tools")

Views are hidden-line projections of the solid (front, top, right in third-angle projection, plus iso). There are no
dimension lines: geometry comes from the STEP, and the critical features table names each controlled feature, its
tolerance, its datum and why. Shops quote from exactly that ("critical dimensions only" drawings).
"""
import math, os, re, warnings

# Default tolerance blocks by process family (in). From references/drawings.md section 1.
TOL_BLOCK = {
    "machined": [".X  +/-.030", ".XX  +/-.010", ".XXX  +/-.005", "ANGLES  +/-0.5 deg", "or ISO 2768-mK"],
    "sheet": ["SAME FLAT  +/-.005 to .010", "TO A BEND  +/-.015", "ACROSS BENDS  +/-.030", "BEND ANGLE  +/-1 deg"],
    "cut": ["CUT PROFILE  +/-.010", "FLATNESS AS SUPPLIED STOCK"],
    "printed": ["+/-.010 OR +/-.002 IN/IN, WHICHEVER IS LARGER", "FITS: SEE TABLE (MACHINE OR REAM AFTER)"],
    "molded": ["+/-.005 + .002 IN/IN", "CRITICAL FEATURES: SEE TABLE ONLY", "DRAFT 1-2 DEG UNLESS SHOWN"],
    "cast": ["AS-CAST  +/-.010 + .001 IN/IN", "MACHINED FACES  +/-.005"],
}
FAMILY = {"cnc_mill": "machined", "cnc_mill_3p2": "machined", "cnc_lathe": "machined", "mill_turn": "machined",
          "swiss": "machined", "manual_mill": "machined", "manual_lathe": "machined", "wire_edm": "machined",
          "sheet_metal": "sheet", "laser": "cut", "waterjet": "cut", "router": "cut", "plasma": "cut",
          "fdm": "printed", "fdm_cf": "printed", "sla": "printed", "sls_pa12": "printed", "sls_pa11": "printed",
          "mjf_pa12": "printed", "lpbf_ti": "printed", "lpbf_al": "printed", "cff": "printed",
          "inj_mold": "molded", "molded": "molded", "die_cast": "cast", "investment_cast": "cast",
          "sand_cast": "cast", "perm_mold": "cast"}
# Tightest a process holds with a normal extra operation (in, +/-), est from references/drawings.md section 1.
CAPABLE = {"machined": 0.0002, "sheet": 0.005, "cut": 0.005, "printed": 0.004, "molded": 0.002, "cast": 0.003}
REASON_WORDS = ("press", "slip", "fit", "bearing", "dowel", "ream", "seal", "stack", "mesh", "h6", "h7",
                "g6", "k5", "m5")
TOL_RE = re.compile(r"(?:\+/-|±)\s*(0?\.\d+)|\+(0?\.\d+)\s*/\s*-(0?\.\d+)|position\s+(0?\.\d+)", re.I)


def family(part):
    for p in (part.process or "").split("+"):
        f = FAMILY.get(p.strip())
        if f:
            return f
    return "machined"


def _tightest(text):
    """Smallest +/- half band named in a callout string, or None."""
    vals = []
    for m in TOL_RE.finditer(text):
        if m.group(1):
            vals.append(float(m.group(1)))
        elif m.group(2):
            vals.append((float(m.group(2)) + float(m.group(3))) / 2.0)
        elif m.group(4):
            vals.append(float(m.group(4)) / 2.0)          # diametral zone -> radial half band
    vals = [v for v in vals if v > 0]
    return min(vals) if vals else None


def callouts(part, stacks=()):
    """Rows for the critical features table: (feature text, tightest +/-, reason). From part.gdt and from every
    stack dimension on this part (with the allocated tolerance when the stack suggests one)."""
    rows = []
    for g in getattr(part, "gdt", ()) or ():
        why = ""
        m = re.search(r"\(([^)]*)\)", g)
        if m:
            why = m.group(1)
        rows.append((g, _tightest(g), why))
    for s in stacks:
        for d in s.dims:
            if d.part == part.pn and not d.fixed:
                tol = s.alloc.get(d.name, d.half)
                rows.append((f"{d.name}: {d.nominal:.4f} +/-{tol:g}", tol, f"stack: {s.name}"))
    return rows


def drawing_issues(part, stacks=()):
    """Review and fail lines for the gate: tight with no reason, tighter than the process can hold."""
    from .stackup import free_tol
    out = []
    fam = family(part)
    free = free_tol(part.process) or 0.005
    for text, tol, why in callouts(part, stacks):
        if tol is None:
            continue
        reasoned = bool(why) or any(w in text.lower() for w in REASON_WORDS)
        if tol < CAPABLE[fam] - 1e-12:
            out.append(f"REVIEW: drawing: '{text}' asks +/-{tol:g}, tighter than {fam} parts hold even with an extra "
                       "operation. Change the design so it needs less, or name the operation (ream, finish-machine)")
        elif tol < free - 1e-12 and not reasoned:
            out.append(f"REVIEW: drawing: '{text}' is tighter than the process's free +/-{free:g} with no reason. "
                       "Every tight tolerance costs money: give it a fit or a stack, or loosen it")
    return out


def _edges_2d(shape, origin, up):
    from build123d import Vector
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        vis, hid = shape.project_to_viewport(origin, up)
    def lines(edges):
        out = []
        for e in edges:
            n = 2 if e.geom_type.name == "LINE" else 24
            out.append([(p.X, p.Y) for p in (e @ (i / n) for i in range(n + 1))])
        return out
    return lines(vis), lines(hid)


def drawing(part, path, stacks=(), finish="", qty="", inspect="ballooned (table) features only",
            notes=(), rev="A", iso2768=False):
    """Write a one-page PDF drawing for part to path. Returns the review lines for the gate. Needs matplotlib."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from .standards import MATERIALS

    shape = part.shape
    bb = shape.bounding_box()
    c = bb.center()
    D = 10 * max(bb.size.X, bb.size.Y, bb.size.Z, 1e-3)
    views = {"FRONT": ((c.X, c.Y - D, c.Z), (0, 0, 1)), "TOP": ((c.X, c.Y, c.Z + D), (0, 1, 0)),
             "RIGHT": ((c.X + D, c.Y, c.Z), (0, 0, 1)), "ISO": ((c.X + D, c.Y - D, c.Z + D), (0, 0, 1))}
    fig = plt.figure(figsize=(17, 11))                 # ANSI B, landscape
    fig.patch.set_facecolor("white")
    frame = fig.add_axes([0.02, 0.02, 0.96, 0.96]); frame.set_xticks([]); frame.set_yticks([])
    slots = {"TOP": [0.05, 0.56, 0.30, 0.36], "FRONT": [0.05, 0.19, 0.30, 0.36],
             "RIGHT": [0.37, 0.19, 0.24, 0.36], "ISO": [0.37, 0.56, 0.24, 0.36]}
    proj = {n: _edges_2d(shape, o, u) for n, (o, u) in views.items()}
    # one scale for the three orthographic views (inches of part per inch of paper), so they read together
    ext = 1e-6
    for n, (vis, hid) in proj.items():
        pts = [q for pl in vis + hid for q in pl]
        if pts and n != "ISO":
            xs, ys = zip(*pts)
            sl = slots[n]
            ext = max(ext, (max(xs) - min(xs)) / (sl[2] * 17 * 0.9), (max(ys) - min(ys)) / (sl[3] * 11 * 0.85))
    for name, (vis, hid) in proj.items():
        sl = slots[name]
        ax = fig.add_axes(sl); ax.set_aspect("equal"); ax.axis("off")
        for pl in hid:
            xs, ys = zip(*pl); ax.plot(xs, ys, color="0.6", lw=0.6, ls=(0, (4, 3)))
        for pl in vis:
            xs, ys = zip(*pl); ax.plot(xs, ys, color="k", lw=0.9)
        pts = [q for pl in vis + hid for q in pl]
        if pts and name != "ISO":
            xs, ys = zip(*pts)
            cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
            ax.set_xlim(cx - ext * sl[2] * 17 / 2, cx + ext * sl[2] * 17 / 2)
            ax.set_ylim(cy - ext * sl[3] * 11 / 2, cy + ext * sl[3] * 11 / 2)
        ax.set_title(name + ("" if name == "ISO" else (f"  (scale {1 / ext:.2g}:1)" if ext < 1 else f"  (scale 1:{ext:.2g})")), fontsize=9, loc="left")
    # critical features table and notes: blocks of (text, size, weight, family, drop), a callout or a note never split over two sheets
    rows = callouts(part, stacks)
    small = lambda s: [(chunk, 7.5, "normal", "monospace", 0.035) for chunk in _wrap(s, 70)]      # noqa: E731
    head = lambda s: (s, 10, "bold", "sans-serif", 0.05)      # noqa: E731
    table = [small(f"{i}. {text}" + (f"  [why: {why}]" if why and why not in text else "")) for i, (text, tol, why) in enumerate(rows, 1)]
    table = table or [[("None: every feature to the default block.", 8, "normal", "sans-serif", 0.04)]]
    table[0] = [head("CRITICAL FEATURES (INSPECT THESE)")] + table[0]
    fam = family(part)
    base = [f"1. MATERIAL: {part.grade or MATERIALS.get(part.mat, ('?',))[0]}",
            f"2. FINISH: {finish or 'as machined / as supplied'}" + (" (mask fits listed above)" if finish else ""),
            "3. GEOMETRY PER STEP FILE OF SAME REV; STEP GOVERNS UNLESS TABLE ABOVE SAYS OTHERWISE",
            "4. BREAK SHARP EDGES .005-.020 UNLESS NOTED; INSIDE RADII PER MODEL",
            "5. THREADS: UN 2B / METRIC 6H UNLESS NOTED; TAPPED DEPTH PER MODEL",
            f"6. INSPECT: {inspect}"]
    base += [f"{i}. {n}" for i, n in enumerate(notes, 7)]
    told = [small(n) for n in base]
    told[0] = [("", 7.5, "normal", "monospace", 0.02), head("NOTES")] + told[0]
    more = _column(fig, [0.63, 0.40, 0.34, 0.54], table + told, "CONTINUED ON SHEET 2")      # it ends above the title block
    # title block
    tb = fig.add_axes([0.63, 0.04, 0.34, 0.33]); tb.set_xticks([]); tb.set_yticks([])
    block = TOL_BLOCK[fam] if not iso2768 else ["ISO 2768-mK (GENERAL)"]
    lines = [("PART", f"{part.pn}  {part.name}"), ("REV", rev), ("PROCESS", part.process),
             ("QTY", qty or "-"), ("UNITS", "INCH"), ("PROJECTION", "THIRD ANGLE"),
             ("STANDARD", "ASME Y14.5"), ("TOLERANCES UNLESS NOTED", "")]
    yy = 0.94
    for k, v in lines:
        tb.text(0.03, yy, k, fontsize=7, color="0.35", va="top"); tb.text(0.42, yy, v, fontsize=8, va="top")
        yy -= 0.075
    for b in block:
        tb.text(0.06, yy, b, fontsize=7.5, va="top", family="monospace"); yy -= 0.06
    sheets = [fig]
    while more:
        n = len(sheets) + 1
        s = plt.figure(figsize=(17, 11)); s.patch.set_facecolor("white")
        s.add_axes([0.02, 0.02, 0.96, 0.96], xticks=[], yticks=[])
        s.text(0.05, 0.945, f"{part.pn}  {part.name}   REV {rev}   SHEET {n}: FEATURES AND NOTES, CONTINUED", fontsize=10, weight="bold", va="top")
        for x in (0.05, 0.37, 0.67):
            more = _column(s, [x, 0.06, 0.29, 0.86], more, "") if more else more
        if more:
            s.text(0.05, 0.035, f"CONTINUED ON SHEET {n + 1}", fontsize=9, weight="bold")
        sheets.append(s)
    if len(sheets) > 1:
        fig.text(0.37, 0.945, f"SHEET 1 OF {len(sheets)}", fontsize=9, weight="bold", va="top")
    if len(sheets) == 1 or not str(path).lower().endswith(".pdf"):
        fig.savefig(path)
        for n, s in enumerate(sheets[1:], 2):            # a picture holds one sheet: the rest go beside it
            s.savefig("{0}_sheet{2}{1}".format(*os.path.splitext(str(path)), n))
    else:
        from matplotlib.backends.backend_pdf import PdfPages
        with PdfPages(path) as pdf:
            for s in sheets:
                pdf.savefig(s)
    for s in sheets:
        plt.close(s)
    return drawing_issues(part, stacks)


def _column(fig, box, blocks, more):
    """Print blocks of lines down one column and stop before its end; what didn't fit comes back. The drops are in shares of the 0.54 high column
    of sheet 1, so the lines sit as close on every sheet."""
    ax = fig.add_axes(box); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    k, y = 0.54 / box[3], 0.98
    left = sum(b[4] for bl in blocks for b in bl) * k
    end = 0.045 * k if more and left > y else 0.0          # room for the line that says there is more
    for i, bl in enumerate(blocks):
        h = sum(b[4] for b in bl) * k
        if y - h < end and i:
            if more:
                ax.text(0, y - 0.005, more, fontsize=9, weight="bold", va="top")
            return blocks[i:]
        for text, size, weight, family_, drop in bl:
            ax.text(0, y, text, fontsize=size, weight=weight, family=family_, va="top"); y -= drop * k
    return []


def _wrap(s, n):
    out, line = [], ""
    for w in s.split(" "):
        if len(line) + len(w) + 1 > n:
            out.append(line); line = "   " + w
        else:
            line = line + " " + w if line else w
    if line:
        out.append(line)
    return out
