"""Part registry: names, materials, BOM, mass/CG, clearance check, STEP export, previews."""
import copy, csv, hashlib, json, math, os, re, shutil, time
from dataclasses import dataclass, field
from build123d import Compound, export_step, Unit, CenterOf
from contextlib import contextmanager
from . import bounds as _bounds, fingerprint as _fp, profiles
from .standards import MATERIALS, PROCESS, CLEARANCE_MOVING


@dataclass
class Part:
    pn: str                      # part number, e.g. "C-06"
    name: str                    # plain name, e.g. "Idler 49T 24DP"
    mat: str                     # material code (MATERIALS key): becomes the _SUFFIX
    process: str                 # PROCESS key or "a + b"
    shape: object                # build123d solid in the global frame, inches
    group: str = "fixed"         # motion group: parts in different groups move relative to each other
    vendor: str = ""
    vpn: str = ""
    grade: str = ""              # alloy / grade / finish, e.g. "7075-T6 hard anodise"
    note: str = ""               # fits, tolerances, (est) flags
    tol: float = None            # worst-case surface tolerance (in); default from process
    allow: tuple = ()            # pns this part may touch or run closer than the rule to. It lifts the gap rule, not the look: gear teeth
                                 # that overlap fail all the same, and any other overlap is listed with its size
    simple: object = None        # simplified body (gear/pulley disk, screw envelope); default = shape
    qty: int = 1
    kit: str = ""                # parts of one bought assembly (a bearing's races): never checked against each other
    internal: bool = False       # internal stand-in (rolling band): exported, but skipped by the clearance check
    drive: str = ""              # torque transfer feature for gears/pulleys/wheels: "1/2 hex bore", "6x #6 bolt circle",
                                 # "SplineXS", "integral with shaft", "idler (free on 2x 6800)" ...
    src: str = ""                # bought parts: "vendor STEP <file>" or "catalog <vendor> <PN> <link>"
    sf: float = None             # safety factor on the part's load case (strength.py); flagged under 2.0
    fea: object = None           # stress.FEAResult when the load case was run on the real shape (stress.fea(...).apply)
    keeps: tuple = ()            # carried-over features from a prior design (INHERIT in the SPEC), checked by name
    gdt: tuple = ()              # datums and tolerances for the drawing, e.g. ("A: mounting face", "B: 1.6250 bore
                                 # +0.0000/-0.0005 (press 6807)", "4x #10-32 position 0.005 |A|B|"); dfm.py, references/dfm.md
    tool_axes: tuple = ()        # milled parts: cutter directions, e.g. ((0,0,1),) ; default = thinnest axis
    pull: tuple = ()             # die cast / molded parts: draw direction, e.g. (0,0,1)
    route: str = ""              # how it is really made and why: "laser 6061, ten off" (references/process-select.md); a made
                                 # part without one is listed for review. A second route only where the choice is open
    role: str = ""               # structure | mechanism | closeout. One body, one role (references/decisions.md).
    why: str = ""                # closeout in metal: the named load a lighter process cannot carry. Empty = rejected.
    load: str = ""               # bearing bores: "outer_rotating" (part turns on a fixed stud: press the bore) or
                                 # "inner_rotating" (shaft turns: press the shaft, slip the bore)
    build: tuple = ()            # printed parts: build direction (unit vector); default = least support area
    detail: object = None        # fine detail drawn only when it is needed: a function that takes the plain shape (or
                                 # nothing; lambda k=k: ... takes nothing) and returns the finished one (gear teeth, threads, knurl, tread, cast blends).
                                 # While iterating the part stands as its plain shape; the export always draws it.
    smooth: object = False       # a part whose form is meant to flow (swoops, cast or molded skins): True checks it for
                                 # creases, "g2" also for curvature jumps; export draws its reflection-stripe PNG
    volume: int = 0              # units a year in production (process pick); 0 = a one-off or a few
    component: str = ""          # bought parts and stand-ins: what it is ("motor", "bearing", "servo", "controller")

    def __post_init__(self):
        from .profiles import resolve
        self.process = resolve(self.process, strict=False)

    @property
    def full_name(self):
        return f"{self.pn} {self.name}_{self.mat}"

    @property
    def surface_tol(self):
        if self.tol is not None:
            return self.tol
        ts = [PROCESS.get(p.strip(), {}).get("tol") for p in self.process.split("+")]
        ts = [t for t in ts if t]
        return min(ts) if ts else 0.0


