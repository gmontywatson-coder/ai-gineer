"""Part registry: names, materials, BOM, mass/CG, clearance check, STEP export, previews."""
import csv, hashlib, json, math, os, re
from dataclasses import dataclass, field
from build123d import Compound, export_step, Unit, CenterOf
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
    allow: tuple = ()            # pns this part may touch or run closer than the rule to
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
    route: str = ""
    role: str = ""               # structure | mechanism | closeout. One body, one role (references/decisions.md).
    why: str = ""                # closeout in metal: the named load a lighter process cannot carry. Empty = rejected.
    load: str = ""               # bearing bores: "outer_rotating" (part turns on a fixed stud: press the bore) or
                                 # "inner_rotating" (shaft turns: press the shaft, slip the bore)
    build: tuple = ()            # printed parts: build direction (unit vector); default = least support area
    detail: object = None        # fine detail drawn only when it is needed: a function that takes the plain shape (or
                                 # nothing) and returns the finished one (gear teeth, threads, knurl, tread, cast blends).
                                 # While iterating the part stands as its plain shape; the export always draws it.
    smooth: object = False       # a part whose form is meant to flow (swoops, cast or molded skins): True checks it for
                                 # creases, "g2" also for curvature jumps; export draws its reflection-stripe PNG
    volume: int = 0              # units a year in production (process pick); 0 = robot quantity only              # chosen process per shop: "industry: inj_mold PA66 | frc: sls_pa12 PA12"
                                 # (references/process-select.md); a made part without one is listed for review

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
        sols = part.shape.solids()
        if part.process == "bought" and len(sols) > 1 and all(x.is_valid for x in sols):
            part.shape = Compound(children=list(sols))       # a vendor STEP may hold several bodies
        elif len(sols) != 1 or not sols[0].is_valid:
            raise ValueError(f"{part.pn} {part.name}: must be one valid solid (got {len(sols)})")
        else:
            part.shape = sols[0]
        from .buildcache import SHAPE_SRC
        part.built_by = SHAPE_SRC.get(id(part.shape), "")       # the cached function that made it, for DEPENDS.md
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
        for p in self.parts:
            if p.internal or p.pn in ok:
                continue
            cache = getattr(self, "_cache", None)
            if cache is not None:
                qk = "part|" + _part_key(p)
                if qk in cache["old"]:
                    probs = list(cache["old"][qk]); self._stats["parts_reused"] = self._stats.get("parts_reused", 0) + 1
                else:
                    probs = part_issues(p); self._stats["parts_checked"] = self._stats.get("parts_checked", 0) + 1
                cache["new"][qk] = list(probs)
            else:
                probs = part_issues(p)
            from .drawing import drawing_issues
            probs += drawing_issues(p, getattr(self, "stacks", []))
            from .buildcache import FILLET_LOG
            probs += [REVIEW + "fillet: " + n for n in FILLET_LOG.get(p.pn, [])]
            if p.detail is not None and not getattr(p, "_detailed", False):
                probs += [REVIEW + "fine detail not drawn yet (checked as its plain shape); the export draws and checks it"]
            if getattr(p, "smooth", False):
                from .shapes import smoothness
                sk = "smooth|" + _part_key(p) + str(p.smooth)
                sm = cache["old"].get(sk) if cache is not None and sk in cache["old"] else smoothness(p.shape, g2=p.smooth == "g2")
                if cache is not None:
                    cache["new"][sk] = sm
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
            if mr["mass_lb"] > float(cap[0]) * 1.02 and pend:
                self.review.setdefault("MASS", []).append(
                    f"{REVIEW}mass {mr['mass_lb']} lb with {len(pend)} part(s) still plain is over the budget {cap[0]} lb "
                    f"({cap[1]}); plain bodies are the heavy side, and the export weighs the drawn parts against it")
            elif mr["mass_lb"] > float(cap[0]) * 1.02:
                out.setdefault("MASS", []).append(
                    f"mass {mr['mass_lb']} lb is over the budget {cap[0]} lb ({cap[1]}). "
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
        out = {}
        cache = getattr(self, "_cache", None)
        for name, moving, path, remove, why in getattr(self, "removals", []):
            mvp = [self.get(pn) for pn in moving if any(p.pn == pn for p in self.parts)]
            mv = [p.shape for p in mvp]
            obst = self._others(set(moving) | set(remove))
            # the swept box: everything the moving parts pass through. An obstacle outside it can't be hit.
            lo = [min(s.bounding_box().min.X for s in mv), min(s.bounding_box().min.Y for s in mv),
                  min(s.bounding_box().min.Z for s in mv)] if mv else [0, 0, 0]
            hi = [max(s.bounding_box().max.X for s in mv), max(s.bounding_box().max.Y for s in mv),
                  max(s.bounding_box().max.Z for s in mv)] if mv else [0, 0, 0]
            at = [0.0, 0.0, 0.0]
            slo, shi = list(lo), list(hi)
            for leg in path:
                at = [at[i] + leg[i] for i in range(3)]
                slo = [min(slo[i], lo[i] + at[i]) for i in range(3)]; shi = [max(shi[i], hi[i] + at[i]) for i in range(3)]
            def _in_sweep(o):
                bo = o.shape.bounding_box()
                return not (bo.min.X > shi[0] or bo.max.X < slo[0] or bo.min.Y > shi[1] or bo.max.Y < slo[1]
                            or bo.min.Z > shi[2] or bo.max.Z < slo[2])
            near = [o for o in obst if _in_sweep(o)]
            pend = set(self.detail_pending())
            # a plain body can't show how its teeth (or threads) slide through a mate it is allowed to touch: while either
            # side's detail is pending that pair waits for the export, where the drawn detail is swept for real
            near = [o for o in near if not any((o.pn in mp.allow or mp.pn in o.allow) and (o.pn in pend or mp.pn in pend)
                                               for mp in mvp)]
            rk = None
            if cache is not None:
                rk = "removal|" + hashlib.sha1((name + repr(path) + repr(sorted(remove)) + "|".join(
                    _part_key(p, _PAIR_FIELDS) for p in mvp) + "|" + "|".join(
                    sorted(_part_key(o, _PAIR_FIELDS) for o in near))).encode()).hexdigest()[:16]
            if rk is not None and rk in cache["old"]:
                hit = cache["old"][rk]
                hit = (hit[0], tuple(hit[1])) if hit else None
            else:
                hit = _sweep_hit(mv, near, path)
            if rk is not None:
                cache["new"][rk] = list(hit) if hit else None
            if hit:
                out.setdefault("SERVICE", []).append(
                    f"{name}: {', '.join(moving)} hit {hit[0]} after moving ({hit[1][0]:.2f}, {hit[1][1]:.2f}, "
                    f"{hit[1][2]:.2f}) {('- ' + why) if why else ''}")
            self.removal_ok = getattr(self, "removal_ok", {}); self.removal_ok[name] = not hit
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
                bb = p.shape.bounding_box()
                if bb.min.X > x1 or bb.max.X < x0 or bb.min.Y > y1 or bb.max.Y < y0 or bb.min.Z > z1 or bb.max.Z < z0:
                    continue
                ov = p.shape & zb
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
    def mass_report(self):
        rows, M, mx, my, mz = [], 0.0, 0.0, 0.0, 0.0
        for p in self.parts:
            rho = MATERIALS[p.mat][1]
            v = p.shape.volume
            m = v * rho * p.qty
            c = p.shape.center(CenterOf.MASS)
            rows.append(dict(pn=p.pn, name=p.full_name, vol_in3=round(v, 5), mass_lb=round(m, 4)))
            M += m; mx += m * c.X; my += m * c.Y; mz += m * c.Z
        bb = Compound([p.shape for p in self.parts if p.mat != "SC"]).bounding_box()
        cg = (mx / M, my / M, mz / M) if M else (0, 0, 0)
        return dict(parts=rows, mass_lb=round(M, 4), cg=[round(v, 4) for v in cg],
                    bbox=dict(x=[round(bb.min.X, 4), round(bb.max.X, 4)], y=[round(bb.min.Y, 4), round(bb.max.Y, 4)],
                              z=[round(bb.min.Z, 4), round(bb.max.Z, 4)]))

    # ---------------- clearance check ----------------
    def check(self, rule=CLEARANCE_MOVING, touch=1e-4):
        """Every pair in different motion groups must clear 'rule' (or its designed gap in self.rules),
        at nominal AND worst case (gap minus both parts' surface tolerances). Pairs in the same group may
        touch but must not overlap, unless one lists the other in allow. Returns a list of problems."""
        out = []
        P = self.parts
        boxes = [p.shape.bounding_box() for p in P]
        gh = [None] * len(P)
        cache = getattr(self, "_cache", None)
        keys = [_part_key(p, _PAIR_FIELDS) for p in P] if cache is not None else None
        stats = self._stats = getattr(self, "_stats", {}); stats.update(pairs_measured=0, pairs_reused=0, pairs_far=0, pairs_rough=0)
        for i in range(len(P)):
            for j in range(i + 1, len(P)):
                a, b = P[i], P[j]
                if "SC" in (a.mat, b.mat) and a.group == b.group:
                    continue
                if a.internal or b.internal or (a.kit and a.kit == b.kit):
                    continue
                allowed = b.pn in a.allow or a.pn in b.allow
                if allowed:                      # an allowed pair can never report: no need to measure it
                    continue
                need = self.rules.get((a.pn, b.pn), self.rules.get((b.pn, a.pn), rule))
                moving = a.group != b.group
                ba, bb = boxes[i], boxes[j]
                sep = max(ba.min.X - bb.max.X, bb.min.X - ba.max.X, ba.min.Y - bb.max.Y, bb.min.Y - ba.max.Y,
                          ba.min.Z - bb.max.Z, bb.min.Z - ba.max.Z)
                if sep > (need if moving else touch) + 0.01:     # boxes too far apart to matter: exact and cheap
                    stats["pairs_far"] = stats.get("pairs_far", 0) + 1
                    continue
                if cache is not None:
                    ck = "pair|" + "|".join(sorted((keys[i], keys[j]))) + f"|{need}|{touch}"
                    if ck in cache["old"]:
                        res = cache["old"][ck]
                        cache["new"][ck] = res
                        stats["pairs_reused"] += 1
                        if res:
                            r = dict(res); r["a"], r["b"] = a.full_name, b.full_name
                            out.append(r)
                        continue
                    found = len(out)
                gate = need if moving else touch
                if getattr(self, "rough_first", True):
                    from .rough import lower_bound
                    if gh[i] is None:
                        gh[i] = _geom_hash(a.shape)
                    if gh[j] is None:
                        gh[j] = _geom_hash(b.shape)
                    if lower_bound(a.shape, b.shape, gh[i], gh[j]) > gate + 0.005:
                        stats["pairs_rough"] = stats.get("pairs_rough", 0) + 1     # mesh bound clears it: exact
                        if cache is not None:
                            cache["new"][ck] = None
                        continue
                stats["pairs_measured"] += 1
                d = a.shape.distance_to(b.shape)
                if d < touch:
                    ov = (a.shape & b.shape)
                    vol = sum(s.volume for s in ov.solids()) if ov else 0.0
                    if vol > 1e-6 and not allowed:
                        out.append(dict(a=a.full_name, b=b.full_name, kind="overlap", vol_in3=round(vol, 6)))
                        if cache is not None:
                            cache["new"][ck] = out[-1]
                        continue
                if moving and not allowed:
                    wc = d - a.surface_tol - b.surface_tol
                    if d < need or wc < need:
                        out.append(dict(a=a.full_name, b=b.full_name, kind="clearance", need=need,
                                        nominal=round(d, 4), worst=round(wc, 4)))
                if cache is not None:
                    cache["new"][ck] = out[found] if len(out) > found else None
        return out

    def _write_depends(self, root):
        """DEPENDS.md: each SPEC entry and the parts built from it (from the part cache's record of what each part
        function read). Change one entry and these are the parts that rebuild and get a new STEP."""
        from .buildcache import all_deps
        by = {}
        for p in self.parts:
            for path in all_deps(getattr(p, "built_by", "")):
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
            try:
                takes = len(inspect.signature(p.detail).parameters)
            except (TypeError, ValueError):
                takes = 1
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
        every neighbour it can reach, and nothing unchanged is measured twice. A change to the library's own rules
        throws the whole cache away. Returns (problems, quality, stats). This is a working check: export() always
        runs the full check from scratch, whatever this said. Parts with fine detail pending are checked as their
        plain shapes unless detail=True; the report says which, and the export draws and checks them all."""
        import time as _t
        if detail:
            self.realize()
        path = cache_path or os.path.join(".aigineer_cache", _safe(self.name) + ".json")
        old = {}
        if os.path.exists(path):
            try:
                d = json.load(open(path))
                if d.get("lib") == _lib_version() and d.get("rule") == rule:
                    old = d.get("entries", {})
            except Exception:
                old = {}
        self._cache = dict(old=old, new={})
        self._stats = dict(parts_checked=0, parts_reused=0)
        t0 = _t.time()
        try:
            chk = self.check(rule)
            qual = self.quality()
        finally:
            cache, self._cache = self._cache, None
        stats = dict(self._stats, seconds=round(_t.time() - t0, 1), cache_entries=len(cache["new"]),
                     mode="changed only" if old else "full (no usable cache yet)")
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        json.dump(dict(lib=_lib_version(), rule=rule, entries=cache["new"]), open(path, "w"))
        self.last_check_mode = stats["mode"]
        pend = self.detail_pending()
        stats["detail_pending"] = pend
        print(f"check ({stats['mode']}): {stats.get('pairs_measured', 0)} pairs measured, "
              f"{stats.get('pairs_reused', 0)} reused; {stats['parts_checked']} parts checked, "
              f"{stats['parts_reused']} reused; {stats['seconds']} s."
              + (f" {len(pend)} part(s) checked plain, fine detail not drawn yet: {', '.join(pend)}." if pend else "")
              + " The full check runs at export, with all detail drawn.", flush=True)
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
                    p.shape = p.simple.solids()[0] if p.simple.solids() else p.simple
            for c in self.check(rule):
                out.setdefault("CLEARANCE", []).append(
                    f"{c['a']} vs {c['b']}: {c['kind']}" + (f" {c.get('nominal')} (need {c.get('need')})"
                                                             if c["kind"] == "clearance" else f" {c.get('vol_in3')} in^3"))
            for k, v in self._system_checks().items():
                out.setdefault(k, []).extend(v)
            mr = self.mass_report()
            cap = getattr(self, "mass_cap", None)
            if cap and mr["mass_lb"] > cap[0]:
                out.setdefault("MASS", []).append(f"plain-body mass {mr['mass_lb']} lb is over the {cap[0]} lb budget")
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
        check (the mesh check is what judges them)."""
        self.meshes = getattr(self, "meshes", []) + [c]
        if len(pns) == 2 and all(any(p.pn == x for p in self.parts) for x in pns):
            a, b = self.get(pns[0]), self.get(pns[1])
            a.allow = tuple(a.allow) + (b.pn,); b.allow = tuple(b.allow) + (a.pn,)
        return c

    # ---------------- export ----------------
    def export(self, out_dir, simple=False, previews=True):
        """Writes, under out_dir/<module>/:
        parts/<pn>_<name>_<MAT>.step  one file per part (Onshape: import each, or the assembly file)
        <module>_full.step            every part as a named body (Onshape keeps the names)
        <module>_simple.step          simplified bodies (gear/pulley disks) for layout and fast loading
        BOM.csv, check.json, report.md, DRAWINGS.md (datums/fits per part), manifest.json (geometry hash per part: what changed since last drop)
        flat/<pn>_<name>.dxf and .png  bent sheet parts: the unfolded blank (from the solid, not trusted from anywhere)
        STEP files carry true size: model numbers are inches, export converts (file unit mm)."""
        root = os.path.join(out_dir, self.name)
        if not self.parts:
            raise ValueError(f"{self.name}: no parts to export")
        self.realize()                            # every export carries the real detail, and its full check sees it
        os.makedirs(os.path.join(root, "parts"), exist_ok=True)
        ts = "2000-01-01T00:00:00"
        manifest = {}
        self._steps_written = 0
        prev_files = {}
        try:                                      # last drop's hashes: an unchanged part keeps its STEP file
            pm = json.load(open(os.path.join(root, "manifest.json")))
            if pm.get("lib") == _lib_version():   # a library change may change how STEP is written: write them all
                for v in pm.get("parts", {}).values():
                    prev_files[os.path.basename(v["file"])] = v["sha1"]
        except Exception:
            pass
        for p in self.parts:
            fn = _safe(f"{p.pn}_{p.name}_{p.mat}") + ".step"
            path = os.path.join(root, "parts", fn)
            h = _geom_hash(p.shape)
            if not (os.path.exists(path) and prev_files.get(fn) == h):    # unchanged part: the file on disk is it
                export_step(p.shape, path, unit=Unit.IN, timestamp=ts)
                self._steps_written = getattr(self, "_steps_written", 0) + 1
            manifest[p.full_name] = dict(file=f"parts/{fn}", sha1=h)
        for p in self.parts:                      # bent sheet parts: the flat blank the shop cuts, and a picture of it
            if "sheet_metal" in (p.process or ""):
                try:
                    from .sheetflat import flat_dxf, flat_png
                    os.makedirs(os.path.join(root, "flat"), exist_ok=True)
                    base = os.path.join(root, "flat", _safe(f"{p.pn}_{p.name}"))
                    fl = flat_dxf(p, base + ".dxf")
                    if fl.ok:
                        flat_png(p, base + ".png")
                except Exception:
                    pass
        try:                                      # the material's color travels with each body (viewers, Onshape)
            from build123d import Color
            from .render import COLORS
            for p in self.parts:
                p.shape.color = Color(COLORS.get(p.mat, "#999999"))
        except Exception:
            pass
        full = Compound(children=[p.shape for p in self.parts]); full.label = self.name
        export_step(full, os.path.join(root, f"{self.name}_full.step"), unit=Unit.IN, timestamp=ts)
        if simple:
            ch = []
            for p in self.parts:
                s = (p.simple or p.shape).solids()[0]
                s.label = p.full_name + " (simple)"
                ch.append(s)
            sc = Compound(children=ch); sc.label = self.name + " simple"
            export_step(sc, os.path.join(root, f"{self.name}_simple.step"), unit=Unit.IN, timestamp=ts)
        old = {}
        mp = os.path.join(root, "manifest.json")
        if os.path.exists(mp):
            old = json.load(open(mp)).get("parts", {})
        changed = [k for k, v in manifest.items() if old.get(k, {}).get("sha1") != v["sha1"]]
        removed = [k for k in old if k not in manifest]
        self._write_depends(root)
        json.dump(dict(module=self.name, lib=_lib_version(), parts=manifest, changed_since_last=changed, removed_since_last=removed),
                  open(mp, "w"), indent=1)
        self._bom(os.path.join(root, "BOM.csv"))
        mr = self.mass_report()
        # Export never reuses a result: every pair, part and sweep is checked from scratch (old={}). The results
        # are recorded so the next check_changed starts from this full check.
        self._cache = dict(old={}, new={}); self._stats = dict(parts_checked=0, parts_reused=0)
        try:
            chk = self.check()
            qual = self.quality()
        finally:
            cache, self._cache = self._cache, None
        self.last_check_mode = "full"
        try:
            cp = os.path.join(".aigineer_cache", _safe(self.name) + ".json")
            os.makedirs(os.path.dirname(cp), exist_ok=True)
            json.dump(dict(lib=_lib_version(), rule=CLEARANCE_MOVING, entries=cache["new"]), open(cp, "w"))
        except Exception:
            pass
        json.dump(dict(mass=mr, problems=chk, quality=qual, review=getattr(self, "review", {})), open(os.path.join(root, "check.json"), "w"), indent=1)
        if "GD&T" in self.review:
            self.review["GD&T"] = ["no datums or tolerances yet (gdt=) on parts that locate others: "
                                   + ", ".join(self.review["GD&T"]) if isinstance(self.review["GD&T"][0], str)
                                   and not self.review["GD&T"][0].startswith("no datums") else self.review["GD&T"][0]]
        from .dfm import drawing_notes
        open(os.path.join(root, "DRAWINGS.md"), "w").write(drawing_notes(self))
        _report(root, self, mr, chk, changed, removed, qual)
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
        self.last_quality = qual
        return root, mr, chk, changed

    def _bom(self, path):
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Part number", "Name (Onshape)", "Material", "Grade/finish", "Process", "Qty", "Vendor",
                        "Vendor PN", "Mass lb", "Tolerance in", "Notes"])
            for p in self.parts:
                m = p.shape.volume * MATERIALS[p.mat][1]
                w.writerow([p.pn, p.full_name, MATERIALS[p.mat][0], p.grade, p.process, p.qty, p.vendor, p.vpn,
                            round(m, 4), p.surface_tol, p.note])


