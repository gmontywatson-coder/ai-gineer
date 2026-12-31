"""Run independent checks side by side, each in a clean process of its own.

A check is cut into units that don't depend on each other: one pair of parts, one part's quality, one service step
against one obstacle. Module plans the units in a fixed order, this file runs them, and Module reads the results back in
that same order, so the report is the same whatever finished first and however many workers ran.

Rules this file keeps:
- A worker is a new Python process that never saw the parent's kernel (a forked OpenCascade can deadlock). It gets
  each solid from a snapshot file that was read back and compared with the original, and checks that it loaded exactly
  that (fingerprint.snapshot) before it measures anything.
- The unit functions below are the only code that measures, always in a worker, with one worker or eight. So a check that dies
  or hangs is caught the same way however many there are, and no check can touch the design's own solids.
- Nothing is assumed clear. A unit that errors, dies, hangs or never reports stops the check with CheckIncomplete, after
  one retry in a new process if the process died or hung. An incomplete check never returns a verdict.
- One kernel thread per worker, and no more workers than the cores and the free memory allow.

AIGINEER_WORKERS sets how many (1: one check at a time, in order of size). AIGINEER_UNIT_TIMEOUT is the longest
one unit may take, in seconds (default 3600)."""
import copy, json, os, pickle, selectors, shutil, struct, subprocess, sys, tempfile, time, traceback

MIN_PARALLEL_SECONDS = 12.0          # expected work under this isn't worth starting processes for
WORKER_MEM_GB = 1.2                  # free memory asked for per worker
SPLIT_SECONDS = 15.0                 # a sweep expected to take longer is shared out in pieces of about this


class CheckIncomplete(RuntimeError):
    """Some checks have no result, so nothing may be called clean."""


# ---------------- the measurements ----------------
def own(s):
    """The same solid with a topology of its own. A boolean may widen the tolerances recorded on its inputs, and the next
    check must see the part as it was drawn. Surfaces and curves are shared, so this takes milliseconds."""
    from build123d import Shape
    from .kernel import cls
    c = Shape.cast(cls("BRepBuilderAPI", "BRepBuilderAPI_Copy")(s.wrapped, False, False).Shape())
    c.label = s.label
    return c


def pair_unit(a, b, ida, idb, tola, tolb, need, moving, touch, screen=False, t=None):
    """Clearance of one pair, nominal and worst case. -> (how, problem or None)
    how: "measured" (the kernel's distance between the two solids, or proof that it is over the limit: within.py), or with screen=True, in a working check only, "near"
    (the faces a mesh search found within reach, or none found) or "rough" (a mesh bound cleared it)."""
    t = {} if t is None else t
    # clear means clear at the worst case too, so nothing may be waved through on less than need plus both tolerances
    gate = need + tola + tolb if moving else touch
    d = None
    if screen:
        d, how = _screened(a, b, ida, idb, gate, moving, t)
        if d is None and how != "measured":
            return how, None
    if d is None:
        t0 = time.perf_counter()
        (d, _), how = _distance(a, b, max(gate, touch) + 1e-6), "measured"
        t["exact distance"] = t.get("exact distance", 0) + time.perf_counter() - t0
        if d is None:                                  # sure to be over every limit below
            return how, None
    if d < touch:
        t0 = time.perf_counter()
        ov = own(a) & own(b)
        vol = sum(s.volume for s in ov.solids()) if ov else 0.0
        t["overlap boolean"] = t.get("overlap boolean", 0) + time.perf_counter() - t0
        if vol > 1e-6:
            return how, dict(kind="overlap", vol_in3=round(vol, 6))
    if moving:
        wc = d - tola - tolb
        if d < need or wc < need:
            return how, dict(kind="clearance", need=need, nominal=round(d, 4), worst=round(wc, 4))
    return how, None


def _distance(a, b, limit, off=(0.0, 0.0, 0.0)):
    """(distance, distance) of two solids, a shifted by off, or (None, what they are sure to be apart) when that is the limit or more."""
    from build123d import Pos
    from . import nearby, within
    if nearby.enabled():
        try:
            return within.under(a, b, limit, off)
        except within.Unfinished:
            pass
    # body by body: asked about a part of several bodies, the kernel doesn't notice something buried inside one of them
    d = min(x.distance_to(y) for x in (Pos(*off) * a if any(off) else a).solids() for y in b.solids())
    return d, d


def allowed_unit(a, b):
    """The volume two bodies share, when their part numbers are on each other's allow list: that lifts the gap rule and nothing else."""
    ov = own(a) & own(b)
    return sum(s.volume for s in ov.solids()) if ov else 0.0