class Module:
    def __init__(self, name, rules=None):
        self.name = name
        self.parts = []
        self.rules = rules or {}       # {(pnA, pnB): min_gap} designed gaps smaller than the 0.10 rule

    def add(self, part):
        if part.mat not in MATERIALS:
            raise ValueError(f"{part.pn}: unknown material code {part.mat}")
        part.process = profiles.resolve(part.process)           # a name that moved into a profile stops here until it is chosen
        from .buildcache import SHAPE_DEPS, SHAPE_SRC
        part.built_by = SHAPE_SRC.get(id(part.shape), "")       # the cached function that made it, for DEPENDS.md: asked before solids()
        part.rests_on = SHAPE_DEPS.get(id(part.shape), {})      # hands back a new object for the same solid
        sols = part.shape.solids()
        if part.process == "bought" and len(sols) > 1 and all(x.is_valid for x in sols):
            part.shape = Compound(children=list(sols))       # a vendor STEP may hold several bodies
        elif len(sols) != 1 or not sols[0].is_valid:
            raise ValueError(f"{part.pn} {part.name}: must be one valid solid (got {len(sols)})")
        else:
            part.shape = sols[0]
        if part.detail is not None:
            part._plain, part._detailed = part.shape, False
        part.shape.label = part.full_name
        if any(p.pn == part.pn for p in self.parts):
            raise ValueError(f"duplicate part number {part.pn}")
        self.parts.append(part)
        return part

    def running_gap(self, pns_a, pns_b, gap, why):
        """Declare designed gaps smaller than the 0.10 rule (e.g. bearing-located running gaps [0.03]).
        Every declaration needs a reason; it is printed in the report."""
        for a in pns_a:
            for b in pns_b:
                self.rules[(a, b)] = gap
        self.declared = getattr(self, "declared", []) + [f"{', '.join(pns_a)} vs {', '.join(pns_b)}: [{gap}] {why}"]

    def accept_quality(self, pn, why):
        """Declare a quality flag on one part as intended (e.g. a deliberate 12-point hex). Printed in the report."""
        self.quality_ok = getattr(self, "quality_ok", {}); self.quality_ok[pn] = why

    def quality(self):
        """Per-part quality problems (quality.py) plus SPEC carry-over checks. {pn: [problems]}"""
        from .quality import part_issues, REVIEW
        ok = getattr(self, "quality_ok", {})
        out = {}
        self.review = {}                 # flags that need the user's decision but do not fail the part
        lines = self._allowed()[1]
        if lines:
            self.review["ALLOWED PAIRS"] = lines
        todo = self._part_units()
        got = self._solve(todo)
        quality = {self.parts[u["i"]].pn: got[u["key"]] for u in todo if u["kind"] == "part"}
        smooth = {self.parts[u["i"]].pn: got[u["key"]] for u in todo if u["kind"] == "smooth"}
        for p in self.parts:
            if p.internal or p.pn in ok:
                continue
            probs = list(quality[p.pn])
            from .drawing import drawing_issues
            probs += drawing_issues(p, getattr(self, "stacks", []))
            from .buildcache import FILLET_LOG
            probs += [REVIEW + "fillet: " + n for n in FILLET_LOG.get(p.pn, [])]
            if p.detail is not None and not getattr(p, "_detailed", False):
                probs += [REVIEW + "fine detail not drawn yet (checked as its plain shape); the export draws and checks it"]
            if getattr(p, "smooth", False):
                sm = smooth[p.pn]
                probs += [REVIEW + "form: " + n for n in sm[:6]] + (
                    [REVIEW + f"form: {len(sm) - 6} more like these"] if len(sm) > 6 else [])
            if p.sf is not None and p.fea is None and (p.role or "").lower() == "structure":
                from .stress import available
                if available():
                    probs.append(REVIEW + "safety factor is from a hand calc only. Run stress.fea on the real shape "
                                 "(pockets, fillets and holes are where the hand calc has no term)")
            rev = [x[len(REVIEW):] for x in probs if x.startswith(REVIEW)]
            if any(x.startswith("GD&T: locates") for x in rev):        # one line for all of these, not one per part
                self.review.setdefault("GD&T", []).append(p.pn)
                rev = [x for x in rev if not x.startswith("GD&T: locates")]
            probs = [x for x in probs if not x.startswith(REVIEW)]
            if rev:
                self.review[p.pn] = rev
            if probs and (getattr(self, "change_asked", None) or {}).get("part") == p.pn:
                from .edit import already
                probs = already(self, p, probs)
            if probs:
                out[p.pn] = probs
        for pn, feats in getattr(self, "inherit", {}).items():
            if not any(x.pn == pn for x in self.parts):
                out.setdefault(pn, []).append("carried-over part from the prior design is missing")
                continue
            have = set(self.get(pn).keeps)
            miss = [f for f in feats if f not in have]
            if miss:
                out.setdefault(pn, []).append("carried-over features missing: " + ", ".join(miss))
        for name, msgs in self._system_checks().items():
            out.setdefault(name, []).extend(msgs)
        for key, items in (("STACKS", getattr(self, "stacks", [])), ("JOINTS", getattr(self, "joints", [])),
                           ("MESH", getattr(self, "meshes", []))):
            for c in items:
                if c.fails:
                    out.setdefault(key, []).extend(c.fails)
                if c.reviews:
                    self.review.setdefault(key, []).extend(c.reviews)
        tr = getattr(self, "traces", {})
        for fid, txt in getattr(self, "functions", {}).items():
            if fid not in tr:
                out.setdefault("FUNCTIONS", []).append(f"{fid} not traced to parts: {txt}")
            else:
                gone = [pn for pn in tr[fid][0] if not any(x.pn == pn for x in self.parts)]
                if gone:
                    out.setdefault("FUNCTIONS", []).append(f"{fid} traced to missing parts {gone}")
        # A function that is only a barrier (keeps something in or out, carries nothing) cannot be traced
        # only to primary structure. references/decisions.md
        BARRIER = ("seal", "shield", "exclude", "ingress", "contaminant", "debris", "dust", "splash",
                   "finger", "fairing", "closeout", "cover", "grease")
        LOAD = ("load", "react", "torque", "carry", "support", "mount", "locate", "bear", "drive")
        HEAVY = {"die_cast", "sand_cast", "sand_print", "perm_mold", "investment_cast", "forged",
                 "cnc_mill", "cnc", "cnc_lathe", "manual_mill"}
        METAL = {"MG", "AL", "ZN", "FE", "TI", "ST"}
        for fid, (pns, how) in tr.items():
            blob = (how + " " + getattr(self, "functions", {}).get(fid, "")).lower()
            if not any(w in blob for w in BARRIER) or any(w in blob for w in LOAD):
                continue
            made = [self.get(pn) for pn in pns if any(x.pn == pn for x in self.parts)]
            def heavy(p):
                proc = (p.process or "").split("+")[0].strip()
                role = (getattr(p, "role", "") or "").lower()
                return role != "closeout" and proc in HEAVY and p.mat in METAL and not getattr(p, "why", "")
            if made and all(heavy(p) for p in made):
                out.setdefault("ROLE", []).append(
                    f"{fid} is only a barrier but is traced to {', '.join(p.pn for p in made)}: "
                    "a barrier is its own closeout, on the lightest process that meets it. "
                    "Do not grow it out of the structure")
        cap = getattr(self, "mass_cap", None)
        if cap and cap[0]:
            mr = self.mass_report()
            pend = self.detail_pending()
            if self._over(cap) and pend:
                self.review.setdefault("MASS", []).append(
                    f"{REVIEW}mass {self._over(cap)} lb with {len(pend)} part(s) still plain is over the budget {cap[0]} lb "
                    f"({cap[1]}); plain bodies are the heavy side, and the export weighs the drawn parts against it")
            elif self._over(cap):
                out.setdefault("MASS", []).append(
                    f"mass {self._over(cap)} lb is over the budget {cap[0]} lb ({cap[1]}). "
                    "Delete what traces to no requirement before thinning a real load path")
        # The givens were questioned before any part (references/challenge.md). A lock is reported, not overridden.
        ch = getattr(self, "challenges", None)
        if not ch:
            out.setdefault("ASSUMPTIONS", []).append(
                "no challenge list: treat every given as a hypothesis (what it is for, what it costs, what hangs on "
                "it, what would beat it) before drawing parts, show the list to the user, and pass it as "
                "m.require(..., challenges=S.CHALLENGES). references/challenge.md")
        else:
            self.review = getattr(self, "review", {})
            for name, c in ch.items():
                c = c if isinstance(c, dict) else {}
                verdict = (c.get("verdict") or "").lower()
                if (c.get("owner") or "").lower() == "physics":
                    # A physical limit is the law: it needs its calculation, not a person, and it is not dropped.
                    miss = [k for k in ("given", "calc", "verdict") if not c.get(k)]
                    if verdict == "drop":
                        miss.append("verdict (a physical limit is not dropped; check its calc or its inputs instead)")
                    if c.get("calc") and not re.search(r"\d", str(c.get("calc"))):
                        miss.append("calc (the method with a number, not only a name)")
                    if miss or verdict not in ("keep", "challenge", "open"):
                        out.setdefault("ASSUMPTIONS", []).append(
                            f"physical limit '{name}' is incomplete ({', '.join(miss) or 'verdict'}): give the limit, "
                            "calc= (the method, the source, and a number), and keep, or challenge / open if the calc or its inputs are in doubt. "
                            "Its inputs (load case, safety factor) are requirements with a person's name")
                        continue
                    if verdict in ("challenge", "open"):
                        self.review.setdefault("ASSUMPTIONS", []).append(
                            f"{name}: the calc behind this physical limit is in doubt ({c.get('calc')}); check it before sizing")
                    continue
                miss = [k for k in ("given", "who", "owner", "cost", "alternative", "verdict") if not c.get(k)]
                if c.get("who") and c["who"].strip().lower() in ("team", "the team", "prototype", "the prototype",
                                                                 "plugin", "the plugin", "physics", "last pass", "unknown"):
                    miss.append("who (a person's name, not a group or a source; a physical limit uses owner='physics' and calc=)")
                if c.get("cost") and not re.search(r"\d", str(c.get("cost"))):
                    miss.append("cost (a number: mass, count, inches, money or time, not an adjective)")
                alt_num = re.search(r"\d", str(c.get("alternative") or "")) or re.search(r"\d", str(c.get("gain") or ""))
                if c.get("alternative") and not alt_num:
                    miss.append("alternative (the option that would beat it, with its own number)")
                if miss or verdict not in ("keep", "challenge", "drop", "open"):
                    out.setdefault("ASSUMPTIONS", []).append(
                        f"challenge '{name}' is incomplete ({', '.join(miss) or 'verdict'}): give the given, the person who owns it, its owner "
                        "(lock, inherited, assumed), what it costs, the best alternative with a number, "
                        "and keep / challenge / drop / open")
                elif verdict in ("challenge", "open"):
                    self.review.setdefault("ASSUMPTIONS", []).append(
                        f"{name}: {verdict}, waiting on the user ({c['alternative']}); the build follows the given until then")
        # Carried-over parts were made for their source design: each needs a challenge row (references/challenge.md).
        if ch is not None:
            covered = {str(v.get("inherit")) for v in (ch or {}).values() if isinstance(v, dict) and v.get("inherit")}
            for pn in getattr(self, "inherit", {}):
                if pn not in covered and pn not in (ch or {}):
                    out.setdefault("ASSUMPTIONS", []).append(
                        f"{pn} is carried over with no challenge row: what job did it do in the design it came from, "
                        "does that job exist here, and who asked to carry it? Add a CHALLENGES row with inherit=" + repr(pn))
        # Step 2. About 10% coming back is a sign, seen afterwards, that a cut passed the obvious and a
        # measured requirement broke. It is not a quota. A cut that stays cut is a success.
        dl = getattr(self, "deleted_log", None)
        if dl is not None:
            self.review = getattr(self, "review", {})
            if not dl:
                self.review.setdefault("DELETE", []).append(
                    "nothing recorded as cut or tried. Name each part or step you tried to remove and the number "
                    "that made it stay or go. Do not put a part back to satisfy this.")
            else:
                for name, v in dl.items():
                    v = v if isinstance(v, dict) else {}
                    if not re.search(r"\d", str(v.get("why") or "")):
                        out.setdefault("ASSUMPTIONS", []).append(
                            f"deleted '{name}' has no measured reason. Say what it cost, or which requirement no longer "
                            "needs it, with a number. Do not restore it so a ratio looks right.")
                    if v.get("added_back") and not re.search(r"\d", str(v.get("broke") or "")):
                        out.setdefault("ASSUMPTIONS", []).append(
                            f"'{name}' was added back with no measured failure. Name the requirement or calc that broke "
                            "when it was gone, with a number (broke=). A cut that stays cut is a success.")
        return out

    def deleted(self, name, why, added_back=False, broke=""):
        """Step 2: a part, feature or process step that was cut. added_back is only for a cut that a measured
        requirement forced back; broke names that requirement and its number."""
        self.deleted_log = getattr(self, "deleted_log", {})
        self.deleted_log[name] = dict(why=why, added_back=added_back, broke=broke)

    def added_back(self, name, why, broke):
        """A cut that had to return because a measured requirement failed without it. broke is that requirement
        and its number. Do not call this to make a ratio look right."""
        self.deleted(name, why, True, broke)

    def stack(self, s):
        """A tolerance stack-up (stackup.stack). Fails go to the gate, reviews to the report, and its allocated
        tolerances to the drawings of the parts it names."""
        self.stacks = getattr(self, "stacks", []) + [s]
        return s

    def joint(self, c):
        """A bolted joint or bearing check (joints.bolt_joint / joints.bearing_life)."""
        self.joints = getattr(self, "joints", []) + [c]
        return c

    def mass_budget(self, lb, source=""):
        """Module mass cap from SPEC LIMITS. Over budget fails the gate. A blank budget does not."""
        self.mass_cap = (lb, source)

    def require(self, inherit=None, functions=None, challenges=None, deleted=None):
        """From the SPEC: inherit = {pn: [feature names]} (INHERIT): each part must exist and list each feature
        in Part.keeps. functions = {fid: text} (FUNCTIONS): each must be traced with m.trace(...). A carried-over
        feature and the mechanism's real job fail the build if they disappear."""
        self.inherit = dict(inherit or {})
        self.functions = dict(functions or {})
        if challenges is not None:
            self.challenges = dict(challenges)   # SPEC CHALLENGES (references/challenge.md)
        if deleted is not None:
            self.deleted_log = dict(deleted)     # SPEC DELETED (step 2)

    def change(self, c, here="."):
        """What this revision may change in one accepted part, from the SPEC's CHANGE (edit.py): the part it starts from, the zones where
        material may go or come, and where the skin may be broken. Everything else has to be as it was, or the gate fails."""
        from .buildcache import _Tracked
        plain = lambda x: plain(object.__getattribute__(x, "_obj")) if isinstance(x, _Tracked) else {k: plain(v) for k, v in x.items()} if isinstance(x, dict) else x
        self.change_asked, self.change_here, self._change = plain(c), here, None

    def change_result(self):
        """The comparison with the accepted part, made once for each part, contract and accepted file (edit.compare)."""
        from . import edit
        k = edit.contract_key(self, self.change_asked, self.change_here)
        if not self._change or self._change[0] != k:
            self._change = (k, edit.run_change(self, self.change_asked, self.change_here))
        return self._change[1]

    def trace(self, fid, pns, how):
        """Say which parts deliver a SPEC function and how, in plain words. Printed in the report."""
        self.traces = getattr(self, "traces", {}); self.traces[fid] = (list(pns), how)

    # ---------------- system checks: service paths, frame interfaces, open space, intake locks ----------------
    def removal(self, name, moving, path, remove=(), why=""):
        """A service step that must work: parts in 'moving' come off along 'path' (list of (dx, dy, dz) legs, in) after
        the parts in 'remove' (screws, a cap) are taken out, without passing through anything else. The path comes
        from the project, not from the plugin. Checked in steps of 0.05 in."""
        self.removals = getattr(self, "removals", []) + [(name, list(moving), list(path), list(remove), why)]

    def motion(self, name, moving, path, why=""):
        """A mechanism's travel that must be clear end to end (shift rack and yoke LOW -> HIGH, a lever's swing as
        straight legs): the same sweep as removal(), nothing removed first."""
        self.removal("motion: " + name, moving, path, (), why)

    def reference(self, pn, ref_shape, min_ratio=0.8, why=""):
        """Compare a redesigned load-path part with the reference design's part. Lighter is not a failure:
        unused mass in the reference does not get copied back. Lighter with no sf= is a review (size the load).
        Heavier than the reference is a review (extra mass needs a new requirement). ref_shape in the global frame."""
        self.refs = getattr(self, "refs", []) + [(pn, ref_shape, min_ratio, why)]

    def interface(self, name, body, holes, min_edge=0.08, ref=""):
        """A fixed interface copied from the reference design (frame rails, mounting pattern): every hole must exist
        in 'body' with at least min_edge of material around it. holes = [(x, y, z, dia, (ax, ay, az))].
        List ALL of them from the reference geometry (both frame rails), never from memory."""
        self.interfaces = getattr(self, "interfaces", []) + [(name, body, list(holes), min_edge, ref)]

    def keep_open(self, name, box, why=""):
        """Space left free for the team (mounting, wiring, a neighbour module): no part may enter box
        ((x0, x1), (y0, y1), (z0, z1))."""
        self.open_zones = getattr(self, "open_zones", []) + [(name, box, why)]

    def lock(self, name, actual, wanted, tol=1e-3, src=""):
        """An intake answer that the build must match. A mismatch fails the gate: never swap in another size
        because a number was missing; ask instead."""
        self.locks = getattr(self, "locks", []) + [(name, actual, wanted, tol, src)]

    def _others(self, skip):
        return [p for p in self.parts if p.pn not in skip and not p.internal and p.mat != "SC"]

    def _system_checks(self):
        from build123d import Pos, Box, Cylinder, Axis, Vector
        from .checkrun import own
        out = {}
        have = {p.pn for p in self.parts}
        for name, moving, path, remove, why in getattr(self, "removals", []):
            # a step can only be shown to work if everything it moves is there to be moved
            gone = [pn for pn in moving if pn not in have]
            if gone or not moving:
                out.setdefault("SERVICE", []).append(
                    f"{name}: " + (f"moves {', '.join(gone)}, which " + ("is" if len(gone) == 1 else "are") + " not in the design"
                                   if gone else "names no part to move") + ", so this step is not shown to work")
        sweeps = self._sweep_units()
        got = self._solve([u for _, us in sweeps for u in us])
        for (name, moving, path, remove, why), us in sweeps:
            # the first obstacle met along the path, and at one step the first in part order: what one long sweep finds
            hit = min(((got[u["key"]][0], n, self.parts[u["o"]].pn, tuple(got[u["key"]][1]))
                       for n, u in enumerate(us) if got[u["key"]]), default=None)
            hit = hit[2:] if hit else None
            if hit:
                out.setdefault("SERVICE", []).append(
                    f"{name}: {', '.join(moving)} hit {hit[0]} after moving ({hit[1][0]:.2f}, {hit[1][1]:.2f}, "
                    f"{hit[1][2]:.2f}) {('- ' + why) if why else ''}")
            self.removal_ok = getattr(self, "removal_ok", {}); self.removal_ok[name] = \
                not hit and bool(moving) and all(pn in have for pn in moving)
        if getattr(self, "change_asked", None):
            d = self.change_result()
            if d["problems"]:
                out.setdefault("CHANGE", []).extend(d["problems"])
            self.review = getattr(self, "review", {}); self.review["CHANGE"] = [x for x in d["notes"] if x.startswith("PRINT")] or ["compared with the accepted part"]
        for name, body, holes, me, ref in getattr(self, "interfaces", []):
            if not any(p.pn == body for p in self.parts):
                out.setdefault("INTERFACE", []).append(f"{name}: body {body} missing"); continue
            b = self.get(body).shape
            for (x, y, z, d, ax) in holes:
                a = Vector(*ax).normalized(); c = Vector(x, y, z)
                ring_ok = True
                if b.is_inside(c):
                    out.setdefault("INTERFACE", []).append(f"{name}: no hole at ({x:.2f}, {y:.2f}) in {body}"); continue
                u = a.cross(Vector(1, 0, 0)) if abs(a.X) < 0.9 else a.cross(Vector(0, 1, 0)); u = u.normalized()
                v = a.cross(u)
                # material must surround the hole somewhere along its axis (the ear exists, not just a gap in the air)
                found = False
                for dz in [i * 0.02 for i in range(-15, 16)]:
                    cc = c + a * dz
                    pts = [cc + (u * math.cos(t) + v * math.sin(t)) * (d / 2 + me * 0.5)
                           for t in [i * math.pi / 4 for i in range(8)]]
                    if all(b.is_inside(p) for p in pts) and not b.is_inside(cc):
                        found = True; break
                if not found:
                    out.setdefault("INTERFACE", []).append(
                        f"{name}: hole at ({x:.2f}, {y:.2f}, {z:.2f}) has no ear / boss of {me} around it in {body}"
                        + (f" (ref: {ref})" if ref else ""))
        for name, box, why in getattr(self, "open_zones", []):
            (x0, x1), (y0, y1), (z0, z1) = box
            zb = Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)
            for p in self._others(set()):
                b = _bounds.box(p.shape)
                if b[0] > x1 or b[3] < x0 or b[1] > y1 or b[4] < y0 or b[2] > z1 or b[5] < z0:
                    continue
                ov = own(p.shape) & zb
                if ov and sum(s.volume for s in ov.solids()) > 1e-4:
                    out.setdefault("OPEN SPACE", []).append(f"{name}: {p.pn} enters space kept open ({why})")
        for pn, rs, ratio, why in getattr(self, "refs", []):
            if any(p.pn == pn for p in self.parts):
                part = self.get(pn)
                r = part.shape.volume / max(rs.volume, 1e-9)
                self.review = getattr(self, "review", {})
                # Volume is not a strength check. Lighter is the point, unless nobody sized the load.
                if r < ratio and getattr(part, "sf", None) is None:
                    self.review.setdefault(pn, []).append(
                        f"{r:.0%} of the reference volume ({why}), and no sf=: size the load cases. "
                        "Do not put the reference part's unused mass back")
                elif r > 1.3:
                    self.review.setdefault(pn, []).append(
                        f"{r:.0%} of the reference volume ({why}): heavier than the part it replaces. "
                        "Extra mass needs a requirement the reference did not have; otherwise delete it")
        for name, actual, wanted, tol, src in getattr(self, "locks", []):
            if abs(actual - wanted) > tol:
                out.setdefault("INTAKE", []).append(f"{name} is {actual} but the intake says {wanted} ({src})")
        return out

    def get(self, pn):
        return next(p for p in self.parts if p.pn == pn)

    # ---------------- mass properties ----------------
    def _over(self, cap):
        """The mass as text if it is over the cap, else "". Compared before rounding; a cap set to exactly what the parts weigh
        is met, whatever the last binary digit says."""
        m, c = math.fsum(_fp.volume(p.shape) * MATERIALS[p.mat][1] * p.qty for p in self.parts), float(cap[0])
        if m <= c * (1 + 1e-9):
            return ""
        return f"{m:.4f}" if round(m, 4) > c else f"{m:.10g}"

    def mass_report(self):
        rows, M, mx, my, mz = [], 0.0, 0.0, 0.0, 0.0
        for p in self.parts:
            rho = MATERIALS[p.mat][1]
            v = _fp.volume(p.shape)
            m = v * rho * p.qty
            c = _fp.center_of_mass(p.shape)
            rows.append(dict(pn=p.pn, name=p.full_name, vol_in3=round(v, 5), mass_lb=round(m, 4)))
            M += m; mx += m * c.X; my += m * c.Y; mz += m * c.Z
        bb = Compound([p.shape for p in self.parts if p.mat != "SC"]).bounding_box()
        cg = (mx / M, my / M, mz / M) if M else (0, 0, 0)
        return dict(parts=rows, mass_lb=round(M, 4), cg=[round(v, 4) for v in cg],
                    bbox=dict(x=[round(bb.min.X, 4), round(bb.max.X, 4)], y=[round(bb.min.Y, 4), round(bb.max.Y, 4)],
                              z=[round(bb.min.Z, 4), round(bb.max.Z, 4)]))

    # ---------------- clearance check ----------------
    def check(self, rule=CLEARANCE_MOVING, touch=1e-4, mode=None):
        """Every pair in different motion groups must clear 'rule' (or its designed gap in self.rules),
        at nominal AND worst case (gap minus both parts' surface tolerances). Pairs in the same group may
        touch but must not overlap, unless one lists the other in allow. Gear teeth, once drawn, must not overlap whatever allow
        says (_allowed). Returns a list of problems.
        mode: "full" (what you get unless check_changed is asking) measures with the kernel or proves it needn't, and is the only one a release rests
        on; "screen" is the working check's quick look."""
        P = self.parts
        units = self._pair_units(rule, touch, mode)
        got = self._solve(units)
        out = []
        for u in units:
            how, res = got[u["key"]]
            if res:
                out.append(dict(a=P[u["i"]].full_name, b=P[u["j"]].full_name, **res))
        return out + self._allowed()[0]

    # ---------------- the work, cut into units that can run side by side (checkrun.py) ----------------
    def _how(self, mode=None):
        """(mode in force, key text for results measured that way, key text of the full measurement)"""
        from . import nearby, settings
        mode = mode or getattr(self, "_mode", "full")
        if mode not in ("full", "screen"):
            raise ValueError(f"check mode {mode!r}: full or screen")
        full = "full:" + settings.key(False)
        if mode == "full" or not nearby.enabled() or not getattr(self, "rough_first", True):
            return "full", full, full
        return "screen", "screen:" + settings.key(True), full

    def _pair_units(self, rule=CLEARANCE_MOVING, touch=1e-4, mode=None):
        """Every pair of parts that could break a rule, in report order. Pairs that can't report (allowed, one bought
        kit, a space claim in its own group) or whose boxes are too far apart to matter are left out here."""
        P = self.parts
        mode, how, full = self._how(mode)
        boxes = [_bounds.box(p.shape) for p in P]      # sure to hold the part, unlike the kernel's tight box
        keys = [_part_key(p, _PAIR_FIELDS) for p in P]
        stats = self._stats = getattr(self, "_stats", {}); stats["pairs_far"] = 0
        for k in ("pairs_measured", "pairs_reused", "pairs_rough"):
            stats.setdefault(k, 0)
        units = []
        for i in range(len(P)):
            for j in range(i + 1, len(P)):
                a, b = P[i], P[j]
                if "SC" in (a.mat, b.mat) and a.group == b.group:
                    continue
                if a.internal or b.internal or (a.kit and a.kit == b.kit):
                    continue
                if b.pn in a.allow or a.pn in b.allow:      # allowed to touch or overlap: measured on its own, in _allowed
                    continue
                need = self.rules.get((a.pn, b.pn), self.rules.get((b.pn, a.pn), rule))
                moving = a.group != b.group
                ba, bb = boxes[i], boxes[j]
                sep = max(ba[0] - bb[3], bb[0] - ba[3], ba[1] - bb[4], bb[1] - ba[4], ba[2] - bb[5], bb[2] - ba[5])
                # boxes too far apart to matter, at nominal or at worst case (both parts' tolerances): exact and cheap
                if sep > (need + a.surface_tol + b.surface_tol if moving else touch) + 0.01:
                    stats["pairs_far"] += 1
                    continue
                k = "|pair|" + "|".join(sorted((keys[i], keys[j]))) + f"|{need}|{touch}"
                units.append(dict(kind="pair", label=f"pair {a.pn} / {b.pn}", i=i, j=j, need=need, moving=moving, touch=touch,
                                  screen=mode == "screen", key=how + k, full=full + k))
        return units

    def _allowed_units(self):
        """The pairs an allow list takes out of the clearance check. What they share is still measured, on the real shapes: nothing else
        would notice teeth drawn through each other, or a part put in the wrong place inside one it may touch."""
        P, full = self.parts, self._how("full")[1]
        pend = set(self.detail_pending())
        boxes = [_bounds.box(p.shape) for p in P]
        out = []
        for i in range(len(P)):
            for j in range(i + 1, len(P)):
                a, b = P[i], P[j]
                if not (b.pn in a.allow or a.pn in b.allow) or a.internal or b.internal or (a.kit and a.kit == b.kit):
                    continue
                if ("SC" in (a.mat, b.mat) and a.group == b.group) or a.pn in pend or b.pn in pend:
                    continue                                # a stand-in says nothing about the overlap: the export draws the detail first
                if any(boxes[i][k] > boxes[j][k + 3] or boxes[j][k] > boxes[i][k + 3] for k in range(3)):
                    continue
                k = "|allowed|" + "|".join(sorted((_part_key(a, _PAIR_FIELDS), _part_key(b, _PAIR_FIELDS))))
                out.append(dict(kind="allowed", label=f"allowed pair {a.pn} / {b.pn}", i=i, j=j, key=full + k))
        return out

    def _allowed(self):
        """(problems, review lines) for the allowed pairs. Drawn gear teeth that overlap are a problem: a mesh runs with a gap, and the STEP is
        what gets cut. A press fit, a thread or a stand-in overlaps by design, so any other pair is listed with how much, for a person to read."""
        import re
        gear = lambda p: re.search(r"gear|pinion|rack|worm|bevel|crown|idler", p.name.lower()) and not re.search(r"bearing|race", p.name.lower())      # noqa: E731
        P, bad, seen, plain = self.parts, [], [], []
        units = self._allowed_units()
        got = self._solve(units)
        for u in units:
            a, b, v = P[u["i"]], P[u["j"]], got[u["key"]]
            c = next((c for x, y, c in getattr(self, "mesh_pairs", []) if {x, y} == {a.pn, b.pn}), None)
            if v <= 1e-6:
                continue
            if c is not None or (a.group != b.group and gear(a) and gear(b)):
                # teeth are there to judge when each gear has a face or more for every one of them; a tip-circle disk has a handful
                need = c.teeth if c is not None else (12, 12)
                fa, fb = (len(p.shape.faces()) for p in (a, b))
                if min(fa, fb) >= min(need) and max(fa, fb) >= max(need):
                    # two flanks in true contact share slivers of rounding: under about 0.0004 of depth at 20 DP is no overlap
                    if v > max(1e-6, c.sliver if c is not None else 5e-6):
                        bad.append(dict(a=a.full_name, b=b.full_name, kind="overlap", vol_in3=round(v, 6),
                                        why="the drawn teeth run into each other: check the phase (mesh_phase), the center distance, the tooth "
                                            "thinning and, on a small pinion, undercut"))
                    continue
                plain.append(f"{a.pn} / {b.pn}")
                continue
            part = v / max(min(_fp.volume(a.shape), _fp.volume(b.shape)), 1e-12)
            seen.append(f"{a.pn} / {b.pn} {v:.2g} in^3 ({part:.0%} of the smaller" + (", and they move against each other" if a.group != b.group else "") + ")")
        lines = []
        if plain:
            lines.append("a gear here is a plain disk, so whether the teeth clear each other was not measured: " + ", ".join(plain))
        if seen:
            lines.append("these overlap in the model and are allowed to; each should be a press fit, a thread or a stand-in you meant: " + "; ".join(seen))
        return bad, lines

    def _part_units(self):
        from .hardware import VENDOR_VOL
        rules = self._how("full")[1]                   # part quality is measured one way only
        ok = getattr(self, "quality_ok", {})
        units = []
        for i, p in enumerate(self.parts):
            if p.internal or p.pn in ok:
                continue
            k = _part_key(p)
            f = (p.src or "")[len("vendor STEP"):].strip() if (p.src or "").startswith("vendor STEP") else ""
            v = VENDOR_VOL.get(f.split()[0].split("/")[-1]) if f else None      # the volume as supplied is an input too
            units.append(dict(kind="part", label=f"quality {p.pn}", i=i, key=f"{rules}|part|{k}" + (f"|{v!r}" if v is not None else "")))
            if getattr(p, "smooth", False):
                units.append(dict(kind="smooth", label=f"smoothness {p.pn}", i=i, g2=p.smooth == "g2", key=f"{rules}|smooth|{k}|{p.smooth}"))
        return units

    def _sweep_units(self):
        """[(service step, [one unit per obstacle it could reach])]. The step's answer is the earliest hit of them all."""
        ix = {p.pn: i for i, p in enumerate(self.parts)}
        mode, how, full = self._how()
        pend = set(self.detail_pending())
        out = []
        for r in getattr(self, "removals", []):
            name, moving, path, remove, why = r
            mvi = [ix[pn] for pn in moving if pn in ix]
            mvp = [self.parts[i] for i in mvi]
            if not mvp:
                out.append((r, []))
                continue
            bs = [_bounds.box(p.shape) for p in mvp]
            # the swept box: everything the moving parts pass through. An obstacle outside it can't be hit.
            lo, hi = [min(b[i] for b in bs) for i in range(3)], [max(b[i + 3] for b in bs) for i in range(3)]
            at = [0.0, 0.0, 0.0]
            slo, shi = list(lo), list(hi)
            for leg in path:
                at = [at[i] + leg[i] for i in range(3)]
                slo = [min(slo[i], lo[i] + at[i]) for i in range(3)]; shi = [max(shi[i], hi[i] + at[i]) for i in range(3)]
            mk = hashlib.sha1((repr([tuple(map(float, x)) for x in path]) + "|".join(
                f"{p.pn}={_fp.exact(p.shape)}" for p in mvp)).encode()).hexdigest()[:20]
            us = []
            for o in self._others(set(moving) | set(remove)):
                bo = _bounds.box(o.shape)
                if any(bo[i] > shi[i] or bo[i + 3] < slo[i] for i in range(3)):
                    continue
                # a plain body can't show how its teeth (or threads) slide through a mate it is allowed to touch: while
                # either side's detail is pending that pair waits for the export, where the drawn detail is swept for real
                if any((o.pn in mp.allow or mp.pn in o.allow) and (o.pn in pend or mp.pn in pend) for mp in mvp):
                    continue
                k = f"|sweep|{mk}|{_fp.exact(o.shape)}"
                us.append(dict(kind="sweep", label=f"sweep {name} / {o.pn}", moving=mvi, o=ix[o.pn], path=[tuple(x) for x in path],
                               screen=mode == "screen", key=how + k, full=full + k))
            out.append((r, us))
        return out

    def _solve(self, units):
        """{key: result} for these units: from this run if it has them, from the last run's record when check_changed
        allows that, and measured now otherwise."""
        from . import checkrun
        cache, ready = getattr(self, "_cache", None), getattr(self, "_ready", None)
        ready = {} if ready is None else ready
        st = self._stats = getattr(self, "_stats", {})
        got, todo = {}, {}
        for u in units:
            k = u["key"]
            if k in ready:
                got[k] = ready[k]
            elif cache is not None and (k in cache["old"] or u.get("full") in cache["old"]):
                # a working check may use what a full check measured; a full check never uses what a screen said
                if k not in cache["old"]:
                    cache["new"][u["full"]] = cache["old"][u["full"]]
                got[k] = ready[k] = cache["old"].get(k, cache["old"].get(u.get("full")))
                n = {"pair": "pairs_reused", "part": "parts_reused", "sweep": "sweeps_reused"}.get(u["kind"])
                if n:
                    st[n] = st.get(n, 0) + 1
            else:
                todo.setdefault(k, u)
        t0 = time.time()
        res = checkrun.run(list(todo.values()), self.parts + getattr(self, "_stand_ins", []), getattr(self, "workers", None), log=lambda m: print("check:", m, flush=True))
        for u, (r, sec, who, tm) in zip(todo.values(), res):
            got[u["key"]] = ready[u["key"]] = r
            n = {"pair": "pairs_rough" if u["kind"] == "pair" and r[0] == "rough" else "pairs_measured", "part": "parts_checked",
                 "sweep": "sweeps_measured"}.get(u["kind"])
            if n:
                st[n] = st.get(n, 0) + 1
            self._timing = getattr(self, "_timing", [])
            self._timing.append(dict(what=u["label"], kind=u["kind"], seconds=sec, worker=who, parts=tm))
        if todo:
            self._runs = getattr(self, "_runs", [])
            self._runs.append(dict(units=len(todo), wall=time.time() - t0, busy=sum(r[1] for r in res), workers=len({r[2] for r in res})))
        if cache is not None:
            for u in units:
                if u["kind"] != "step" and u.get("full") not in cache["new"]:
                    cache["new"][u["key"]] = got[u["key"]]
        return got

    def _measure_all(self, rule=CLEARANCE_MOVING, more=()):
        """Run every pair, part and sweep in one go, so the workers stay busy to the end; check() and quality() then
        read the answers. The answers live in self._ready for this one check only. more: further units for the same run."""
        self._ready = {}
        return self._solve(self._pair_units(rule) + self._allowed_units() + self._part_units() + [u for _, us in self._sweep_units() for u in us] + list(more))

    @contextmanager
    def _steady(self, what):
        """One pass over the design as it is now. Every part is fingerprinted fresh on the way in, and again on the way out: a
        part that something edited meanwhile, through any handle, would leave a report about two different designs, so that stops it."""
        with _fp.hold():
            self._was = [(p, _fp.exact(p.shape), _fp.exact(p.simple) if p.simple is not None else "") for p in self.parts]
            yield
        self._still(what)

    def _still(self, what):
        from .checkrun import CheckIncomplete
        moved = [p.pn for p, a, b in self._was if _fp.brep_digest(p.shape) != a or (_fp.brep_digest(p.simple) if p.simple is not None else "") != b]
        if moved or len(self._was) != len(self.parts):
            raise CheckIncomplete(f"{what}: {', '.join(moved) or 'the parts list'} changed while the check was running, so it has no "
                                  "verdict. Nothing was passed.")

    def _write_depends(self, root):
        """DEPENDS.md: each SPEC entry and the parts built from it (from the part cache's record of what each part
        function read). Change one entry and these are the parts that rebuild and get a new STEP."""
        by = {}
        for p in self.parts:
            for path in getattr(p, "rests_on", {}):
                by.setdefault(path.rstrip("?"), set()).add(p.pn)
        if not by:
            return
        untracked = [p.pn for p in self.parts if not getattr(p, "built_by", "")]
        L = [f"# {self.name}: what each SPEC entry drives", "",
             "From the last build of each cached part function (a part reads more only if its code changes).", ""]
        L += [f"- {k}: {', '.join(sorted(v))}" for k, v in sorted(by.items())]
        if untracked:
            L += ["", "Built outside the part cache (rebuilt every run, dependencies not recorded): " + ", ".join(untracked)]
        open(os.path.join(root, "DEPENDS.md"), "w").write("\n".join(L) + "\n")

    # ---------------- fine detail, drawn when it is needed ----------------
    def detail_pending(self):
        return [p.pn for p in self.parts if p.detail is not None and not getattr(p, "_detailed", False)]

    def realize(self, only=None):
        """Draw the fine detail of every part that has some still pending (or of the part numbers in only). The
        export does this for all parts before its full check; call it yourself before a check that needs the real
        form of a part, such as a close-up look, a stress run or a fit of mating teeth. Returns the part numbers drawn."""
        import inspect, time as _t
        done = []
        for p in self.parts:
            if p.detail is None or getattr(p, "_detailed", False) or (only and p.pn not in only):
                continue
            t0 = _t.time()
            try:                              # lambda k=k: ... only carries its own value: it doesn't ask for the plain shape
                q = [x for x in inspect.signature(p.detail).parameters.values() if x.kind in (x.POSITIONAL_ONLY, x.POSITIONAL_OR_KEYWORD, x.VAR_POSITIONAL)]
                takes = bool(q) and (q[0].kind == q[0].VAR_POSITIONAL or q[0].default is q[0].empty or q[0].default is None)
            except (TypeError, ValueError):
                takes = True
            s = p.detail(p._plain) if takes else p.detail()
            sols = s.solids()
            if len(sols) != 1 or not sols[0].is_valid:
                raise ValueError(f"{p.pn} {p.name}: its detail must give one valid solid (got {len(sols)})")
            p.shape = sols[0]
            p.shape.label = p.full_name
            p._detailed = True
            self._detail_seconds = getattr(self, "_detail_seconds", 0.0) + (_t.time() - t0)
            done.append(p.pn)
        return done

    # ---------------- while iterating: recheck only what changed ----------------
    def check_changed(self, cache_path=None, rule=CLEARANCE_MOVING, detail=False):
        """The same clearance, quality and service checks as export, but reusing every result whose inputs did not
        change since the last run (the cache holds each pair, part and service sweep with a fingerprint of its
        inputs). A pair is measured again when either part changed; a part's quality when anything about it changed;
        a sweep when a moving part or anything inside its swept box changed. So a changed part is checked against
        every neighbour it can reach, and nothing unchanged is measured twice. A change to the library, to a rule table or
        limit in memory, or to the way of measuring makes the saved results that rest on it unusable. Returns (problems, quality, stats).
        This is a working check, and what it says is advice: it looks for near faces with a mesh (nearby.py), while export() always
        measures the solids themselves, from scratch, whatever this said. AIGINEER_FULL_DISTANCE=1 makes this an audit: whole solids,
        nothing reused. Parts with fine detail pending are checked as their
        plain shapes unless detail=True; the report says which, and the export draws and checks them all."""
        import time as _t
        if detail:
            self.realize()
        path = cache_path or os.path.join(".aigineer_cache", _safe(self.name) + ".json")
        from . import nearby
        audit = not nearby.enabled()
        old = {}
        if os.path.exists(path) and not audit:
            try:
                d = json.load(open(path))
                if d.get("lib") == _lib_version() and d.get("rule") == rule:
                    old = d.get("entries", {})
            except Exception:
                old = {}
        self._cache = dict(old=old, new={})
        self._stats = dict(parts_checked=0, parts_reused=0)
        self._timing, self._runs = [], []
        t0 = _t.time()
        self._mode = "screen"
        try:
            with self._steady("check"):
                how = self._how()[0]
                self._measure_all(rule)
                chk = self.check(rule)
                qual = self.quality()
        finally:
            cache, self._cache = self._cache, None
            self._ready, self._mode = None, "full"
        stats = dict(self._stats, seconds=round(_t.time() - t0, 1), cache_entries=len(cache["new"]), measured=how,
                     mode="changed only" if old else "audit: everything, nothing reused" if audit else "full (no usable cache yet)")
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        _put_json(path, dict(lib=_lib_version(), rule=rule, entries=cache["new"]))
        self.last_check_mode = stats["mode"]
        pend = self.detail_pending()
        stats["detail_pending"] = pend
        print(f"check ({stats['mode']}): {stats.get('pairs_measured', 0)} pairs measured, "
              f"{stats.get('pairs_reused', 0)} reused; {stats['parts_checked']} parts checked, "
              f"{stats['parts_reused']} reused; {stats['seconds']} s."
              + (f" {len(pend)} part(s) checked plain, fine detail not drawn yet: {', '.join(pend)}." if pend else "")
              + (" Near faces were found with a mesh: advice, not a release verdict." if how == "screen" else "")
              + " The full check runs at export, on whole solids with all detail drawn.", flush=True)
        return chk, qual, stats

    # ---------------- at the package stage: the hard checks on plain shapes ----------------
    def package_check(self, rule=CLEARANCE_MOVING):
        """Run the checks that decide whether the arrangement can work, before any detail goes in: clearance between
        motion groups, every service and motion sweep, open space, frame interfaces, intake locks, mass budget and
        every declared gear mesh (center distance, face overlap, tooth bending and contact). Each part stands in as
        its plain body (Part.simple, else its shape): give a part an envelope that is at least as big as the real one
        will be (motor envelopes, gear tip disks, swept volumes), or a clash found later in detail was hiding here.
        Part quality and DFM wait for real parts. Returns {name: [problems]}."""
        saved = [(p, p.shape) for p in self.parts]
        out = {}
        try:
            for p in self.parts:
                if p.simple is not None:
                    if not p.simple.solids():
                        raise ValueError(f"{p.pn}: empty simple shape")
                    p.shape = p.simple
            for c in self.check(rule, mode="full"):
                out.setdefault("CLEARANCE", []).append(
                    f"{c['a']} vs {c['b']}: {c['kind']}" + (f" {c.get('nominal')} (need {c.get('need')})"
                                                             if c["kind"] == "clearance" else f" {c.get('vol_in3')} in^3"))
            for k, v in self._system_checks().items():
                out.setdefault(k, []).extend(v)
            cap = getattr(self, "mass_cap", None)
            if cap and cap[0] and self._over(cap):
                out.setdefault("MASS", []).append(f"plain-body mass {self._over(cap)} lb is over the {cap[0]} lb budget")
        finally:
            for p, sh in saved:
                p.shape = sh
        for m in getattr(self, "meshes", []):
            if m.fails:
                out.setdefault("MESH", []).extend(m.fails)
            if m.reviews:
                out.setdefault("MESH (review)", []).extend(m.reviews)
        self.package_result = out
        return out

    def mesh(self, c, pns=()):
        """A gear mesh check (gearcheck.mesh). Runs in package_check and in the full gate. pns: the two gears' part
        numbers; their teeth run inside each other's tip circle by design, so the pair is allowed in the clearance
        check. The mesh check judges the layout, and once the teeth are drawn the gate measures that they don't overlap."""
        self.meshes = getattr(self, "meshes", []) + [c]
        if len(pns) == 2 and all(any(p.pn == x for p in self.parts) for x in pns):
            a, b = self.get(pns[0]), self.get(pns[1])
            a.allow = tuple(a.allow) + (b.pn,); b.allow = tuple(b.allow) + (a.pn,)
            self.mesh_pairs = getattr(self, "mesh_pairs", []) + [(a.pn, b.pn, c)]
        return c

    # ---------------- export ----------------
    def export(self, out_dir, simple=False, previews=True):
        """Writes, under out_dir/<module>/:
        parts/<pn>_<name>_<MAT>.step  one file per part (Onshape: import each, or the assembly file)
        <module>_full.step            every part as a named body (Onshape keeps the names)
        <module>_simple.step          simplified bodies (gear/pulley disks) for layout and fast loading
        BOM.csv, check.json, report.md, DRAWINGS.md (datums/fits per part), manifest.json (geometry hash per part: what changed since last drop)
        flat/<pn>_<name>.dxf and .png  bent sheet parts: the unfolded blank (from the solid, not trusted from anywhere)
        STEP files carry true size: model numbers are inches, export converts (file unit mm).
        All of it is built and checked beside the last release and takes its place at the end (release.py): an export that
        stops, or a STEP file that doesn't read back as its part, leaves the last release as it was. Problems found by the
        checks don't stop an export: they are in check.json and report.md, as always. One kind does: a CHANGE that isn't kept to, or
        couldn't be compared, is a change nobody agreed to, and it never takes an accepted release's place (edit.py)."""
        if os.environ.get("AIGINEER_STAGE"):          # a preview or a check of one edit: it never touches the release
            from . import edit
            return edit.stop_short(self, os.environ["AIGINEER_STAGE"], out_dir)
        final = os.path.join(out_dir, self.name)
        if not self.parts:
            raise ValueError(f"{self.name}: no parts to export")
        from . import perf, release
        identities = {}
        for part in self.parts:
            keys = [('manifest', part.full_name),
                    ('STEP', _safe(f"{part.pn}_{part.name}_{part.mat}").casefold())]
            if "sheet_metal" in (part.process or ""):
                keys.append(('blank', _safe(f"{part.pn}_{part.name}").casefold()))
            for key in keys:
                if key in identities:
                    raise release.ReleaseError(f"identity collision in {key[0]} between {identities[key]} and {part.pn}")
                identities[key] = part.pn
        perf.CLOCK.clear()
        os.makedirs(out_dir, exist_ok=True)
        root = release.stage(final)               # everything goes here first; the release before this one stays as it is
        self.outside = release.outside_edits(final)   # a STEP somebody changed by hand since: kept beside the release, and said
        self.since = {}
        try:
            with perf.timed("draw fine detail"):
                self.realize()                    # every export carries the real detail, and its full check sees it
            from . import edit
            edit.before_publish(self, out_dir)
            if getattr(self, "change_asked", None):   # first, because the full check can be long
                bad = edit.contract(self, out_dir)[1]
                if bad:
                    raise release.ReleaseError("not published, the last release stands: " + "; ".join(bad[:4]) + (f"; and {len(bad) - 4} more" if len(bad) > 4 else "")
                                               + ". Look at it with AIGINEER_STAGE=preview")
            with self._steady("export"):
                mr, chk, qual, changed = self._export_to(root, final, simple, previews)
            with perf.timed("verify and publish"):
                release.publish(root, final)
            for w in self.outside:
                print("OUTSIDE EDIT:", w)
            if edit.PATCHING:
                edit.PATCHING["done"] = True
            print("Since the last release, " + edit.since_text(self.since))
            print("The full check: " + edit.flags_text(self.flags))
        finally:
            shutil.rmtree(root, ignore_errors=True)
        self.last_check_mode, self.last_quality = "full", qual
        return final, mr, chk, changed

    def _export_to(self, root, final, simple, previews):
        from . import edit, perf, release
        ts = "2000-01-01T00:00:00"
        manifest, prior, files = {}, {}, []
        self._steps_written, self._stand_ins = 0, []
        try:
            prior = json.load(open(os.path.join(final, "manifest.json")))
        except (OSError, ValueError):
            pass
        old = prior.get("parts", {})
        same = {v["file"]: v["sha1"] for v in old.values()} if prior.get("lib") == _lib_version() else {}
        for n, p in enumerate(self.parts):
            rel = "parts/" + _safe(f"{p.pn}_{p.name}_{p.mat}") + ".step"
            path = os.path.join(root, rel)
            with perf.timed("fingerprint parts"):
                h = _geom_hash(p.shape)
            # an unchanged part keeps its file if that still has the bytes it was released with, and is read back like the rest
            keep = release.unchanged(final, prior, rel) if same.get(rel) == h else None
            if keep:
                shutil.copyfile(keep, path)
            else:
                with perf.timed("write part STEPs"):
                    export_step(_copy_of(p.shape), path, unit=Unit.IN, timestamp=ts)      # the kernel's STEP writer adds to what it writes
                self._steps_written += 1
            manifest[p.full_name] = dict(file=rel, sha1=h, how=edit.made(p))
            files.append((p.pn, rel, [n]))
        self.no_blank = {}
        for p in self.parts:                      # bent sheet parts: the flat blank the shop cuts, and a picture of it
            if "sheet_metal" in (p.process or ""):
                try:
                    from .sheetflat import flat_dxf, flat_png
                    os.makedirs(os.path.join(root, "flat"), exist_ok=True)
                    base = os.path.join(root, "flat", _safe(f"{p.pn}_{p.name}"))
                    fl = flat_dxf(p, base + ".dxf")
                    if not fl.ok or fl.blank is None:      # the shape itself has no blank: a finding on the part, not a fault here
                        self.no_blank[p.pn] = fl.reason or "it has no single flat blank"
                        continue
                    image = flat_png(p, base + ".png")
                    if not image.ok:
                        raise ValueError(image.reason or "no flat preview")
                    for suffix in (".dxf", ".png"):
                        if os.path.getsize(base + suffix) == 0:
                            raise ValueError("empty " + suffix)
                except Exception as exc:
                    raise release.ReleaseError(f"{p.pn}: flat output incomplete: {exc}") from exc
        try:                                      # the material's color travels with each body (viewers, Onshape)
            from build123d import Color
            from .render import COLORS
            for p in self.parts:
                p.shape.color = Color(COLORS.get(p.mat, "#999999"))
        except Exception:
            pass
        full = Compound(children=[_copy_of(p.shape) for p in self.parts]); full.label = self.name
        with perf.timed("write assembly STEP"):
            export_step(full, os.path.join(root, f"{self.name}_full.step"), unit=Unit.IN, timestamp=ts)
        files.append(("the assembly", f"{self.name}_full.step", list(range(len(self.parts)))))
        if simple:
            ch = []
            for p in self.parts:
                target = p.simple if p.simple is not None else p.shape
                if not target.solids():
                    raise release.ReleaseError(f"{p.pn}: empty simple shape")
                s = _copy_of(target)
                s.label = p.full_name + " (simple)"
                ch.append(s)
            sc = Compound(children=ch); sc.label = self.name + " simple"
            with perf.timed("write simple STEP"):
                export_step(sc, os.path.join(root, f"{self.name}_simple.step"), unit=Unit.IN, timestamp=ts)
            at = []                               # read back like every other STEP file, against the simplified bodies
            for n, p in enumerate(self.parts):
                if p.simple is not None:
                    q = copy.copy(p); q.shape, q.simple = p.simple, None
                    self._stand_ins.append(q); n = len(self.parts) + len(self._stand_ins) - 1
                at.append(n)
            files.append(("the simple assembly", f"{self.name}_simple.step", at))
        changed = [k for k, v in manifest.items() if old.get(k, {}).get("sha1") != v["sha1"]]
        removed = [k for k in old if k not in manifest]
        self._write_depends(root)
        self._bom(os.path.join(root, "BOM.csv"))
        with perf.timed("mass properties"):
            mr = self.mass_report()
        # Export never reuses a result: every pair, part and sweep is checked from scratch (old={}). The results
        # are recorded so the next check_changed starts from this full check.
        self._cache = dict(old={}, new={}); self._stats = dict(parts_checked=0, parts_reused=0)
        self._timing, self._runs, self._mode = [], [], "full"
        self._still("export")                     # before the long part: writing the files has not touched a part
        back = []                                 # and every STEP file is read back and compared with its part
        for pn, rel, ps in files:
            path = os.path.abspath(os.path.join(root, rel))
            h = release.sha(path)
            back.append(dict(kind="step", label=f"STEP file of {pn}", path=path, sha=h, parts=ps, key=f"step|{rel}|{h}"))
        try:
            with perf.timed("measure (workers)"):
                got = self._measure_all(more=back)
            bad = [f"{u['label']} {got[u['key']]}" for u in back if got[u["key"]]]
            if bad:
                raise release.ReleaseError("not published: " + "; ".join(bad[:8]))
            with perf.timed("collect and system checks"):
                chk = self.check()
                qual = self.quality()
        finally:
            cache, self._cache = self._cache, None
            self._ready, self._stand_ins = None, []
        for pn, why in self.no_blank.items():     # a bent part with no blank in the release always says so
            if not any("unfold" in str(x) for x in qual.get(pn, [])):
                qual.setdefault(pn, []).append(f"SHEET FLAT: no flat blank in this release: {why}")
        try:
            cp = os.path.join(".aigineer_cache", _safe(self.name) + ".json")
            os.makedirs(os.path.dirname(cp), exist_ok=True)
            _put_json(cp, dict(lib=_lib_version(), rule=CLEARANCE_MOVING, entries=cache["new"]))
        except Exception:
            pass
        if getattr(self, "outside", None):
            self.review["OUTSIDE EDITS"] = list(self.outside)
        with perf.timed("compare with the last release"):
            self.since = edit.since(self, final, keep=final + ".before"); self.flags = edit.flags_since(final, qual, chk)
        if edit.FEATURES:
            open(os.path.join(root, "FEATURES.md"), "w").write(edit.map_text(self, edit.the_spec()))
        c, d = (self.change_asked, self.change_result()) if getattr(self, "change_asked", None) else (None, None); L, show = [], None
        if self.since:
            L = ["# Since the last release", "", "```", edit.since_text(self.since), "```", ""]
            show = next(((k, v, "since the last release") for k, v in (self.since or {}).items() if not isinstance(v, str) and v["removed"] is not None), None)
        elif self.since == {}:                     # the same design again (a note, a comment): what the last release changed is still what there is to say
            for n in ("CHANGE.md", "change.png"):
                if os.path.isfile(os.path.join(final, n)) and not c:
                    shutil.copy2(os.path.join(final, n), os.path.join(root, n))
        if c and d["removed"] is not None:
            L += [f"# {c.get('asked', 'change')}", "", f"From {(c.get('base') or {}).get('file', 'the accepted part') if isinstance(c.get('base'), dict) else 'the accepted part'}. Agreed by: {c.get('by', 'nobody named')}", "", "```", edit.change_text(d, c["part"]), "```", ""]
            show = show or (c["part"], d, c.get("asked", ""))
        if L:
            open(os.path.join(root, "CHANGE.md"), "w").write("\n".join(L))
        if show:
            try:
                edit.picture(show[1], os.path.join(root, "change.png"), f"{self.name} {show[0]}: {show[2]}")
            except Exception as e:  # a picture is a convenience
                print("change picture skipped:", e)
        result = dict(mass=mr, problems=chk, quality=qual, review=getattr(self, "review", {}))
        if os.getenv("AIGINEER_RESULT_ID"):
            result["job_id"] = os.environ["AIGINEER_RESULT_ID"]
        _put_json(os.path.join(root, "check.json"), result)
        if "GD&T" in self.review:
            self.review["GD&T"] = ["no datums or tolerances yet (gdt=) on parts that locate others: "
                                   + ", ".join(self.review["GD&T"]) if isinstance(self.review["GD&T"][0], str)
                                   and not self.review["GD&T"][0].startswith("no datums") else self.review["GD&T"][0]]
        from .dfm import drawing_notes
        open(os.path.join(root, "DRAWINGS.md"), "w").write(drawing_notes(self))
        _report(root, self, mr, chk, changed, removed, qual)
        t_draw = time.perf_counter()
        if previews:
            try:
                from .render import render
                render(self, os.path.join(root, f"{self.name}_iso.png"))
                render(self, os.path.join(root, f"{self.name}_top.png"), view="top")
                from .shapes import zebra_png
                for p in self.parts:
                    if getattr(p, "smooth", False):
                        zebra_png([p.shape], os.path.join(root, f"{_safe(p.pn)}_stripes.png"),
                                  title=f"{p.pn} {p.name}: smooth stripes mean a smooth surface")
            except Exception as e:  # previews are a convenience
                print("preview skipped:", e)
        perf.CLOCK["pictures"] = [1, time.perf_counter() - t_draw]
        try:
            perf.write(self, root)
        except Exception as e:                    # a report about speed never stops an export
            print("performance report skipped:", e)
        # last: what this release holds, file by file. release.verify() checks a folder against it, now and any time later
        _put_json(os.path.join(root, "manifest.json"), dict(module=self.name, lib=_lib_version(), profile=profiles.stamp(), source=edit.source(), parts=manifest, changed_since_last=changed,
                                                            removed_since_last=removed, files=release.listing(root)))
        return mr, chk, qual, changed

    def _bom(self, path):
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Part number", "Name (Onshape)", "Material", "Grade/finish", "Process", "Qty", "Vendor",
                        "Vendor PN", "Mass lb", "Tolerance in", "Notes"])
            for p in self.parts:
                m = p.shape.volume * MATERIALS[p.mat][1]
                w.writerow([p.pn, p.full_name, MATERIALS[p.mat][0], p.grade, p.process, p.qty, p.vendor, p.vpn,
                            round(m, 4), p.surface_tol, p.note])


