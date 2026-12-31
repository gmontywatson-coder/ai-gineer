"""Good designs and deliberately broken ones, to compare two copies of the plugin on the same input.

Every case is a function of the plugin's namespace (A) and a work folder. It returns {step name: result}, where a result is
everything the gate said (clearance problems, quality failures, reviews, service steps, mass). EXPECT says what a sound gate
must report for that step: a list of texts that must all appear, or [] for a design that must come out clean of failures.
The geometry is made fresh in each run, by the copy under test, so the whole path is compared and not only the checker."""
import json, math, os

CASES, EXPECT, WHAT = {}, {}, {}


def case(what, **expect):
    def deco(f):
        CASES[f.__name__] = f; EXPECT[f.__name__] = expect; WHAT[f.__name__] = what
        return f
    return deco


# ------------------------------------------------------------------ the good assembly
def plate(A, d=1.16, t=0.25, x=0.0):
    from build123d import Axis, fillet, chamfer
    s = A.box(-2 + x, 2 + x, -2, 2, 0, t)
    s = fillet(s.edges().filter_by(Axis.Z), 0.25)
    for sx in (1, -1):
        for sy in (1, -1):
            s = s - A.cyl(x + sx * d, sy * d, 0.12, -1, 1)
    e = [q for f in (s.faces().sort_by(Axis.Z)[0], s.faces().sort_by(Axis.Z)[-1]) for q in f.outer_wire().edges()]
    return chamfer(e, 0.02).solids()[0]


GDT = ("A: bottom face flat 0.002", "B: 4x 0.240 dia holes position 0.010 |A|")
CH = {"plate": dict(given="one flat plate carries both shafts", who="Example Author", owner="assumed", cost="0.4 lb", verdict="keep",
                    alternative="two pillow blocks, 0.6 lb and 1 more setup", answer="the plate is lighter")}


def pins(A, m, d, r=0.115, group="fixed", allow=("Q-01",)):
    for n, (sx, sy) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        m.add(A.Part(f"Q-1{n}", f"Dowel 0.230 number {n + 1}", "FE", "bought", A.cyl(sx * d, sy * d, r, -0.2, 0.3), group=group,
                     src="catalog McMaster-Carr dowel", vendor="McMaster-Carr", allow=allow))


def cover(A, draft=2.0, wall=0.10, r=0.06, z0=0.9, half=1.4, h=0.7, mat="PCABS", process="inj_mold", hole=None):
    """A five-sided cover with drafted walls and rounded corners, drawn along z, open side down."""
    from build123d import Plane, RectangleRounded, Pos, Axis, fillet, chamfer, BuildPart, BuildSketch, extrude
    def frustum(a, z, hh):
        t = hh * math.tan(math.radians(draft))
        with BuildPart() as b:
            with BuildSketch(Plane.XY.offset(z)):
                RectangleRounded(2 * a, 2 * a, 0.3)
            extrude(amount=hh, taper=draft)
        return b.part.solids()[0]
    out = frustum(half, z0, h)
    out = fillet(out.faces().sort_by(Axis.Z)[-1].edges(), r + wall)
    inn = frustum(half - wall, z0, h - wall)
    inn = fillet(inn.faces().sort_by(Axis.Z)[-1].edges(), r)
    s = (out - inn).solids()[0]
    if wall > 0.05:                                    # break the rim
        s = chamfer([e for w in s.faces().sort_by(Axis.Z)[0].wires() for e in w.edges()], 0.02).solids()[0]
    if hole:
        s = s - hole
    return s.solids()[0]