def _screened(a, b, ida, idb, gate, moving, t):
    """(distance or None, "near"), (None, "rough") when a mesh bound clears the pair, or (None, "measured"): measure it whole."""
    from . import nearby
    t0 = time.perf_counter()
    try:
        # two parts that move together can only report an overlap: where many faces touch, go straight to that
        d = nearby.distance_within(a, b, gate + 1e-6, touching=not moving)
        t["near faces"] = t.get("near faces", 0) + time.perf_counter() - t0
        return d, "near"
    except nearby.Untrusted:
        from .rough import lower_bound
        far = lower_bound(a, b, ida, idb) > gate + 0.005
        t["mesh bound"] = t.get("mesh bound", 0) + time.perf_counter() - t0
        return None, "rough" if far else "measured"


def sweep_unit(mv, o, path, step=0.05, t=None, steps=None, screen=False):
    """Where a set of bodies moving along path (legs in in, checked every 'step') first runs into one obstacle:
    (step number, offset) or None. At each step every moving body that touches the obstacle (0.0001 in or closer) gets
    a boolean, and more than 1e-5 cubic inches of overlap is a hit. A body a distance g away can't touch before it has moved
    g, so the steps up to there need no measuring; g is the gap between boxes that are sure to hold the parts or their faces (bounds.py), or the
    kernel's distance between the solids. screen=True (a working check only) measures the near faces a mesh search finds.
    steps: (first, every) to do only that share of a long sweep, steps first, first + every and so on; the earliest hit of all the shares is
    the sweep's hit."""
    import math
    from build123d import Pos
    from . import nearby
    t = {} if t is None else t
    bo, bs = nearby._box(o), [nearby._box(s) for s in mv]
    nxt, no = [-1.0] * len(mv), 0
    at, trav = (0.0, 0.0, 0.0), 0.0
    for leg in path:
        L = math.sqrt(sum(c * c for c in leg)); n = max(1, int(math.ceil(L / step)))
        for k in range(1, n + 1):
            no += 1
            if steps and (no < steps[0] or (no - steps[0]) % steps[1]):
                continue
            off = tuple(at[i] + leg[i] * k / n for i in range(3)); tk = trav + L * k / n
            for m, s in enumerate(mv):
                if tk < nxt[m]:
                    continue
                bm = nearby.shifted(bs[m], off)
                g = nearby.gap(bm, bo)
                if g > 1e-4:
                    nxt[m] = tk + g - 1e-6
                    continue
                t0, ms = time.perf_counter(), None
                if screen:
                    try:
                        ms = nearby.moved(s, off)
                        d = nearby.distance_within(ms, o, 1e-4 + 1e-9, (bm, bo), touching=True)
                        t["near faces"] = t.get("near faces", 0) + time.perf_counter() - t0
                        if d is None:
                            continue
                    except nearby.Untrusted:
                        ms = None
                if ms is None:
                    d, sure = _distance(s, o, 1e-4 + 1e-9, off)
                    t["exact distance"] = t.get("exact distance", 0) + time.perf_counter() - t0
                    if d is None or d > 1e-4:
                        nxt[m] = tk + sure - 1e-6
                        continue
                    ms = Pos(*off) * s
                t0 = time.perf_counter()
                ov = own(ms) & own(o)
                v = sum(x.volume for x in ov.solids()) if ov else 0.0
                t["overlap boolean"] = t.get("overlap boolean", 0) + time.perf_counter() - t0
                if v > 1e-5:
                    return no, off
        at = tuple(at[i] + leg[i] for i in range(3)); trav += L
    return None


def run_unit(u, part, t):
    """One unit, given a way to get parts by index. Returns a plain value."""
    k = u["kind"]
    if k == "pair":
        a, b = part(u["i"]), part(u["j"])
        from .fingerprint import exact
        return pair_unit(a.shape, b.shape, exact(a.shape), exact(b.shape), a.surface_tol, b.surface_tol,
                         u["need"], u["moving"], u["touch"], u.get("screen", False), t)
    if k == "allowed":
        t0 = time.perf_counter()
        r = allowed_unit(part(u["i"]).shape, part(u["j"]).shape)
        t["overlap boolean"] = time.perf_counter() - t0
        return r
    if k == "part":
        from .quality import part_issues
        t0 = time.perf_counter()
        p = copy.copy(part(u["i"]))                    # measuring an exact box throws a shape's mesh away: not this one's
        p.shape = own(p.shape)
        r = list(part_issues(p))
        t["part quality"] = time.perf_counter() - t0
        return r
    if k == "smooth":
        from .shapes import smoothness
        t0 = time.perf_counter()
        r = smoothness(part(u["i"]).shape, g2=u["g2"])
        t["smoothness"] = time.perf_counter() - t0
        return r
    if k == "sweep":
        return sweep_unit([part(i).shape for i in u["moving"]], part(u["o"]).shape, u["path"], t=t, steps=u.get("steps"),
                          screen=u.get("screen", False))
    if k == "step":
        from .release import read_back, sha
        t0 = time.perf_counter()
        r = "changed after it was written" if sha(u["path"]) != u["sha"] else read_back(u["path"], [part(i).shape for i in u["parts"]])
        t["read STEP back"] = time.perf_counter() - t0
        return r
    raise ValueError(f"unknown check {k}")