def _copy_of(s):
    """A copy to hand to a file writer: its own topology, the same bodies, names and colors."""
    from .checkrun import own
    kids = list(getattr(s, "children", ()))
    if kids and _made_of(s, kids):
        # moving a group moves its body and leaves its children's own places alone, so the group's move is put back once, here
        c = Compound(children=[_copy_of(x) for x in kids]); c.locate(s.location)
    else:
        c = own(s)
    c.label, c.color = s.label, getattr(s, "color", None)
    return c


def _made_of(s, kids):
    """Is the group's body, the one that was checked, still exactly its children? Not if a child was moved after it was grouped."""
    from .kernel import cls
    it = cls("TopoDS", "TopoDS_Iterator")(s.wrapped, False, False); inside = []
    while it.More():
        inside.append(it.Value()); it.Next()
    return len(inside) == len(kids) and all(a.IsEqual(k.wrapped) for a, k in zip(inside, kids))


def _put_json(path, d):
    """Whole file or no file."""
    with open(path + ".tmp", "w") as f:
        json.dump(d, f, indent=1)
    os.replace(path + ".tmp", path)


def _safe(t):
    import re
    return re.sub(r"[^A-Za-z0-9._-]+", "-", t.replace("#", "no")).strip("-")


def _geom_hash(shape):
    """The exact id of a shape's geometry and placement (fingerprint.py). Kept under its old name for callers."""
    return _fp.exact(shape)