def gears(A, m, extra=0.003, thin=0.002, detail=True, t1=12.0, phase=True, z=(0.45, 0.70)):
    N1, N2, DP = 20, 44, 20
    c = (N1 + N2) / 2 / DP + extra
    ph = A.mesh_phase(N1, 0.0, (-c / 2, 0), (c / 2, 0), N2) if phase else 0.0
    for pn, N, x, p, grp in (("Q-21", N1, -c / 2, 0.0, "in"), ("Q-22", N2, c / 2, ph, "out")):
        def full(plain, N=N, x=x, p=p):
            return A.spur_gear(x, 0, N, DP, z[0], z[1], thin=thin, phase_deg=p) - A.cyl(x, 0, 0.1875, 0, 2)
        plain = A.cyl(x, 0, (N + 2) / 2 / DP, z[0], z[1]) - A.cyl(x, 0, 0.1875, 0, 2)
        m.add(A.Part(pn, f"Gear {N}T 20DP", "FE", "wire_edm", (plain if detail else full(None)).solids()[0], group=grp, role="mechanism",
                     drive="press on 3/8 shaft", route="industry: hobbed 4140 | frc: wire_edm 4140", grade="4140 HT 28-32 HRC", detail=full if detail else None,
                     sf=2.4, gdt=("A: bore 0.3750 ream", "teeth: runout 0.002 to A"), allow=(("Q-22", "Q-31") if pn == "Q-21" else ("Q-21", "Q-32"))))
    m.mesh(A.mesh("first stage", N1, N2, DP, ((-c / 2, 0, 0.5), (c / 2, 0, 0.5)), t1, "4140 HT 28-32 HRC", z1=z, z2=z, extra=0.003), ("Q-21", "Q-22"))
    for pn, x, grp, g in (("Q-31", -c / 2, "in", "Q-21"), ("Q-32", c / 2, "out", "Q-22")):
        m.add(A.Part(pn, f"Shaft 3/8 {grp}", "FE", "bought", A.cyl(x, 0, 0.1875, 0.37, 1.05), group=grp, src="catalog McMaster-Carr ground shaft",
                     vendor="McMaster-Carr", allow=(g,)))
    return c


def good(A, d=1.16, t=0.25, name="qual", gear=True, cap=3.5, cov=None, shift=0.0, **kw):
    m = A.Module(name)
    m.require(challenges=CH, functions={"F1": "carry the gear load"}, deleted={"second plate": dict(why="1 plate is stiff enough", added_back=False)})
    m.trace("F1", ["Q-01"], "the plate carries the load")
    m.add(A.Part("Q-01", "Base plate", "AL", "cnc_mill", plate(A, d, t, shift), role="structure", sf=2.6, grade="6061-T6", gdt=GDT,
                 route="industry: cnc_mill 6061 | frc: router 6061", note="governor: stiffness", tool_axes=((0, 0, 1),)))
    pins(A, m, d)
    if gear:
        gears(A, m, **{k: v for k, v in kw.items() if k in ("extra", "thin", "detail", "t1", "phase", "z")})
    m.add(A.Part("Q-41", "Cover", "PCABS", "inj_mold", cover(A, **(cov or {})), group="fixed", role="closeout", pull=(0, 0, 1),
                 route="industry: inj_mold PCABS | frc: sls_pa12"))
    m.removal("lift the cover", ["Q-41"], [(0, 0, 2.0)], why="service")
    m.mass_budget(cap, "example")
    return m


# ------------------------------------------------------------------ what the gate said
def said(m, chk=None, qual=None):
    if chk is None:
        chk = m.check(); qual = m.quality()
    mr = m.mass_report()
    return dict(problems=chk, quality={k: list(v) for k, v in qual.items()}, review={k: list(v) for k, v in m.review.items()},
                service=dict(getattr(m, "removal_ok", {})), mass=mr["mass_lb"], cg=mr["cg"], box=mr["bbox"],
                volumes={r["pn"]: r["vol_in3"] for r in mr["parts"]})


def full(m):
    m.realize()
    return said(m)


def changed(m, path, detail=True):
    chk, q, st = m.check_changed(cache_path=path, detail=detail)
    r = said(m, chk, q); r["stats"] = {k: st.get(k) for k in ("mode", "pairs_measured", "pairs_reused", "parts_checked", "parts_reused")}
    return r


def part(A, pn, name, mat, proc, shape, **kw):
    """one part alone in a module that has its paperwork in order"""
    m = A.Module("one")
    m.require(challenges=CH, functions={}, deleted={"x": dict(why="1 less part", added_back=False)})
    kw.setdefault("route", f"industry: {proc} {mat}"); kw.setdefault("role", "mechanism")
    m.add(A.Part(pn, name, mat, proc, shape, **kw))
    return m


# ------------------------------------------------------------------ valid designs
@case("valid: the whole example assembly with real gear teeth, full check", full=[])
def valid_assembly(A, w):
    return dict(full=full(good(A)))


@case("valid: the working check, first run, then again with nothing changed", first=[], again=[])
def valid_changed(A, w):
    p = os.path.join(w, "c.json")
    return dict(first=changed(good(A), p), again=changed(good(A), p))


