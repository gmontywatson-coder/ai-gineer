"""Regressions for the independent audit's findings, one per finding or more. Each was written to fail on the copy that was audited.
python3 test_audit.py --lib <plugin>/skills/ai-gineer/lib [name ...]"""
import json, math, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_support import main                     # noqa: E402  (the same one-process-per-test runner)
T = {}


def test(f):
    T[f.__name__] = f
    return f


def _box(A, x0, x1, pn, group, tol=0.0, **k):
    return A.Part(pn, pn, "AL", "cnc_mill", A.box(x0, x1, 0, 1, 0, 1).solids()[0], group=group, tol=tol, role="mechanism", **k)


# ------------------------------------------------------------------ 1. a service step that names a part that isn't there
@test
def f1_missing_moved_part_blocks(A, C):
    m = C.good(A, gear=False); m.removal("lift the battery", ["Q-96"], [(0, 0, 2.0)])
    s = C.full(m)["quality"].get("SERVICE", [])
    assert any("Q-96" in x and "lift the battery" in x for x in s), s


@test
def f1_mixed_list_blocks_and_still_sweeps(A, C):
    m = C.good(A, gear=False); m.add(A.Part("Q-51", "Sensor post", "FE", "bought", A.cyl(0, 0, 0.1, 1.9, 2.5), src="catalog post"))
    m.removals = []; m.removal("lift the cover", ["Q-41", "Q-95"], [(0, 0, 2.0)])
    r = C.full(m); s = r["quality"].get("SERVICE", [])
    assert any("Q-95" in x and "lift the cover" in x for x in s), s          # the absent one is named
    assert any("Q-51" in x for x in s), s                                    # and the present one is still swept
    assert r["service"]["lift the cover"] is False
    m = C.good(A, gear=False); m.motion("shift", ["Q-94"], [(0, 0, 1.0)])     # a motion is the same kind of step
    assert "Q-94" in json.dumps(C.full(m)["quality"].get("SERVICE", []))
    m = C.good(A, gear=False); m.removal("lift the battery", ["Q-96"], [(0, 0, 2.0)])
    assert "Q-96" in json.dumps(m.package_check().get("SERVICE", []))


# ------------------------------------------------------------------ 2. what is on disk is what was checked
def _export(A, C, m=None, out="out"):
    m = m or C.good(A, gear=False)
    return m.export(out, previews=False)


@test
def f2_damaged_step_is_replaced(A, C):
    root = _export(A, C)[0]; f = os.path.join(root, "parts", "Q-01_Base-plate_AL.step"); good = os.path.getsize(f)
    open(f, "wb").write(b"BAD")
    root = _export(A, C)[0]
    assert os.path.getsize(f) == good, f"{os.path.getsize(f)} bytes left"


@test
def f2_missing_and_obsolete_steps(A, C):
    root = _export(A, C)[0]; P = os.path.join(root, "parts"); names = set(os.listdir(P))
    os.remove(os.path.join(P, "Q-01_Base-plate_AL.step"))
    open(os.path.join(P, "Q-77_Old-bracket_AL.step"), "w").write("left from a deleted part")
    root = _export(A, C)[0]
    assert set(os.listdir(P)) == names, set(os.listdir(P)) ^ names