def _report(root, mod, mr, chk, changed, removed, qual=None):
    L = [f"# {mod.name}: build report", "",
         f"- Parts: {len(mod.parts)}; mass {mr['mass_lb']} lb; CG {mr['cg']}",
         f"- Extents x {mr['bbox']['x']}, y {mr['bbox']['y']}, z {mr['bbox']['z']} (top {mr['bbox']['z'][1]})",
         f"- Check: {'clean' if not chk else str(len(chk)) + ' problem(s)'} (rule 0.10 moving, nominal and worst case; "
         "full check of every pair and part, as every export does)",
         f"- Part quality: {'clean' if not qual else str(sum(len(v) for v in qual.values())) + ' problem(s) on ' + str(len(qual)) + ' part(s)'}",
         f"- Build: {__import__('aigineer.buildcache', fromlist=['report']).report()}; STEP files written "
         f"{getattr(mod, '_steps_written', len(mod.parts))} of {len(mod.parts)} (unchanged parts keep their file)",
         f"- Changed since last drop: {', '.join(changed) if changed else 'none'}",
         f"- Removed since last drop: {', '.join(removed) if removed else 'none'}", ""]
    for c in chk:
        L.append(f"  - {c}")
    if qual:
        L += ["", "Part quality problems (fix before the drop; a part with any of these is not a good part):"]
        for pn, probs in qual.items():
            L += [f"- {pn}: " + "; ".join(probs)]
    if getattr(mod, "review", None):
        L += ["", "For your review (not failures; you decide):"]
        for pn, notes in mod.review.items():
            L += [f"- {pn}: " + "; ".join(notes)]
    if getattr(mod, "functions", None):
        L += ["", "Functions (from the intake) and the parts that deliver them:"]
        tr = getattr(mod, "traces", {})
        for fid, txt in mod.functions.items():
            L += [f"- {fid} {txt}: " + (f"{', '.join(tr[fid][0])}: {tr[fid][1]}" if fid in tr else "NOT TRACED")]
    if getattr(mod, "removals", None):
        L += ["", "Service steps checked (sweep in 0.05 in steps):"]
        ok = getattr(mod, "removal_ok", {})
        for name, moving, path, remove, why in mod.removals:
            L += [f"- {name}: {', '.join(moving)} along {path} after removing {', '.join(remove) or 'nothing'}: "
                  + ("clear" if ok.get(name) else "BLOCKED") + (f" ({why})" if why else "")]
    if getattr(mod, "interfaces", None):
        L += ["", "Fixed interfaces checked: " + "; ".join(f"{n} ({len(h)} holes in {b})" for n, b, h, _, _ in mod.interfaces)]
    if profiles.ACTIVE:
        L += ["", "Fabrication profile: " + profiles.stamp()]
    if getattr(mod, "quality_ok", None):
        L += ["", "Quality flags accepted on purpose:"] + [f"- {k}: {v}" for k, v in mod.quality_ok.items()]
    unsourced = [p.pn for p in mod.parts if (p.process == "bought" or p.kit) and p.mat != "SC" and not p.src.startswith("vendor STEP")]
    if unsourced:
        L += ["", "Bought parts modeled from catalog numbers, not the vendor STEP (ask for STEPs where fit matters): "
              + ", ".join(unsourced)]
    if getattr(mod, "declared", None):
        L += ["", "Declared designed gaps:"] + [f"- {d}" for d in mod.declared]
    feas = [p for p in mod.parts if getattr(p, "fea", None) is not None]
    if feas:
        L += ["", "Stress runs on the real shape (FEA):"] + [f"- {p.pn}: {p.fea.summary()}" for p in feas]
    for title, items in (("Tolerance stacks:", getattr(mod, "stacks", [])), ("Joints and bearings:", getattr(mod, "joints", [])),
                         ("Gear meshes:", getattr(mod, "meshes", []))):
        if items:
            L += ["", title]
            for c in items:
                L += [f"- {c.report().splitlines()[0]}"] + [f"  {x}" for x in c.report().splitlines()[1:]]
    open(os.path.join(root, "report.md"), "w").write("\n".join(L) + "\n")