@case("valid: a running gap of 0.030 that worst-case tolerances leave above its need", full=[])
def valid_running_gap(A, w):
    return dict(full=full(_ring(A, gap=0.030, need=0.018)))


@case("valid: the plugin's own idler gear example, as shipped (its four open assumptions stay as reviews)", full=[])
def valid_idler_example(A, w):
    import importlib.util, sys
    d = os.path.join(os.path.dirname(os.path.abspath(A.__file__)), *[".."] * 4, "examples", "idler_gear")
    sys.path.insert(0, d)
    for k in ("spec", "build"):
        sys.modules.pop(k, None)
    sp = importlib.util.spec_from_file_location("idler_build", os.path.join(d, "build.py")); mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return dict(full=full(mod.m))


def _ring(A, gap, need, tol=None, proc="cnc_lathe", reach=0.0):
    m = A.Module("ring")
    m.require(challenges=CH, functions={}, deleted={"x": dict(why="1 less part", added_back=False)})
    m.add(A.Part("R-01", "Rotor", "AL", proc, A.cyl(0, 0, 0.8, 0, 0.5), group="rot", role="mechanism", drive="integral with shaft", tol=tol,
                 route="industry: cnc_lathe", grade="6061"))
    m.add(A.Part("R-02", "Stator sleeve", "AL", proc, A.ann(0, 0, 1.2, 0.8 + gap, 0, 0.5), group="fixed", role="structure", sf=2.2, tol=tol,
                 note="governor: fit", route="industry: cnc_lathe", grade="6061"))
    m.running_gap(["R-01"], ["R-02"], need, "bearing-located")
    return m


# ------------------------------------------------------------------ defects
@case("all four holes move outward together, the pins do not (full check)", full=["overlap"])
def symmetric_holes_full(A, w):
    m = good(A, gear=False); m.get("Q-01").shape = plate(A, 1.38); m.get("Q-01").shape.label = m.get("Q-01").full_name
    return dict(full=full(_no_allow(m)))


def _no_allow(m):
    for p in m.parts:
        p.allow = ()
    return m


def _colliding(A):
    """two plates the original's fingerprint cannot tell apart, if this copy has any (found by looking, not assumed)"""
    from aigineer.parts import _geom_hash
    seen = {}
    for i in range(33):
        d = round(0.90 + 0.02 * i, 2)
        h = _geom_hash(plate(A, d))
        if h in seen:
            return seen[h], d
        seen[h] = d
    return None


PAIR = None      # set by run.py: the two hole positions the ORIGINAL confuses, so both copies get the same input


@case("the same symmetric move, seen by the working check with its cache of the design before it", before=[], after=["overlap"])
def symmetric_holes_cached(A, w):
    a, b = PAIR or (0.94, 1.00)
    p = os.path.join(w, "c.json")
    first = _no_allow(good(A, d=a, gear=False)); r = dict(before=changed(first, p))
    m = _no_allow(good(A, d=a, gear=False)); m.get("Q-01").shape = plate(A, b)
    r["after"] = changed(m, p)
    return r


@case("a bearing bore over the fit limit, and a shaft seat stack that can go loose", bore=["overlap"], stack=["STACKS"])
def bearing_fit(A, w):
    m = A.Module("fit"); m.require(challenges=CH, functions={}, deleted={"x": dict(why="1 less part", added_back=False)})
    br = A.bearing(0, 0, "6800-2RS", 0.0)
    ro = br["outer"].bounding_box().max.X
    hub = lambda r: A.ann(0, 0, 0.6, r, 0, 0.19)       # noqa: E731
    def mk(r):
        k = A.Module("fit"); k.require(challenges=CH, functions={}, deleted={"x": dict(why="1 less part", added_back=False)})
        k.add(A.Part("B-01", "Bearing hub", "AL", "cnc_lathe", hub(r), role="structure", sf=2.2, note="governor: fit", grade="7075-T6",
                     route="industry: cnc_lathe", gdt=("A: end face", "B: bore 0.7474-0.7480 press why: bearing seat")))
        k.add(A.Part("B-02", "6800-2RS outer race", "FE", "bought", br["outer"], src=br["src"]))
        return k
    s = mk(ro + 0.0002)
    s.stack(A.stack("race in bore", need=(-0.0005, 0.0005), why="press fit band", dims=[
        A.Dim("bore", 0.7485, 0.0010, process="cnc_lathe", part="B-01"), A.Dim("race", 0.7480, 0.0003, sign=-1, fixed=True, src="catalog")]))
    return dict(bore=full(mk(ro - 0.004)), stack=full(s))