@test
def f2_unreadable_write_is_caught(A, C):
    """the writer reports success and the file is wrong: nothing is published and the last good release stays whole"""
    import aigineer.parts as P
    root = _export(A, C)[0]; before = _tree(root); real = P.export_step
    for bad in ("truncated", "wrong part", "nothing"):
        def broken(s, path, **k):
            r = real(C.plate(A, 1.16) if bad == "wrong part" and "Q-01" in str(path) else s, path, **k)    # wrong: the holes 0.01 off
            if "Q-01" in str(path):
                d = open(path, "rb").read()
                open(path, "wb").write(d[:len(d) // 2] if bad == "truncated" else b"" if bad == "nothing" else d)
            return r
        P.export_step = broken
        m = C.good(A, gear=False); m.get("Q-01").shape = C.plate(A, 1.17)         # a changed part, so its file is written
        try:
            m.export("out", previews=False)
        except Exception as e:
            assert "Q-01" in str(e), (bad, repr(e)[:300])
        else:
            raise AssertionError(f"a {bad} STEP was published")
        finally:
            P.export_step = real
        assert _tree(root) == before, f"{bad}: the last good release was touched"


@test
def f2_interrupted_export_keeps_the_last_release(A, C):
    import subprocess
    root = _export(A, C)[0]; before = _tree(root)
    for where in ("_measure_all", "mass_report", "quality"):
        code = f"""
import os, sys; sys.path[:0] = [{os.path.dirname(os.path.dirname(A.__file__))!r}, {HERE!r}]
import aigineer as A, cases as C, aigineer.parts as P
m = C._no_allow(C.good(A, gear=False)); m.get('Q-01').shape = C.plate(A, 1.30)
setattr(P.Module, {where!r}, lambda self, *a, **k: os._exit(9))
m.export('out', previews=False)
"""
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        assert r.returncode == 9, r.stderr[-400:]
        assert _tree(root) == before, f"stopped in {where}: the last good release changed"
    root2, _, chk, _ = _export(A, C)
    now = _tree(root); assert root2 == root and not chk and set(now) == set(before)
    assert all(now[k] == before[k] for k in now if k.startswith("parts") or k in ("BOM.csv", "check.json")), [k for k in now if now[k] != before[k]]
    assert not [x for x in os.listdir("out") if "stag" in x], os.listdir("out")


@test
def f2_release_can_be_verified_later(A, C):
    from aigineer import release
    root = _export(A, C)[0]
    assert release.verify(root) == []
    f = os.path.join(root, "parts", "Q-01_Base-plate_AL.step"); d = bytearray(open(f, "rb").read()); d[len(d) // 2] ^= 1; open(f, "wb").write(d)
    assert any("Q-01" in x for x in release.verify(root))
    os.remove(f); assert any("Q-01" in x for x in release.verify(root))


@test
def f2_project_files_beside_the_release_are_kept(A, C):
    root = _export(A, C)[0]; os.makedirs(os.path.join(root, "photos")); open(os.path.join(root, "photos", "a.txt"), "w").write("mine")
    root = _export(A, C)[0]
    assert open(os.path.join(root, "photos", "a.txt")).read() == "mine"


def _tree(root):
    import hashlib
    skip = ("PERFORMANCE.md", "performance.json")            # these hold times
    return {os.path.relpath(os.path.join(d, f), root): hashlib.sha256(b"".join(
        x for x in open(os.path.join(d, f), "rb") if b"FILE_NAME" not in x)).hexdigest() for d, _, fs in os.walk(root) for f in fs if f not in skip}


# ------------------------------------------------------------------ 3. a saved result is only good for the way it was measured
def _modes(m, path, **k):
    s = m.check_changed(path, **k)[2]
    return s.get("pairs_measured", 0) + s.get("pairs_rough", 0), s.get("pairs_reused", 0)


@test
def f3_audit_run_reuses_nothing(A, C):
    mk = lambda: C._no_allow(C.good(A, gear=False))      # noqa: E731
    n, r = _modes(mk(), "c.json"); assert r == 0 and n >= 4, (n, r)
    n2, r2 = _modes(mk(), "c.json"); assert (n2, r2) == (0, n), (n2, r2)
    os.environ["AIGINEER_FULL_DISTANCE"] = "1"
    n3, r3 = _modes(mk(), "c.json"); assert (n3, r3) == (n, 0), f"{n3} measured, {r3} reused in an audit run"
    n4, r4 = _modes(mk(), "c.json"); assert (n4, r4) == (n, 0), f"a second audit run reused {r4}"
    os.environ.pop("AIGINEER_FULL_DISTANCE")


@test
def f3_settings_are_part_of_validity(A, C):
    from aigineer import nearby
    mk = lambda: C._no_allow(C.good(A, gear=False))      # noqa: E731
    n, _ = _modes(mk(), "c.json")
    for name, v in (("DEFL", 0.003), ("ANG", 0.3), ("MANY", 10), ("MAX_STRAY", 0.03), ("AREA_TOL", 0.01)):
        was = getattr(nearby, name); setattr(nearby, name, v)
        got = _modes(mk(), "c.json"); setattr(nearby, name, was)
        assert got == (n, 0), f"{name} changed and {got[1]} results were reused"
        _modes(mk(), "c.json")


# ------------------------------------------------------------------ 4. a kernel object can change under a Python name
def _widen(shape, tol):
    from aigineer.kernel import cls
    cls("BRep", "BRep_Builder")().UpdateVertex(shape.vertices()[0].wrapped, tol)


@test
def f4_exact_sees_an_edit_in_place(A, C):
    from build123d import Box
    from aigineer import fingerprint as F
    a = Box(1, 1, 1); i = F.exact(a); v = F.volume(a); assert v
    _widen(a, 0.001)
    assert F.exact(a) == F.brep_digest(a) != i


@test
def f4_shared_handle(A, C):
    """two Python shapes on one kernel body: an edit through one is an edit of both"""
    from build123d import Solid
    from aigineer import fingerprint as F
    a = A.box(0, 1, 0, 1, 0, 1).solids()[0]; b = Solid(a.wrapped); i = F.exact(b); s = F.snapshot(b)
    _widen(a, 0.002)
    assert F.exact(b) != i and F.snapshot(b)[1] != s[1]


@test
def f4_working_check_sees_an_edit_in_place(A, C):
    from build123d import Pos
    m = C._no_allow(C.good(A, gear=False)); n, _ = _modes(m, "c.json")
    _widen(m.get("Q-01").shape, 0.002)
    n2, _ = _modes(m, "c.json"); assert n2 >= 4, f"only {n2} pairs measured again after the plate changed in place"
    # moved in place, by its kernel location: the pins now cut the plate
    p = m.get("Q-01").shape; p.wrapped.Location(Pos(0.05, 0, 0).wrapped)
    assert "overlap" in json.dumps(m.check_changed("c.json")[0])


@test
def f4_part_cache_argument_edited_in_place(A, C):
    from aigineer import buildcache as bc
    @A.part_cache
    def pocket(body):
        return (body - A.cyl(0.5, 0.5, 0.2, -1, 2)).solids()[0]
    b = A.box(0, 1, 0, 1, 0, 1).solids()[0]; pocket(b); pocket(b); assert (bc.STATS["built"], bc.STATS["hits"]) == (1, 1)
    _widen(b, 0.002); pocket(b); assert bc.STATS["built"] == 2, "the saved part of the old body was used"


@test
def f4_change_during_a_check_is_an_error(A, C):
    """if something edits a part while its export runs, the release would describe two designs"""
    import aigineer.parts as P
    m = C.good(A, gear=False); real = P.Module.mass_report
    def edit(self):
        r = real(self); _widen(self.get("Q-01").shape, 0.003); return r
    P.Module.mass_report = edit
    try:
        m.export("out", previews=False)
    except Exception as e:
        assert "Q-01" in str(e), repr(e)
    else:
        raise AssertionError("published")
    finally:
        P.Module.mass_report = real


@test
def f4_writing_files_leaves_the_parts_alone(A, C):
    """the kernel's STEP writer adds trim curves to some solids it writes: it gets a copy, never the part"""
    import aigineer.parts as P
    real = P.export_step
    def edits(s, path, **k):
        for x in s.solids():
            _widen(x, 0.004)
        return real(s, path, **k)
    P.export_step = edits
    m = C.good(A, gear=False); before = [A.fingerprint.brep_digest(p.shape) for p in m.parts]
    root = m.export("out", simple=True, previews=False)[0]
    assert [A.fingerprint.brep_digest(p.shape) for p in m.parts] == before
    from aigineer import release
    assert release.verify(root) == []


# ------------------------------------------------------------------ 5. the mesh screen only advises
def _verdict(A, a, b, need, ta=0.0, tb=0.0, mode="full"):
    m = A.Module("two"); m.rules = {("X-1", "X-2"): need}
    for pn, s, g, t in (("X-1", a, "a", ta), ("X-2", b, "b", tb)):
        m.add(A.Part(pn, pn, "AL", "cnc_mill", s.solids()[0], group=g, tol=t, role="mechanism"))
    return m.check(mode=mode)


@test
def f5_release_check_measures_whole_solids(A, C):
    from aigineer import nearby
    used = []; real = nearby._mesh
    nearby._mesh = lambda s: used.append(1) or real(s)
    os.environ["AIGINEER_WORKERS"] = "1"
    m = C._no_allow(C.good(A, gear=False)); m.realize()
    m._timing = []; m.check(); hows = {o for x in m._timing for o in x["parts"]}
    assert "exact distance" in hows and "near faces" not in hows and not used, hows


@test
def f5_nothing_is_shared_between_workers(A, C):
    from aigineer import nearby
    assert not getattr(nearby, "SHARE", None) and "SHARE" not in open(nearby.__file__).read()


@test
def f5_boxes_that_exclude_a_pair_hold_the_solid(A, C):
    """the only thing a release check skips a pair on: a box that must contain every point of the part"""
    import random
    from aigineer import bounds
    R = random.Random(1)
    for name, s in _curved(A).items():
        b = bounds.box(s); assert b, name
        for f in s.faces():
            for _ in range(60):
                p = f.position_at(R.random(), R.random())
                if f.distance_to(p) < 1e-6:
                    q = (p.X, p.Y, p.Z); assert all(b[i] - 1e-9 <= q[i] <= b[i + 3] + 1e-9 for i in range(3)), (name, q, b)
        for e in s.edges():
            for k in range(25):
                p = e.position_at(k / 24); q = (p.X, p.Y, p.Z)
                assert all(b[i] - 1e-9 <= q[i] <= b[i + 3] + 1e-9 for i in range(3)), (name, q, b)


def _curved(A):
    """shapes whose faces are curved, thin, trimmed or swept, in awkward positions"""
    from build123d import (Axis, BuildLine, BuildPart, BuildSketch, Ellipse, Line, Plane, Pos, Rot, Solid, Spline, Sphere, Torus, Cone, add,
                           extrude, fillet, loft, make_face, revolve, sweep, RectangleRounded, Wire, Circle, Edge)
    out = {"ball": Sphere(0.7), "ring": Torus(1.0, 0.012), "cone": Rot(20, 35, 10) * Cone(0.8, 0.1, 1.2)}
    out["thin sleeve"] = Rot(33, 12, 0) * (A.cyl(0, 0, 1.0, 0, 1) - A.cyl(0, 0, 0.99, -1, 2))
    with BuildPart() as v:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                s = Spline((0.5, 0), (0.9, 0.4), (0.45, 0.8), (0.8, 1.2)); Line(s @ 1, (0, 1.2)); Line((0, 1.2), (0, 0)); Line((0, 0), (0.5, 0))
            make_face()
        revolve(axis=Axis.Z)
    out["vase"] = Rot(15, 50, 5) * v.part
    with BuildPart() as w:
        with BuildSketch():
            with BuildLine():
                a = Spline((0, 0), (0.5, 0.35), (1.0, -0.2), (1.5, 0.1)); b = Spline((1.5, 0.13), (1.0, -0.17), (0.5, 0.38), (0, 0.03))
                Line(a @ 1, b @ 0); Line(b @ 1, a @ 0)
            make_face()
        extrude(amount=0.6)
    out["thin wave"] = Rot(40, 10, 25) * w.part
    with BuildPart() as l:
        with BuildSketch(): Ellipse(0.8, 0.3)
        with BuildSketch(Plane.XY.offset(0.9)): RectangleRounded(0.5, 1.1, 0.2)
        loft()
    out["loft"] = Rot(5, 60, 0) * l.part
    k = A.box(0, 1, 0, 1, 0, 1) - A.cyl(1.0, 0.5, 0.45, -1, 2); out["trimmed and rounded"] = fillet(k.edges().filter_by(Axis.Y), 0.1)
    return {k: v.solids()[0] for k, v in out.items()}


@test
def f5_curved_thin_and_tangent(A, C):
    """hard places for a mesh, judged by the whole-solid measure, by the screen and by what the geometry must give"""
    from build123d import Pos, Rot
    def ball(r, x): return Pos(x, 0, 0) * __import__("build123d").Sphere(r)
    T_ = [("ball on ball, 0.0995", ball(1.0, 0), ball(0.5, 1.5995), 0.1, 0, 0, "clearance"),
          ("ball on ball, 0.1005", ball(1.0, 0), ball(0.5, 1.6005), 0.1, 0, 0, None),
          ("ball on ball, 0.1005 with 0.001 of tolerance", ball(1.0, 0), ball(0.5, 1.6005), 0.1, 0.0005, 0.0005, "clearance"),
          ("rod touching a plate", A.cyl(0, 0, 0.5, 0, 1), A.box(0.5, 0.6, -1, 1, 0, 1), 0.05, 0, 0, "clearance"),
          ("rod inside a thin sleeve, 0.0195 gap", A.cyl(0, 0, 0.9705, 0, 1), A.ann(0, 0, 1.0, 0.99, 0, 1), 0.02, 0, 0, "clearance"),
          ("rod inside a thin sleeve, 0.0205 gap", A.cyl(0, 0, 0.9695, 0, 1), A.ann(0, 0, 1.0, 0.99, 0, 1), 0.02, 0, 0, None),
          ("thin sleeve whole inside a block", A.box(-2, 2, -2, 2, -1, 2), A.ann(0, 0, 1.0, 0.99, 0, 1), 0.02, 0, 0, "overlap"),
          ("blade edge 0.0003 into a ball", ball(1.0, 0), A.box(0.9997, 1.4, -0.002, 0.002, -0.002, 0.002), 0.02, 0, 0, "touch"),
          ("0.0300 gap, need 0.030", A.box(0, 1, 0, 1, 0, 1), A.box(1.0301, 2, 0, 1, 0, 1), 0.03, 0, 0, None),
          ("0.0299 gap, need 0.030", A.box(0, 1, 0, 1, 0, 1), A.box(1.0299, 2, 0, 1, 0, 1), 0.03, 0, 0, "clearance")]
    bad = []
    for n, a, b, need, ta, tb, want in T_:
        for r in (Rot(0, 0, 0), Rot(17, 31, 47)):
            f, s = _verdict(A, r * a, r * b, need, ta, tb), _verdict(A, r * a, r * b, need, ta, tb, mode="screen")
            k = f[0]["kind"] if f else None
            if (k != want if want != "touch" else k is None) or f != s:
                bad.append((n, want, f, s))
    assert not bad, bad


@test
def f5_remeshing_does_not_change_an_answer(A, C):
    a = _curved(A)["vase"]; from build123d import Pos
    b = Pos(1.0, 0.9, 0.3) * _curved(A)["thin wave"]; seen = set()
    for d in (0.5, 0.05, 0.001):
        a.tessellate(d, 1.0); b.tessellate(d, 1.0)
        for mode in ("full", "screen"):
            seen.add(json.dumps([{k: v for k, v in x.items() if k not in "ab"} for x in _verdict(A, a, b, 0.6, mode=mode)]))
    assert len(seen) == 1, seen


# ------------------------------------------------------------------ 6. the tests can fail
@test
def f6_compare_refuses(A, C):
    """a comparison passes only when every expected step is there, is right, and any difference is one that was declared"""
    import compare
    base = {n: dict(steps={s: _shaped(C, n, s, "new") for s in C.EXPECT[n]}, exit=0) for n in C.CASES}
    old = {n: dict(steps={s: _shaped(C, n, s, "old") for s in C.EXPECT[n]}, exit=0) for n in C.CASES}
    dump = lambda d, f: json.dump(d, open(f, "w"))       # noqa: E731
    dump(old, "o.json"); dump(base, "n.json"); assert compare.main("o.json", "n.json", quiet=True) == [], compare.main("o.json", "n.json", quiet=True)
    n0 = next(iter(C.CASES)); s0 = next(iter(C.EXPECT[n0])); D = "symmetric_holes_full"
    def broke(f):
        import copy
        d = copy.deepcopy(base); f(d); dump(d, "n.json"); return compare.main("o.json", "n.json", quiet=True)
    assert broke(lambda d: d.pop(n0)), "a missing case passed"
    assert broke(lambda d: d[n0]["steps"].pop(s0)), "a missing step passed"
    assert broke(lambda d: d[n0].update(exit=1)), "a crashed case passed"
    assert broke(lambda d: d[n0].update(timeout=True)), "a case that ran out of time passed"
    assert broke(lambda d: d.update(made_up=dict(steps={}, exit=0))), "an unknown case passed"
    assert broke(lambda d: d[D]["steps"]["full"].update(problems=[])), "a lost defect passed"
    assert broke(lambda d: d[D]["steps"]["full"]["problems"][0].update(vol_in3=9.9)), "another number passed"
    assert broke(lambda d: d[D]["steps"]["full"]["problems"][0].update(a="Q-02 Other_AL")), "another part passed"
    def soften(d):
        q = d["thin_material"]["steps"]["milled"]; q["review"], q["quality"] = q["quality"], {}
    assert broke(soften), "a failure turned into a review passed"

    o2 = json.loads(json.dumps(old)); o2[D]["steps"]["full"]["problems"] = []; dump(o2, "o2.json"); dump(o2, "n2.json")
    assert compare.main("o2.json", "n2.json", quiet=True), "a defect both copies miss passed"


def _shaped(C, n, s, who):
    """a result with the content the case needs, for the comparison's own test"""
    r = dict(problems=[], quality={}, review={}, service={}, mass=1.0, cg=[0, 0, 0], box={}, volumes={"X": 1.0})
    if (n, s) not in C.FINDS and (C.EXPECT[n][s] or (n, s) in C.CORRECTED):
        return dict(raised="" if who == "old" and (n, s) in C.CORRECTED else " ".join(C.EXPECT[n][s]))
    want = C.FINDS.get((n, s), [])
    for w in [] if who == "old" and (n, s) in C.CORRECTED else want() if callable(want) else want:
        if len(w) == 4:
            v = w[3] if w[3] is not None else 0.1
            r["problems"].append(dict(a=w[1] + " Part_AL", b=w[2] + " Part_FE", kind=w[0], **(dict(vol_in3=v) if w[0] == "overlap" else dict(worst=v, nominal=v, need=1))))
        else:
            r["quality"].setdefault(w[0], []).append("why: " + w[1])
    return r


@test
def f6_run_reports_crash_and_timeout(A, C):
    import subprocess
    lib = os.path.dirname(os.path.dirname(A.__file__)); e = dict(os.environ, QUAL_TEST_FAULT="exit:tolerance_collision", PYTHONPATH="")
    go = lambda e, *x: subprocess.run([sys.executable, os.path.join(HERE, "run.py"), "--lib", lib, "--out", "r.json", "--only", "tolerance_collision", *x],   # noqa: E731
                                      capture_output=True, text=True, env=e)
    r = go(e); d = json.load(open("r.json"))["tolerance_collision"]; assert r.returncode and d["exit"], (r.returncode, d)
    r = go(dict(e, QUAL_TEST_FAULT="hang:tolerance_collision"), "--timeout", "15"); d = json.load(open("r.json"))["tolerance_collision"]
    assert r.returncode and d.get("timeout"), (r.returncode, d)
    r = go({k: v for k, v in e.items() if k != "QUAL_TEST_FAULT"}); assert r.returncode == 0, r.stdout[-400:]


@test
def f6_one_worker_is_as_strict(A, C):
    """a check that dies, hangs or raises blocks the verdict with a single worker too"""
    from aigineer.checkrun import CheckIncomplete
    os.environ["AIGINEER_WORKERS"] = "1"; os.environ["AIGINEER_UNIT_TIMEOUT"] = "8"
    for k in ("die", "hang", "error"):
        os.environ["AIGINEER_TEST_FAULT"] = f"{k}:Q-41"
        for go in (lambda: C.full(C._no_allow(C.good(A, gear=False))), lambda: C.changed(C._no_allow(C.good(A, gear=False)), f"{k}.json")):
            try:
                go()
            except CheckIncomplete as e:
                assert "Q-41" in str(e), e
            else:
                raise AssertionError(f"{k}: a verdict came out")
    os.environ.pop("AIGINEER_TEST_FAULT")


# ------------------------------------------------------------------ 7. the second look never talks a flag away
def thin_shapes(A):
    """{name: (shape, is it really under the 0.030 in limit over a real width?)}, each worked out from its own drawing"""
    from build123d import Axis, fillet
    out = {}
    for deg in (20, 28, 35, 45, 60):                   # a sharp wedge: under 0.030 for the first 0.030 / tan(angle) of its length
        out[f"wedge {deg} deg"] = A.poly_prism([(0, 0), (1.2, 0), (1.2, 0.5), (0.5 / math.tan(math.radians(deg)), 0.5)], 0, 1, smooth=False), True
        t = math.tan(math.radians(deg)); h = min(0.4, 0.9 * t)       # the same with a 0.012 land: a wall that thickens away from its edge
        out[f"land and {deg} deg"] = A.poly_prism([(0, 0), (1.2, 0), (1.2, h + 0.012), (h / t + 0.05, h + 0.012), (0.05, 0.012), (0, 0.012)], 0, 1, smooth=False), True
    # a lip 0.020 long under a 40 deg slope: 0.012 thick at its nose, 0.029 at its root
    out["lip at 40 deg"] = A.poly_prism([(0, 0), (1.2, 0), (1.2, 0.5), (0.02, 0.5), (0.02, 0.0288), (0, 0.012)], 0, 1, smooth=False), True
    tray = lambda t: A.box(-1, 1, -1, 1, 0, 0.4) - A.box(-0.7, 0.7, -0.7, 0.7, t, 1)        # noqa: E731
    def round_in(t):
        s = tray(t).solids()[0]; e = [x for x in s.edges() if abs(x.center().Z - t) < 1e-6 and max(abs(x.center().X), abs(x.center().Y)) < 0.71]
        return fillet(e, 0.1)
    out["filleted tray, 0.012 floor"] = round_in(0.012), True; out["filleted tray, 0.100 floor"] = round_in(0.1), False
    ring = lambda t: A.box(-1, 1, -1, 1, 0, 0.4) - A.ann(0, 0, 0.8, 0.5, t, 1)              # noqa: E731
    out["ring groove, 0.012 floor"] = ring(0.012), True; out["ring groove, 0.100 floor"] = ring(0.1), False       # its floor's centre is in the post
    def many(t):                                       # 21 x 21 holes: 441 bores, and a thin floor in one corner
        s = A.box(-3, 3, -3, 3, 0, 0.3)
        for i in range(21):
            s = s - [A.cyl(-2.8 + 0.25 * i, -2.8 + 0.25 * j, 0.05, -1, 1) for j in range(21)]
        return s - A.box(2.55, 2.9, 2.55, 2.9, t, 1)
    out["441 holes, 0.012 floor"] = many(0.012), True; out["441 holes, 0.100 floor"] = many(0.1), False
    return {k: (s.solids()[0], v) for k, (s, v) in out.items()}


@test
def f7_every_thin_shape_is_left_open_or_confirmed(A, C):
    """angled walls, fillets, trimmed faces, more than 400 faces: the second look confirms a thin wall or leaves it for review"""
    from aigineer.flagcheck import look
    bad = []
    for name, (s, thin) in thin_shapes(A).items():
        p = A.Part("L-01", "Block", "AL", "cnc_mill", s); r = look(p); t = r.text()
        said = any("thin wall" in w or "knife edge" in w for w, *_ in r.flags) or any("wall 0" in m or "taper" in m or "edge(s) run out" in m for m in r.missed)
        if any(v not in ("CONFIRMED", "UNRESOLVED") for _, v, _ in r.flags) or thin and not said:
            bad.append((name, t))
        if not thin and (any("thin wall" in w and v == "CONFIRMED" for w, v, _ in r.flags) or any(m.startswith("wall") for m in r.missed)):
            bad.append((name + " is sound", t))
    assert not bad, "\n\n".join(f"{n}: {t}" for n, t in bad)


@test
def f7_flagcheck_is_not_in_the_gate(A, C):
    d = os.path.dirname(A.__file__)
    for f in ("quality.py", "dfm.py", "parts.py", "checkrun.py", "__init__.py"):
        assert "flagcheck" not in open(os.path.join(d, f)).read(), f


@test
def f7_wall_limit_is_the_original(A, C):
    from aigineer import quality
    t = open(quality.__file__).read(); assert "if w and w[0] < wmin:" in t and "1e-6" not in t.split("def part_issues")[1].split("nm = part.name")[0]


# ------------------------------------------------------------------ 8. found in use: writing files for parts that aren't one plain solid
def _groups():
    """parts made of several bodies: as made, moved, turned after a move, and a moved group inside a moved group"""
    from build123d import Box, Compound, Pos, Rot
    pair = lambda: Compound(children=[Box(1, 1, 1), Pos(3, 0, 0) * Box(1, 1, 1)])
    return [pair(), Pos(-1, 0, 4) * pair(), Pos(2, 0, 9) * Rot(0, 30, 0) * (Pos(0, 5, 0) * pair()),
            Pos(4, 0, 18) * Compound(children=[Pos(1, 1, 1) * pair(), Pos(0, 0, 4) * Box(1, 2, 3)])]


@test
def f8_moved_group_is_written_where_it_is(A, C):
    from build123d import import_step
    from aigineer.parts import _copy_of
    m = A.Module("groups"); box = lambda s: [round(float(v), 6) for q in (s.bounding_box().min, s.bounding_box().max) for v in (q.X, q.Y, q.Z)]
    for n, g in enumerate(_groups()):
        c = _copy_of(g)
        assert box(c) == box(g) and len(c.solids()) == len(g.solids()), (n, box(c), box(g))
        assert not any(x.wrapped.IsPartner(y.wrapped) for x in c.solids() for y in g.solids()), f"{n}: the copy shares a body with the part"
        c2 = _copy_of(c); assert box(c2) == box(g), (n, "a copy of a copy moved")
        m.add(A.Part(f"Q-6{n}", f"Bought unit {n}", "FE", "bought", g, group=f"g{n}", src="catalog unit"))
    # a child moved after it was grouped: what is written is the body that was checked
    from build123d import Pos
    g = _groups()[1]; was = box(g); g.children[0].move(Pos(0, 0, 50)); assert box(g) == was == box(_copy_of(g)), (was, box(g), box(_copy_of(g)))
    m.add(A.Part("Q-69", "Bought unit 9", "FE", "bought", Pos(0, 0, 40) * g, group="g9", src="catalog unit"))
    before = [A.fingerprint.brep_digest(p.shape) for p in m.parts]
    root = m.export("out", previews=False)[0]
    assert [A.fingerprint.brep_digest(p.shape) for p in m.parts] == before
    for p in m.parts:
        f = [x for x in os.listdir(root + "/parts") if x.startswith(p.pn)][0]
        got = import_step(f"{root}/parts/{f}").bounding_box(); want = p.shape.bounding_box()
        assert all(abs(getattr(getattr(got, e), k) / 25.4 - getattr(getattr(want, e), k)) < 1e-5 for e in ("min", "max") for k in "XYZ"), p.pn


def _angle():
    from build123d import Axis, BuildLine, BuildPart, BuildSketch, Plane, Polyline, extrude, fillet, make_face
    with BuildPart() as b:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline((0, 0), (2, 0), (2, 0.125), (0.125, 0.125), (0.125, 1.5), (0, 1.5), close=True)
            make_face()
        extrude(amount=1)
        for at, r in ((0.125, 0.125), (0.0, 0.25)):
            fillet([e for e in b.edges().filter_by(Axis.Y) if abs(e.center().X - at) < 1e-6 and abs(e.center().Z - at) < 1e-6], r)
    return b.part.solids()[0]


@test
def f8_unfolding_leaves_a_bent_part_alone(A, C):
    from aigineer import sheetflat
    s = _angle(); was = A.fingerprint.brep_digest(s)
    fl = sheetflat.unfold(s); assert fl.ok, fl.reason
    # laid flat: both legs less the outside setbacks (radius + thickness each), plus the neutral line of a quarter turn
    long = (2 - 0.25) + (1.5 - 0.25) + math.pi / 2 * (0.125 + sheetflat.K_DEFAULT * 0.125)
    assert abs(sum(f.area for f in fl.blank.faces()) - long * 1.0) < 1e-4, (fl.blank.area, long)
    assert A.fingerprint.brep_digest(s) == was, "unfold() changed the part it was given"
    p = A.Part("Q-70", "Angle", "AL", "sheet_metal", s, group="fixed", role="structure", grade="5052-H32", note="governor: stiffness")
    sheetflat.flat_issues(p); assert A.fingerprint.brep_digest(s) == was, "flat_issues() changed the part"
    m = A.Module("bent"); m.add(p); root = m.export("out", previews=True)[0]
    assert A.fingerprint.brep_digest(s) == was
    assert sorted(x.rsplit(".", 1)[1] for x in os.listdir(root + "/flat")) == ["dxf", "png"]
    from aigineer import release
    assert release.verify(root) == []


if __name__ == "__main__":
    main(T, __file__)
