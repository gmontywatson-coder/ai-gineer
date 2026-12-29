"""Checks of the parts of the plugin that run around the gate: worker faults and recovery, export safety, background jobs,
SPEC views, neighbour snapshots, isolated rounds, build logs. python3 test_support.py --lib <plugin>/skills/ai-gineer/lib [name ...]
Each test is a process of its own. A test passes only by reaching its last line."""
import json, os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
T = {}


def test(f):
    T[f.__name__] = f
    return f


def _bad(A, C):
    m = C._no_allow(C.good(A, gear=False)); m.get("Q-01").shape = C.plate(A, 1.30)
    return m


def _strip(r):
    return json.dumps({k: v for k, v in r.items() if k != "stats"}, sort_keys=True, default=str)


@test
def workers_agree(A, C):
    """1, 2 and 4 workers, and a second run, give the same text"""
    out = set()
    for n in ("1", "2", "4", "4"):
        os.environ["AIGINEER_WORKERS"] = n; os.environ["AIGINEER_SPREAD"] = "1"
        m = C.good(A); m.workers = int(n)
        out.add(_strip(C.full(m)))
    assert len(out) == 1, "answers differ with the number of workers"


def _fault(A, C, kind, once):
    from aigineer.checkrun import CheckIncomplete
    os.environ["AIGINEER_WORKERS"] = "2"
    want = _strip(C.full(_bad(A, C)))
    f = os.path.abspath("once")
    os.environ["AIGINEER_TEST_FAULT"] = f"{kind}:Q-41" + (f":{f}" if once else "")
    os.environ["AIGINEER_UNIT_TIMEOUT"] = "6" if kind == "hang" else "600"
    try:
        got = _strip(C.full(_bad(A, C)))
    except CheckIncomplete as e:
        return want, None, str(e)
    return want, got, ""


for _k in ("die", "hang", "error"):
    def _t(A, C, k=_k):
        want, got, e = _fault(A, C, k, once=False)
        assert got is None and "Q-41" in e, f"a check that never finished gave a verdict: {got and got[:200]} {e}"
        # and a clean run afterwards, with the same cache folder, gives the full answer again
        os.environ.pop("AIGINEER_TEST_FAULT"); os.environ["AIGINEER_UNIT_TIMEOUT"] = "600"        # 6 s was for the hang, not for a busy computer
        assert _strip(C.full(_bad(A, C))) == want
    _t.__name__ = f"worker_{_k}_blocks_the_verdict"; T[_t.__name__] = _t
    if _k == "die":
        def _u(A, C, k=_k):
            want, got, e = _fault(A, C, k, once=True)
            assert got == want, f"one lost worker was not recovered: {e}"
        _u.__name__ = f"worker_{_k}_once_recovers"; T[_u.__name__] = _u


@test
def check_changed_incomplete_saves_nothing(A, C):
    from aigineer.checkrun import CheckIncomplete
    os.environ["AIGINEER_WORKERS"] = "2"
    C.changed(C._no_allow(C.good(A, gear=False)), "c.json"); before = open("c.json").read()
    os.environ["AIGINEER_TEST_FAULT"] = "error:Q-01"
    try:
        C.changed(_bad(A, C), "c.json"); raise SystemExit("gave a verdict")
    except CheckIncomplete:
        pass
    assert open("c.json").read() == before
    os.environ.pop("AIGINEER_TEST_FAULT")
    assert "overlap" in json.dumps(C.changed(_bad(A, C), "c.json")["problems"])