@case("gears too close, too far apart, and teeth drawn out of phase", close=["MESH", "overlap"], far=["MESH"], phase=["overlap"])
def gear_interference(A, w):
    def unallowed(m):
        for a, b in (("Q-21", "Q-22"), ("Q-22", "Q-21")):
            p = m.get(a); p.allow = tuple(x for x in p.allow if x != b)
        m.running_gap(["Q-21"], ["Q-22"], 0.0, "teeth mesh here")
        return m
    ph = good(A, name="ph", phase=True)
    from build123d import Rot, Pos
    g = ph.get("Q-22"); ph.realize(); c = g.shape.bounding_box().center()
    g.shape = (Pos(c.X, c.Y, 0) * Rot(0, 0, 4.5) * Pos(-c.X, -c.Y, 0) * g.shape).solids()[0]
    return dict(close=full(good(A, extra=-0.03)), far=full(good(A, extra=0.06)), phase=said(unallowed(ph)))


@case("walls under the process minimum: a milled pocket floor and a molded skin", milled=["thin wall"], molded=["wall"])
def thin_material(A, w):
    s = A.box(-1, 1, -1, 1, 0, 0.3) - A.cyl(0, 0, 0.6, 0.012, 1)
    return dict(milled=full(part(A, "T-01", "Tray", "AL", "cnc_mill", s.solids()[0], grade="6061", tool_axes=((0, 0, 1),))),
                molded=full(part(A, "T-02", "Skin", "PCABS", "inj_mold", cover(A, wall=0.018), role="closeout", pull=(0, 0, 1))))


@case("molded and cast walls with no draft, and an undercut across the pull", mold=["draft"], cast=["draft"], under=["undercut"])
def bad_draft(A, w):
    box5 = lambda: (A.box(-1, 1, -1, 1, 0, 0.8) - A.box(-0.9, 0.9, -0.9, 0.9, -0.1, 0.7)).solids()[0]     # noqa: E731
    return dict(mold=full(part(A, "D-01", "Box", "PCABS", "inj_mold", box5(), role="closeout", pull=(0, 0, 1))),
                cast=full(part(A, "D-02", "Housing", "MG", "die_cast", box5(), role="structure", sf=2.2, pull=(0, 0, 1))),
                under=full(part(A, "D-03", "Box with lip", "PCABS", "inj_mold",
                                (cover(A) - A.box(1.0, 1.36, -0.5, 0.5, 1.10, 1.25)).solids()[0], role="closeout", pull=(0, 0, 1))))


@case("a post stands in the cover's way out, and a cover that has to come out sideways through a gear", post=["SERVICE"], side=["SERVICE"])
def blocked_service(A, w):
    m = good(A, gear=False)
    m.add(A.Part("Q-51", "Sensor post", "FE", "bought", A.cyl(0, 0, 0.1, 1.9, 2.5), src="catalog post"))
    n = good(A); n.removals = []; n.removal("slide the cover out", ["Q-41"], [(4.0, 0, 0)], why="service")
    return dict(post=full(m), side=full(n))


@case("clear at nominal, touching at worst-case tolerance", full=["clearance"], wide=["clearance"], wider=["clearance"])
def tolerance_collision(A, w):
    # wide: the gap is past need + 0.01, where the original's box test skips the pair before looking at the tolerances
    far = A.Module("wide"); far.require(challenges=CH, functions={}, deleted={"x": dict(why="1 less part", added_back=False)})
    def two(gap, tol):
        k = A.Module("two"); k.require(challenges=CH, functions={}, deleted={"x": dict(why="1 less part", added_back=False)})
        k.add(A.Part("W-01", "Print", "PA12", "sls_pa12", A.box(0, 1, 0, 1, 0, 0.5), group="a", role="mechanism", route="frc: sls_pa12", tol=tol))
        k.add(A.Part("W-02", "Print two", "PA12", "sls_pa12", A.box(1 + gap, 2 + gap, 0, 1, 0, 0.5), group="b", role="mechanism", route="frc: sls_pa12", tol=tol))
        return k
    return dict(full=full(_ring(A, gap=0.030, need=0.025)), wide=full(two(0.118, 0.012)), wider=full(two(0.150, 0.030)))