def _count_steps(path, step=0.05):
    import math
    return sum(max(1, int(math.ceil(math.sqrt(sum(c * c for c in leg)) / step))) for leg in path)


def _split(u, seconds):
    """A long sweep shared out among several units, each taking every k-th step, so one slow service step can't hold up the rest. The slow steps lie
    together, where the parts still sit in each other: shares of consecutive steps would leave them all to one worker."""
    if u["kind"] != "sweep" or seconds < SPLIT_SECONDS:
        return [u]
    k = min(_count_steps(u["path"]), int(seconds / SPLIT_SECONDS) + 1)
    return [dict(u, steps=(i + 1, k), label=f"{u['label']} share {i + 1} of {k}") for i in range(k)]


def _join(rs):
    """one unit's answer from the answers of its parts: the earliest hit, the summed time"""
    if len(rs) == 1:
        return rs[0]
    t = {}
    for r in rs:
        for k, v in r[3].items():
            t[k] = t.get(k, 0) + v
    return min((r[0] for r in rs if r[0]), default=None), sum(r[1] for r in rs), rs[0][2], t


def _touches(u):
    return ([u["i"], u["j"]] if u["kind"] in ("pair", "allowed") else list(u["moving"]) + [u["o"]] if u["kind"] == "sweep"
            else list(u["parts"]) if u["kind"] == "step" else [u["i"]])


# ---------------- how many workers ----------------
def cores():
    n = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 1)
    try:                                               # a container's CPU quota
        q, p = open("/sys/fs/cgroup/cpu.max").read().split()
        if q != "max":
            n = min(n, max(1, int(int(q) / int(p) + 0.5)))
    except (OSError, ValueError):
        pass
    return n


def free_memory_gb():
    try:
        for ln in open("/proc/meminfo"):
            if ln.startswith("MemAvailable"):
                free = int(ln.split()[1]) / 1048576
        try:
            lim = open("/sys/fs/cgroup/memory.max").read().strip()
            if lim != "max":
                free = min(free, (int(lim) - int(open("/sys/fs/cgroup/memory.current").read())) / 2 ** 30)
        except (OSError, ValueError):
            pass
        return free
    except (OSError, UnboundLocalError):
        return None


def worker_count():
    w = os.environ.get("AIGINEER_WORKERS", "").strip()
    if w:
        return max(1, int(w))
    n, mem = cores(), free_memory_gb()
    return max(1, n if mem is None else min(n, int(mem / WORKER_MEM_GB)))


# ---------------- expected cost: only decides the order, never the result ----------------
def _cost_path():
    from .buildcache import CACHE_DIR
    return os.path.join(CACHE_DIR, "costs.json")


def load_costs():
    try:
        return json.load(open(_cost_path()))
    except (OSError, ValueError):
        return {}


def save_costs(new):
    if not new:
        return
    from .buildcache import _write_atomic
    c = load_costs(); c.update({k: round(v, 3) for k, v in new.items()})
    try:
        os.makedirs(os.path.dirname(_cost_path()), exist_ok=True)
        _write_atomic(_cost_path(), json.dumps(c).encode())
    except OSError:
        pass


def _guess(u, parts, nf):
    """seconds, roughly, from face counts; replaced by the measured time after the first run"""
    f = [nf(i) for i in _touches(u)]
    if u["kind"] in ("pair", "allowed"):
        return 0.01 + 2e-5 * f[0] * f[1]
    if u["kind"] == "sweep":
        return 0.05 + 4e-5 * sum(f[:-1]) * f[-1] * 4
    return 0.02 + (0.002 if u["kind"] == "step" else 0.02) * sum(f)