# ---------------- incremental checking: reuse what did not change, never what did ----------------
def _lib_version():
    """Hash of the library's own code and the CAD kernel under it: any change to a rule, or to the kernel that
    measures, throws every cached check away."""
    h = hashlib.sha1((_fp.SCHEME + _fp.kernel_id()).encode())
    here = os.path.dirname(os.path.abspath(__file__))
    for fn in sorted(os.listdir(here)):
        if fn.endswith(".py"):
            h.update(open(os.path.join(here, fn), "rb").read())
    h.update(repr(sorted(profiles.shelf().items())).encode())        # what a profile is and which names moved into it
    return h.hexdigest()[:12]


_PAIR_FIELDS = ("pn", "mat", "process", "group", "tol", "allow", "kit", "internal")


def _part_key(p, fields=None):
    """Geometry hash plus the part's own fields. fields=None: every field (quality depends on all of them)."""
    from dataclasses import fields as _f
    names = fields or [f.name for f in _f(p) if f.name not in ("shape", "simple", "fea", "detail")]
    attrs = "|".join(f"{n}={getattr(p, n, None)!r}" for n in names)
    if fields is None and p.detail is not None:              # drawn or not changes what quality sees
        attrs += f"|detailed={getattr(p, '_detailed', False)}"
    g = _geom_hash(p.shape) + (_geom_hash(p.simple) if (fields is None and p.simple is not None) else "")
    return hashlib.sha1((g + attrs).encode()).hexdigest()[:16]


def _sweep_hit(mv, obst, path, step=0.05):
    """First obstacle a set of bodies runs into along path (legs in in), checked every 'step' in: (part number, offset)
    or None. Module's own service checks run the same measurement one obstacle at a time (checkrun.sweep_unit)."""
    if not mv:
        return None
    from .checkrun import sweep_unit
    hits = [(h[0], n, o.pn, h[1]) for n, o in enumerate(obst) for h in [sweep_unit(mv, o.shape, path, step)] if h]
    return min(hits)[2:] if hits else None