def _safe(t):
    import re
    return re.sub(r"[^A-Za-z0-9._-]+", "-", t.replace("#", "no")).strip("-")


def _geom_hash(shape):
    bb = shape.bounding_box()
    c = shape.center(CenterOf.MASS)
    key = f"{shape.volume:.7f}|{shape.area:.6f}|{bb.min}|{bb.max}|{c}|{len(shape.faces())}"
    return hashlib.sha1(key.encode()).hexdigest()[:12]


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
    """Hash of the library's own code: any change to a rule throws the whole cache away."""
    h = hashlib.sha1()
    here = os.path.dirname(os.path.abspath(__file__))
    for fn in sorted(os.listdir(here)):
        if fn.endswith(".py"):
            h.update(open(os.path.join(here, fn), "rb").read())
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
    """First obstacle a set of bodies runs into along path (legs in in), checked every 'step' in as before.
    Faster, same answer: a body that is d away from an obstacle can't reach it in less than d of travel, so the
    steps inside that distance are skipped for that obstacle, and the overlap test runs only when they are close."""
    from build123d import Pos, Compound
    if not mv:
        return None
    allm = Compound(children=list(mv))
    nxt = {}
    at, trav = (0.0, 0.0, 0.0), 0.0
    for leg in path:
        L = math.sqrt(sum(c * c for c in leg)); n = max(1, int(math.ceil(L / step)))
        for k in range(1, n + 1):
            off = tuple(at[i] + leg[i] * k / n for i in range(3)); tk = trav + L * k / n
            moved_all = None
            for oi, o in enumerate(obst):
                if tk < nxt.get(oi, -1.0):
                    continue
                if moved_all is None:
                    moved_all = Pos(*off) * allm
                d = moved_all.distance_to(o.shape)
                if d > 1e-4:
                    nxt[oi] = tk + d - 1e-6
                    continue
                for s in mv:
                    ov = (Pos(*off) * s) & o.shape
                    v = sum(x.volume for x in ov.solids()) if ov else 0.0
                    if v > 1e-5:
                        return (o.pn, off)
        at = tuple(at[i] + leg[i] for i in range(3)); trav += L
    return None