# ---------------- running them ----------------
def run(units, parts, workers=None, log=None):
    """units: list of dicts (kind, label, and what run_unit needs). parts: the Module's Part list.
    Returns [(result, seconds, worker, timings)] in the order of units, or raises CheckIncomplete."""
    if not units:
        return []
    from .fingerprint import _get
    costs = load_costs()
    nf = lambda i: _get(parts[i].shape, "nfaces", lambda: len(parts[i].shape.faces()))      # noqa: E731
    cost = [costs.get(u["label"], None) or _guess(u, parts, nf) for u in units]
    w = min(workers or worker_count(), len(units))
    if workers is None and "AIGINEER_WORKERS" not in os.environ and sum(cost) < MIN_PARALLEL_SECONDS:
        w = 1                                          # little work: one process for all of it, still not this one
    bits = [_split(u, c) if w > 1 else [u] for u, c in zip(units, cost)]
    flat = [(b, c / len(bs)) for bs, c in zip(bits, cost) for b in bs]
    got = iter(_spread([b for b, _ in flat], parts, [c for _, c in flat], w, log))
    out = []
    for bs in bits:
        rs = [next(got) for _ in bs]
        out.append(None if any(r is None for r in rs) else _join(rs))
    if len(out) != len(units) or any(r is None for r in out):
        miss = [u["label"] for u, r in zip(units, out) if r is None]
        raise CheckIncomplete(f"{len(miss)} check(s) have no result: {', '.join(miss[:8])}")
    save_costs({u["label"]: r[1] for u, r in zip(units, out)})
    return out


def _snapshot(d, units, parts):
    """The solids the workers need, one file per distinct geometry, and every part's plain fields."""
    from dataclasses import fields
    from .fingerprint import exact, snapshot
    from .hardware import VENDOR_VOL
    from . import settings
    need = sorted({i for u in units for i in _touches(u)})
    rows = {}
    for i in need:
        p = parts[i]
        gid = exact(p.shape)
        f = os.path.join(d, gid + ".bin")
        data, rid = snapshot(p.shape)
        if not os.path.exists(f):
            with open(f, "wb") as fh:
                fh.write(data)
        rows[i] = (gid, rid, {x.name: getattr(p, x.name) for x in fields(p) if x.name not in ("shape", "simple", "detail", "fea")})
    with open(os.path.join(d, "job.pkl"), "wb") as fh:
        pickle.dump(dict(parts=rows, units=units, vendor=dict(VENDOR_VOL), rules=settings.current()), fh)


class _Worker:
    def __init__(self, d, no):
        self.no, self.unit, self.since = no, None, 0.0
        self.err = open(os.path.join(d, f"worker{no}.log"), "ab")
        env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
                   PYTHONPATH=os.pathsep.join(x for x in sys.path if x))     # the same packages the parent sees
        self.p = subprocess.Popen([sys.executable, "-u", os.path.abspath(__file__), d], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=self.err, env=env, cwd=d)
        self.buf = b""

    def give(self, n):
        self.unit, self.since = n, time.monotonic()
        self.p.stdin.write(struct.pack("<i", n)); self.p.stdin.flush()

    def kill(self):
        try:
            self.p.kill()
        except OSError:
            pass
        self.p.wait()
        for f in (self.p.stdin, self.p.stdout, self.err):
            try:
                f.close()
            except OSError:
                pass