@case("a material code that does not exist, a heavy metal closeout, and a wall under what its casting alloy fills",
      unknown=["unknown material"], closeout=["closeout"], alloy=["wall"], alloy_ok=[])
def wrong_material(A, w):
    try:
        part(A, "M-01", "Block", "UNOBTAINIUM", "cnc_mill", A.box(0, 1, 0, 1, 0, 1)); r = dict(raised="")
    except ValueError as e:
        r = dict(raised=str(e))
    c = lambda mat, wall: full(part(A, "M-03", "Housing", mat, "die_cast", cover(A, wall=wall), role="structure", sf=2.2, pull=(0, 0, 1)))   # noqa: E731
    return dict(unknown=r, closeout=full(part(A, "M-02", "Guard", "FE", "cnc_mill", plate(A), role="closeout", tool_axes=((0, 0, 1),))),
                alloy=c("AL", 0.030), alloy_ok=c("ZN", 0.030))       # least wall 0.040 in aluminum, 0.015 in zinc


@case("a missing part: a traced function, a carried-over part, an interface body", traced=["FUNCTIONS"], inherited=["missing"], interface=["INTERFACE"],
      moved=["SERVICE"])
def missing_component(A, w):
    a = good(A, gear=False); a.trace("F1", ["Q-01", "Q-99"], "plate and brace")
    b = good(A, gear=False); b.require(inherit={"Q-98": ("bolt pattern",)})
    c = good(A, gear=False); c.interface("frame", "Q-97", [(1.16, 1.16, 0.1, 0.24, (0, 0, 1))])
    d = good(A, gear=False); d.removal("lift the battery", ["Q-96"], [(0, 0, 2.0)], why="service")
    out = {}
    for k, m in (("traced", a), ("inherited", b), ("interface", c), ("moved", d)):
        try:
            out[k] = full(m)
        except Exception as e:
            out[k] = dict(raised=f"SERVICE: {type(e).__name__}: {e}")
    return out


@case("over the mass budget", full=["MASS"])
def excess_weight(A, w):
    return dict(full=full(good(A, t=0.25, cap=0.7)))


@case("a safety factor under 1, and a gear tooth overloaded", part=["safety factor"], tooth=["MESH"])
def low_safety_factor(A, w):
    m = good(A, gear=False); m.get("Q-01").sf = 0.94
    return dict(part=full(m), tooth=full(good(A, t1=900.0)))


def _step(A, path, hole):
    from build123d import export_step, Unit
    s = A.box(0, 1, 0, 1, 0, 1) - A.cyl(hole, 0.5, 0.1, -1, 2)
    export_step(s, path, unit=Unit.IN)
    return path


@case("a vendor part cut after loading, and a vendor file replaced by one of another shape and the same volume (working check with its cache)",
      cut=["vendor part changed"], before=[], swapped=["overlap"])
def vendor_changed(A, w):
    f = _step(A, os.path.join(w, "motor.step"), 0.3)
    v = A.vendor_step(f); v = v[0] if isinstance(v, tuple) else v
    def mod(shape):
        m = A.Module("vend"); m.require(challenges=CH, functions={}, deleted={"x": dict(why="1 less part", added_back=False)})
        m.add(A.Part("V-01", "Motor", "AL", "bought", shape.solids()[0], src="vendor STEP motor.step", vendor="Example"))
        m.add(A.Part("V-02", "Pin", "FE", "bought", A.cyl(0.3, 0.5, 0.09, -0.1, 1.1), src="catalog pin", vendor="Example"))
        return m
    p = os.path.join(w, "c.json")
    r = dict(cut=full(mod(v - A.box(0.8, 1.1, -0.1, 0.2, -0.1, 1.1))), before=changed(mod(v), p))
    os.remove(f); _step(A, f, 0.7)
    v2 = A.vendor_step(f); v2 = v2[0] if isinstance(v2, tuple) else v2
    r["swapped"] = changed(mod(v2), p)
    return r