@test
def damaged_part_cache_is_rebuilt(A, C):
    import glob
    from aigineer import buildcache as B
    n = []
    @A.part_cache
    def block():
        n.append(1)
        return A.box(0, 1, 0, 1, 0, 1).solids()[0]
    a = block(); assert n == [1]
    f = glob.glob(os.path.join(B.CACHE_DIR, "parts", "*.bin"))[0]; d = open(f, "rb").read()
    for bad in (d[:len(d) // 2], b"", d[:-3] + b"xyz"):
        open(f, "wb").write(bad); k = len(n)
        B._MEM.clear() if hasattr(B, "_MEM") else None
        b = block()
        assert len(n) == k + 1 and abs(b.volume - 1) < 1e-9, "a damaged file was used"
        f = glob.glob(os.path.join(B.CACHE_DIR, "parts", "*.bin"))[0]


@test
def export_twice_and_interrupted(A, C):
    """export writes everything, an interrupted export changes nothing (the last release still verifies, and still says it is the
    design it was made from), and the next one is complete"""
    import hashlib
    from aigineer import release
    m = C.good(A); root, mr, chk, ch = m.export("out", previews=False)
    assert not chk
    first = json.load(open(os.path.join(root, "check.json")))
    steps = {f: hashlib.sha256(b"".join(l for l in open(os.path.join(root, "parts", f), "rb") if b"FILE_NAME" not in l)).hexdigest()
             for f in os.listdir(os.path.join(root, "parts"))}
    code = f"""
import os, sys; sys.path[:0] = [{os.path.dirname(os.path.dirname(A.__file__))!r}, {HERE!r}]
import aigineer as A, cases as C
m = C._no_allow(C.good(A)); m.get('Q-01').shape = C.plate(A, 1.30)
import aigineer.parts as P
real = P.Module._measure_all
def stop(self, *a, **k): os._exit(9)
P.Module._measure_all = stop
m.export('out', previews=False)
"""
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert r.returncode == 9, r.stderr[-500:]
    assert release.verify(root) == [] and json.load(open(os.path.join(root, "check.json"))) == first
    assert any(".staging-" in x for x in os.listdir("out")), "nothing shows that an export was cut short"
    root, mr, chk, ch = C.good(A).export("out", previews=False)
    again = json.load(open(os.path.join(root, "check.json")))
    drop = lambda d: json.dumps({k: v for k, v in d.items() if k not in ("seconds", "time", "date", "check_mode")}, sort_keys=True)   # noqa: E731
    assert drop(first) == drop(again)
    now = {f: hashlib.sha256(b"".join(l for l in open(os.path.join(root, "parts", f), "rb") if b"FILE_NAME" not in l)).hexdigest()
           for f in os.listdir(os.path.join(root, "parts"))}
    assert now == steps, [f for f in steps if now.get(f) != steps[f]]


@test
def step_round_trip(A, C):
    """the STEP a shop gets holds the part that was checked: same faces, volume and place"""
    from build123d import import_step
    m = C.good(A); root, *_ = m.export("out", previews=False)
    for p in m.parts:
        f = next(x for x in os.listdir(os.path.join(root, "parts")) if x.startswith(p.pn + "_"))
        s = import_step(os.path.join(root, "parts", f))
        k = 25.4 if abs(s.bounding_box().size.X / p.shape.bounding_box().size.X - 25.4) < 0.1 else 1.0
        assert len(s.faces()) == len(p.shape.faces()), p.pn
        assert abs(s.volume / k ** 3 - p.shape.volume) < 1e-6 * max(1, p.shape.volume), p.pn
        c, d = s.center() / k, p.shape.center()
        assert (c - d).length < 1e-5, p.pn


@test
def job_reports(A, C):
    lib = os.path.dirname(os.path.dirname(A.__file__)); e = dict(os.environ, PYTHONPATH=lib)
    def go(name, code, *o):
        return subprocess.run([sys.executable, "-m", "aigineer.job", name, *o, "--", sys.executable, "-c", code], capture_output=True, text=True, env=e)
    a = go("fine", "print('x\\n' * 5000)"); b = go("boom", "raise ValueError('no such hole')"); c = go("slow", "import time; time.sleep(60)", "--timeout", "3")
    assert a.returncode == 0 and len(a.stdout) < 2500, (a.returncode, len(a.stdout), a.stderr[-300:])
    assert b.returncode != 0 and "no such hole" in b.stdout, b.stdout[-400:]
    assert c.returncode != 0 and "INCOMPLETE" in c.stdout and "limit" in c.stdout, c.stdout[-400:]


@test
def spec_view(A, C):
    open("spec.py", "w").write("SPEC_REV = 'A'\nLIMITS = {'mass': 7.0}\nFORK = {'t': 0.25, 'w': 1.0}\nCASE = {'wall': 0.1}\nNOTES = 'long'\n")
    open("sect.py", "w").write("import aigineer as A, spec\nS = A.track(spec)\n@A.part_cache\ndef fork():\n    return A.box(0, S.FORK['w'], 0, 1, 0, S.FORK['t']).solids()[0]\n"
                               "@A.part_cache\ndef case():\n    return A.box(0, 1, 0, S.FORK['w'], 0, S.CASE['wall']).solids()[0]\n")
    sys.path.insert(0, "."); import sect
    sect.fork(); sect.case()
    from aigineer import specview as V
    t, info = V.view("spec.py", ["sect.fork"])
    assert "LIMITS" in t and "7.0" in t and "FORK.t" in t and "0.25" in t, t
    assert "CASE" in t.split("not shown here")[1] and "also read by" in t, t
    open("v.md", "w").write(t); assert not V.is_stale("v.md", "spec.py")
    open("spec.py", "a").write("X = 1\n"); assert V.is_stale("v.md", "spec.py")


@test
def neighbor_snapshots(A, C):
    from aigineer import neighbors as N
    from build123d import Pos
    def fork(dx=0.0):
        m = A.Module("fork"); m.add(A.Part("F-01", "Leg", "AL", "cnc_mill", A.box(2 + dx, 3 + dx, 0, 1, 0, 1), group="steer")); return m
    def case(x1=1.8):
        m = A.Module("case"); m.add(A.Part("K-01", "Frame", "MG", "die_cast", A.box(0, x1, 0, 1, 0, 1), group="fixed"))
        m.removal("pull the frame", ["K-01"], [(-2.0, 0, 0)]); return m
    assert N.publish(fork(), "fork", "nb") == 1 and N.publish(fork(), "fork", "nb") == 1       # same parts: same version
    r = N.check(case(), "case", "nb"); assert not r, r.text()
    r = N.check(case(1.95), "case", "nb"); assert r.problems and r.problems[0]["kind"] == "clearance", r.text()
    r = N.check(case(2.05), "case", "nb"); assert r.problems[0]["kind"] == "overlap", r.text()
    b = case(); b.removal("push it through", ["K-01"], [(3.0, 0, 0)]); r = N.check(b, "case", "nb"); assert r.service, r.text()
    k = case(); N.check(k, "case", "nb"); N.publish(k, "case", "nb")
    assert N.publish(fork(-0.15), "fork", "nb") == 2
    ch = N.changes("fork", "nb"); assert ch["changed"] == ["F-01"] and ch["recheck"] == ["case"], ch
    r = N.check(case(), "case", "nb"); assert r.problems, r.text()
    f = "nb/fork/v2/0.bin"; d = bytearray(open(f, "rb").read()); d[-1] ^= 1; open(f, "wb").write(d)
    try:
        N.check(case(), "case", "nb"); raise SystemExit("a damaged snapshot was used")
    except ValueError:
        pass


@test
def isolated_round(A, C):
    from aigineer import isolate as I
    from build123d import Axis
    b = A.box(0, 1, 0, 1, 0, 1).solids()[0]; e = b.edges().filter_by(Axis.Z)
    s, why = I.fillet(b, e, 0.1); assert s is not None and abs(s.volume - (1 - (4 - 3.14159265) * 0.01)) < 1e-6, why
    s, why = I.fillet(b, e, 0.9); assert s is None and why
    t = time.time(); s2, why = I.fillet(b, e, 0.2); assert s2 is not None, why
    assert time.time() - t < 3
    n = len(I._HELPER.p.args); I._HELPER.p.kill(); I._HELPER.p.wait()
    s3, why = I.fillet(b, e, 0.2); assert s3 is not None, why            # a lost helper is replaced
    from aigineer import fingerprint as F
    assert F.exact(s3) == F.exact(s2)


@test
def flag_second_look(A, C):
    """known shapes: a real thin floor, a clean tray, a ring whose centre is air, a chamfered plate, a hidden undercut"""
    from aigineer.flagcheck import look
    P = lambda s, proc="cnc_mill", mat="AL", **k: A.Part("L-01", "Tray", mat, proc, s.solids()[0], **k)     # noqa: E731
    tray = lambda t: A.box(-1, 1, -1, 1, 0, 0.3) - A.cyl(0, 0, 0.6, t, 1)      # noqa: E731
    r = look(P(tray(0.012))); f = [x for x in r.flags if "thin wall" in x[0]]
    assert f and f[0][1] == "CONFIRMED" and "0.0120" in f[0][2], r.text()
    r = look(P(tray(0.1))); assert not r.flags and not any("wall" in m for m in r.missed), r.text()
    from build123d import Axis, chamfer
    pl = A.box(0, 2, 0, 2, 0, 0.25).solids()[0]; pl = chamfer(pl.faces().sort_by(Axis.Z)[-1].edges(), 0.05)
    r = look(P(pl)); assert not r.missed and not any("wall" in x[0] for x in r.flags), r.text()
    thin_corner = A.box(0, 2, 0, 2, 0, 0.3) - A.box(1.5, 1.9, 1.5, 1.9, 0.01, 1)          # 0.010 floor in one corner only
    r = look(P(thin_corner)); assert "CONFIRMED" in str(r.flags) or r.missed, r.text()
    r = look(P(cover_with_side_slot(A, C), "inj_mold", "PCABS", pull=(0, 0, 1), role="closeout"))
    assert any("undercut" in x[0] and x[1] == "CONFIRMED" for x in r.flags), r.text()


def cover_with_side_slot(A, C):
    return (C.cover(A) - A.box(1.0, 1.36, -0.5, 0.5, 1.10, 1.25)).solids()[0]


@test
def missing_kernel_class_is_an_error(A, C):
    from aigineer.kernel import cls
    try:
        cls("gp", "gp_NoSuchThing"); raise SystemExit("a missing kernel class passed")
    except ImportError:
        pass


def main(T, me):
    """run each named test (all by default) in a process of its own; exit 1 unless every one reached its last line"""
    a = sys.argv[1:]; lib = os.path.abspath(a[a.index("--lib") + 1]); names = [x for x in a if x in T] or list(T)
    if "--one" in a:
        sys.path[:0] = [lib, HERE]
        w = tempfile.mkdtemp(prefix="sup_"); os.chdir(w); os.environ["AIGINEER_CACHE"] = os.path.join(w, "cache")
        import warnings; warnings.filterwarnings("ignore")
        import aigineer as A, cases as C
        assert os.path.abspath(A.__file__).startswith(lib), A.__file__
        T[names[0]](A, C); print("PASSED"); sys.exit()
    import concurrent.futures as cf
    def go(n):
        t = time.time()
        try:
            o = subprocess.run([sys.executable, os.path.abspath(me), "--lib", lib, "--one", n], capture_output=True, text=True,
                               timeout=float(os.environ.get("TEST_TIMEOUT", 600)))
        except subprocess.TimeoutExpired:
            return n, False, "ran out of time", time.time() - t
        return n, o.stdout.rstrip().endswith("PASSED") and o.returncode == 0, (o.stderr or o.stdout)[-900:], time.time() - t
    bad = 0
    with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", "2"))) as ex:
        for n, ok, err, s in ex.map(go, names):
            bad += not ok; print(("ok    " if ok else "FAIL  ") + f"{n} ({s:.0f} s)", "" if ok else "\n" + err, flush=True)
    print(len(names), "run,", bad, "failed"); sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(T, __file__)