def _spread(units, parts, cost, w, log=None):
    limit = float(os.environ.get("AIGINEER_UNIT_TIMEOUT", 3600))
    d = tempfile.mkdtemp(prefix="aigineer-check-")
    out, tries = [None] * len(units), [0] * len(units)
    todo = sorted(range(len(units)), key=lambda n: (cost[n], n))        # longest last: popped first
    sel, ws, serial = selectors.DefaultSelector(), set(), 0

    def start():
        nonlocal serial
        k = _Worker(d, serial); serial += 1
        ws.add(k); sel.register(k.p.stdout, selectors.EVENT_READ, k)
        return k

    def drop(k):
        sel.unregister(k.p.stdout); ws.discard(k); k.kill()

    def feed(k):
        if todo:
            n = todo.pop(); tries[n] += 1
            try:
                k.give(n)
            except (BrokenPipeError, OSError):
                lost(k, "its process had already stopped")
        else:
            k.unit = None
            drop(k)

    def lost(k, why):
        n = k.unit
        tail = _tail(d, k.no)
        drop(k)
        if n is None:
            return
        if tries[n] >= 2:
            raise CheckIncomplete(f"{units[n]['label']}: {why}, twice. Nothing was passed.{tail}")
        if log:
            log(f"{units[n]['label']}: {why}; running it once more in a new process")
        todo.append(n)
        feed(start())
    try:
        _snapshot(d, units, parts)
        for _ in range(w):
            feed(start())
        while ws:
            now = time.monotonic()
            wait = max(0.05, min([limit - (now - k.since) for k in ws if k.unit is not None] or [1.0]))
            for key, _ in sel.select(min(wait, 5.0)):
                k = key.data
                data = os.read(k.p.stdout.fileno(), 1 << 20)
                if not data:
                    lost(k, f"its process stopped (exit {k.p.poll() if k.p.poll() is not None else k.p.wait()})")
                    continue
                k.buf += data
                while len(k.buf) >= 4 and len(k.buf) >= 4 + struct.unpack("<i", k.buf[:4])[0]:
                    size = struct.unpack("<i", k.buf[:4])[0]
                    m = pickle.loads(k.buf[4:4 + size]); k.buf = k.buf[4 + size:]
                    if m["n"] != k.unit or m.get("label") != units[m["n"]]["label"]:
                        raise CheckIncomplete(f"a worker answered for the wrong check ({m.get('label')})")
                    if "error" in m:
                        raise CheckIncomplete(f"{units[m['n']]['label']} could not be measured: {m['error']}")
                    out[m["n"]] = (m["result"], m["seconds"], k.no, m["timings"])
                    feed(k)
            now = time.monotonic()
            for k in [k for k in ws if k.unit is not None and now - k.since > limit]:
                lost(k, f"no answer in {limit:.0f} s")
        return out
    finally:
        for k in list(ws):
            try:
                drop(k)
            except Exception:
                pass
        sel.close()
        shutil.rmtree(d, ignore_errors=True)


def _tail(d, no):
    try:
        t = open(os.path.join(d, f"worker{no}.log"), errors="replace").read().strip()[-600:]
        return f" Its last output: {t}" if t else ""
    except OSError:
        return ""


# ---------------- the worker process ----------------
def _worker(d):
    try:                                               # if the parent is killed, go too (Linux)
        import ctypes, signal
        ctypes.CDLL(None).prctl(1, signal.SIGKILL)
    except Exception:
        pass
    pipe = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)                                      # anything the kernel prints goes to the log, not into the answers
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path[:] = [os.path.dirname(here)] + [x for x in sys.path if os.path.abspath(x or ".") != here]
    from aigineer import checkrun as me, fingerprint as fp, hardware, kernel, settings
    from aigineer.parts import Part
    kernel.limit_threads(1)
    job = pickle.load(open(os.path.join(d, "job.pkl"), "rb"))
    hardware.VENDOR_VOL.update(job["vendor"])
    settings.apply(job["rules"])
    fp.hold().__enter__()                              # its solids are its own copies, so what it measures on them stays true
    have = {}

    def part(i):
        if i not in have:
            gid, rid, f = job["parts"][i]
            s = fp.from_bytes(open(os.path.join(d, gid + ".bin"), "rb").read())
            if fp.exact(s) != rid:
                raise RuntimeError(f"{f['pn']}: the snapshot does not hold the part's exact geometry")
            have[i] = Part(shape=s, **f)
        return have[i]
    while True:
        b = sys.stdin.buffer.read(4)
        if len(b) < 4:
            return
        n = struct.unpack("<i", b)[0]
        u, t, t0 = job["units"][n], {}, time.perf_counter()
        m = dict(n=n, label=u["label"])
        try:
            _fault(u["label"])
            m["result"] = me.run_unit(u, part, t)
        except Exception as e:
            m["error"] = f"{type(e).__name__}: {e} ({traceback.format_exc(limit=-2).strip().splitlines()[-2].strip()})"
        m["seconds"], m["timings"] = time.perf_counter() - t0, t
        data = pickle.dumps(m)
        pipe.write(struct.pack("<i", len(data)) + data); pipe.flush()


def _fault(label):
    """Test hook: AIGINEER_TEST_FAULT="die|hang|error:<text in the label>[:once file]" breaks a worker on purpose."""
    f = os.environ.get("AIGINEER_TEST_FAULT")
    if not f:
        return
    kind, text, *once = f.split(":", 2)
    if text not in label or (once and os.path.exists(once[0])):
        return
    if once:
        open(once[0], "w").close()
    if kind == "die":
        os._exit(9)
    if kind == "hang":
        time.sleep(1e6)
    raise RuntimeError("fault injected by a test")


if __name__ == "__main__":
    _worker(sys.argv[1])