@case("a part moved, its shape unchanged: 0.05 into its neighbour, 1e-3 past a running gap", before=[], into=["overlap"], gap_before=[], gap=["clearance"])
def placement(A, w):
    from build123d import Pos
    p, q = os.path.join(w, "c.json"), os.path.join(w, "d.json")
    r = dict(before=changed(good(A, gear=False), p))
    m = good(A, gear=False); c = m.get("Q-41"); c.shape = (Pos(0, 0, -0.70) * c.shape).solids()[0]
    r["into"] = changed(m, p)
    r["gap_before"] = changed(_ring(A, 0.030, 0.0195), q)
    n = _ring(A, 0.030, 0.0195); s = n.get("R-01"); s.shape = (Pos(0.001, 0, 0) * s.shape).solids()[0]
    r["gap"] = changed(n, q)
    return r


STALE = '''
import sys, json
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, ".")
import aigineer as A, helper, sect
import spec as S
S.C = A.track(S.C, "S.C") if "path" in A.track.__code__.co_varnames[:2] else A.track(S.C)
'''


@case("the part cache after an edit to a helper module, to a SPEC number, and to a value a closure holds",
      first=["1.0", "0.25", "0.8"], helper=["0.75"], spec=["0.5"], closure=["0.9"])
def stale_part_cache(A, w):
    """a cached part function is run, one input is edited, and it is run again in a new process: the volume must follow"""
    import subprocess, sys
    lib = os.path.dirname(os.path.dirname(os.path.abspath(A.__file__)))
    open(os.path.join(w, "spec.py"), "w").write("C = dict(t=0.25)\n")
    open(os.path.join(w, "helper.py"), "w").write("SIDE = 1.0\ndef side():\n    return SIDE\n")
    open(os.path.join(w, "sect.py"), "w").write(
        "import helper, spec, aigineer as A\nS = A.track(spec) if len(A.track.__code__.co_varnames) else spec\n"
        "@A.part_cache\ndef by_helper():\n    return A.box(0, helper.side(), 0, 1, 0, 1).solids()[0]\n"
        "@A.part_cache\ndef by_spec():\n    return A.box(0, 1, 0, 1, 0, S.C['t']).solids()[0]\n"
        "def make(k):\n    @A.part_cache\n    def by_closure():\n        return A.box(0, k[0], 0, 1, 0, 1).solids()[0]\n    return by_closure\n"
        "import json, os\nK = json.load(open('k.json'))\nby_closure = make(K)\n")
    json.dump([0.8], open(os.path.join(w, "k.json"), "w"))
    run = "import sys; sys.path[:0] = [%r, '.']; import sect; print('VOL', *[round(getattr(sect, f)().volume, 6) for f in ('by_helper', 'by_spec', 'by_closure')])" % lib
    def go():
        e = dict(os.environ, AIGINEER_CACHE=os.path.join(w, "cache"), PYTHONDONTWRITEBYTECODE="1")
        o = subprocess.run([sys.executable, "-c", run], cwd=w, capture_output=True, text=True, env=e)
        l = [x for x in o.stdout.splitlines() if x.startswith("VOL")]
        return l[0].split()[1:] if l else [o.stderr[-300:]] * 3
    r = dict(first=dict(raised=" ".join(go())))
    open(os.path.join(w, "helper.py"), "w").write("SIDE = 0.75\ndef side():\n    return SIDE\n")
    open(os.path.join(w, "spec.py"), "w").write("C = dict(t=0.5)\n")
    json.dump([0.9], open(os.path.join(w, "k.json"), "w"))
    v = go()
    r.update(helper=dict(raised=v[0]), spec=dict(raised=v[1]), closure=dict(raised=v[2]))
    return r


@case("a check cache cut off half way, and one written by other rules: both are thrown away and the defect is still found",
      cut=["overlap"], other=["overlap"])
def stale_check_cache(A, w):
    p = os.path.join(w, "c.json")
    changed(_no_allow(good(A, gear=False)), p)
    t = open(p).read()
    bad = lambda: _bad(A)                              # noqa: E731
    open(p, "w").write(t[:len(t) // 2]); r = dict(cut=changed(bad(), p))
    d = json.loads(t); d["lib"] = "something else"; json.dump(d, open(p, "w")); r["other"] = changed(bad(), p)
    return r


def _bad(A):
    m = _no_allow(good(A, gear=False)); m.get("Q-01").shape = plate(A, 1.30)
    return m


# ------------------------------------------------------------------ what must be found, step by step
def found(r):
    """{(check, part or parts, kind)} of everything that fails in a result"""
    if "raised" in r:
        return {("raised",)} if r["raised"] else set()
    f = {(p["kind"], *sorted((p["a"].split()[0], p["b"].split()[0]))) for p in r["problems"]}
    return f | {("quality", k, x) for k, v in r["quality"].items() for x in v}


RAW = "unbroken exterior corners"                      # sharp test blocks: flagged on purpose, by both copies
CORNER = "sharp inside corner"
PINS = ["Q-10", "Q-11", "Q-12", "Q-13"]


def _pin(d_pin, d_hole, t=0.25, r=0.115, R=0.12):
    """steel left in the plate when a pin of radius r stands d inches off a hole of radius R, both on the diagonal: worked by hand"""
    d = abs(d_hole - d_pin) * math.sqrt(2)
    if d >= r + R:
        both = 0.0
    elif d <= R - r:
        both = math.pi * r * r
    else:
        a, b = (d * d + r * r - R * R) / (2 * d * r), (d * d + R * R - r * r) / (2 * d * R)
        both = r * r * math.acos(a) + R * R * math.acos(b) - 0.5 * math.sqrt((-d + r + R) * (d + r - R) * (d - r + R) * (d + r + R))
    return (math.pi * r * r - both) * t


def _pins(d_pin, d_hole):
    return [("overlap", "Q-01", p, _pin(d_pin, d_hole)) for p in PINS]


# Everything a sound gate reports for each step, and nothing else. Written from how each design was broken:
#   (kind, part, part, number)      a clearance problem; the number is the overlap in cubic inches or the worst-case gap, from the drawing
#   (part or check, text)           a failure on a part or a check, by words it must hold
FINDS = {
    ("symmetric_holes_full", "full"): _pins(1.16, 1.38),
    ("symmetric_holes_cached", "after"): lambda: _pins(*(PAIR or (0.94, 1.00))),
    # a 19 mm race in a bore 0.004 in small in radius, 0.19 in long
    ("bearing_fit", "bore"): [("overlap", "B-01", "B-02", math.pi * ((9.5 / 25.4) ** 2 - (9.5 / 25.4 - 0.004) ** 2) * 0.19)],
    ("bearing_fit", "stack"): [("STACKS", "race in bore")],
    ("gear_interference", "close"): [("MESH", "centers 1.5700 apart"), ("overlap", "Q-21", "Q-22", None)],      # the layout and the drawn teeth both say so
    ("gear_interference", "far"): [("MESH", "centers 1.6600 apart")],
    ("gear_interference", "phase"): [("overlap", "Q-21", "Q-22", None)],
    ("thin_material", "milled"): [("T-01", "thin wall 0.012"), ("T-01", RAW)],
    ("thin_material", "molded"): [("T-02", "thin wall 0.018"), ("T-02", "wall 0.018 under the 0.04"), ("T-02", RAW)],
    ("bad_draft", "mold"): [("D-01", "8 wall(s), 11.44 sq in, under 0.5 deg draft"), ("D-01", CORNER), ("D-01", RAW)],
    ("bad_draft", "cast"): [("D-02", "8 wall(s), 11.44 sq in, have no draft"), ("D-02", CORNER), ("D-02", RAW)],
    # a slot 1.0 long and 0.15 high through one wall: a roof and a floor across the pull, two square ends, a thinned edge
    ("bad_draft", "under"): [("D-03", "2 face(s) can't be reached along the pull (undercut)"), ("D-03", "under 0.5 deg draft"), ("D-03", CORNER),
                             ("D-03", "under the 0.04 least"), ("D-03", RAW)],
    # the cover's inside top is at 1.5, the post starts at 1.9 inside its 1.6 outside height: contact is at 0.30, the next 0.05 step cuts
    ("blocked_service", "post"): [("SERVICE", "lift the cover: Q-41 hit Q-51 after moving (0.00, 0.00, 0.35)")],
    # the wall's inside face is at -1.30, the shaft's edge at -0.99
    ("blocked_service", "side"): [("SERVICE", "slide the cover out: Q-41 hit Q-31 after moving (0.35, 0.00, 0.00)")],
    ("tolerance_collision", "full"): [("clearance", "R-01", "R-02", 0.030 - 2 * 0.005)],
    ("tolerance_collision", "wide"): [("clearance", "W-01", "W-02", 0.118 - 2 * 0.012), ("W-01", RAW), ("W-02", RAW)],
    ("tolerance_collision", "wider"): [("clearance", "W-01", "W-02", 0.150 - 2 * 0.030), ("W-01", RAW), ("W-02", RAW)],
    ("wrong_material", "closeout"): [("M-02", "closeout is heavy metal")],
    ("wrong_material", "alloy"): [("M-03", "wall 0.030"), ("M-03", RAW)],
    ("wrong_material", "alloy_ok"): [("M-03", RAW)],
    ("missing_component", "traced"): [("FUNCTIONS", "Q-99")],
    ("missing_component", "inherited"): [("Q-98", "is missing"), ("ASSUMPTIONS", "Q-98 is carried over with no challenge row")],
    ("missing_component", "interface"): [("INTERFACE", "body Q-97 missing")],
    ("missing_component", "moved"): [("SERVICE", "lift the battery: moves Q-96")],
    ("excess_weight", "full"): [("MASS", "over the budget 0.7 lb")],
    ("low_safety_factor", "part"): [("Q-01", "safety factor 0.94 under 1.0")],
    ("low_safety_factor", "tooth"): [("MESH", "tooth bending SF 0.15 under 1"), ("MESH", "tooth contact SF 0.17 under 1")],
    ("vendor_changed", "cut"): [("V-01", "vendor part changed")],
    # the pin stands at 0.3, the new part's hole at 0.7: the whole pin is in metal for 1.0 in
    ("vendor_changed", "swapped"): [("overlap", "V-01", "V-02", math.pi * 0.09 ** 2)],
    # down 0.70 the rim is at 0.20, 0.05 into the plate and 0.10 into the pins
    ("placement", "into"): [("overlap", "Q-01", "Q-41", None)] + [("overlap", p, "Q-41", None) for p in PINS] + [("SERVICE", "lift the cover: Q-41 hit Q-10")],
    ("placement", "gap"): [("clearance", "R-01", "R-02", 0.029 - 2 * 0.005)],
    ("stale_check_cache", "cut"): _pins(1.16, 1.30),
    ("stale_check_cache", "other"): _pins(1.16, 1.30),
}

# Steps where the original says something else, and why it is the original that is wrong. Nothing else may differ.
CORRECTED = {
    ("symmetric_holes_cached", "after"): "two plates shared one fingerprint, so an old clear result was used",
    ("tolerance_collision", "wide"): "the pair was dropped on its nominal gap before the tolerances were counted",
    ("tolerance_collision", "wider"): "the pair was dropped on its nominal gap before the tolerances were counted",
    ("missing_component", "moved"): "a service step that moves a part that isn't there passed (its own commit: this changes what passes)",
    ("stale_part_cache", "helper"): "a saved part was used after the helper module it calls had changed",
    ("stale_part_cache", "closure"): "a saved part was used after a value its function holds had changed",
}


def _is(want, got):
    if len(want) == 4:
        return got[:3] == want[:3] and (want[3] is None or abs(got[3] - want[3]) <= max(1.1e-4, 0.002 * want[3]))
    return got[0] == "quality" and got[1] == want[0] and want[1] in got[2]


def found(r):
    """everything that fails in a result, as plain rows"""
    f = [(p["kind"], *sorted((p["a"].split()[0], p["b"].split()[0])), p["vol_in3"] if p["kind"] == "overlap" else p["worst"]) for p in r["problems"]]
    return f + [("quality", k, x) for k, v in r["quality"].items() for x in v]


def wrong(name, step, r):
    """"" if a result is what the case needs, else why not: a finding that is missing, or one that has no business there."""
    if r is None:
        return "no result"
    need = EXPECT[name][step]
    if "raised" in r:
        miss = [x for x in need if x not in r["raised"]]
        return f"does not say {miss}: {r['raised'][:120]}" if miss else ""
    want = FINDS.get((name, step), [])
    want, got = want() if callable(want) else want, found(r)
    miss = [w for w in want if not any(_is(w, g) for g in got)] + ([f"no finding is listed for this step, which needs {need}"] if need and not want else [])
    more = [g for g in got if not any(_is(w, g) for w in want)]
    return "; ".join(([f"does not report {miss}"] if miss else []) + ([f"also reports {str(more)[:300]}"] if more else []))
