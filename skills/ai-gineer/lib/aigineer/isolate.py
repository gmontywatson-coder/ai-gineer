"""Kernel fillets that may crash or never return, run in a helper process that can be lost without losing the build.

The limit is processor time, not clock time. A clock limit makes the part depend on what else the computer is doing: a
round that takes 9 s alone takes 14 s beside three other jobs, passes a 12 s limit one day and is left off the next, and
nothing says so. Here a slow computer waits longer and gets the same part. A round given up on is always written to
FILLET_LOG under the part's tag, so the quality check lists it."""
import atexit, os, pickle, signal, struct, subprocess, sys

CPU_SECONDS = 60
_HELPER = None


class _Helper:
    def __init__(self):
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(x for x in sys.path if x))
        self.p = subprocess.Popen([sys.executable, os.path.abspath(__file__)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, env=env)

    def ask(self, msg):
        d = pickle.dumps(msg)
        try:
            self.p.stdin.write(struct.pack("<q", len(d)) + d); self.p.stdin.flush()
            h = self.p.stdout.read(8)
            if len(h) == 8:
                n = struct.unpack("<q", h)[0]
                b = self.p.stdout.read(n)
                if len(b) == n:
                    return pickle.loads(b)
        except (BrokenPipeError, OSError):
            pass
        code = self.p.wait()
        cpu = {-getattr(signal, "SIGXCPU", 24), -signal.SIGKILL}
        return dict(lost="ran out of processor time" if code in cpu else f"crashed the kernel (exit {code})")

    def stop(self):
        if self.p.poll() is None:
            self.p.kill(); self.p.wait()


def _stop():
    global _HELPER
    if _HELPER is not None:
        _HELPER.stop(); _HELPER = None


atexit.register(_stop)


def fillet(shape, edges, r, cpu_seconds=CPU_SECONDS):
    """(filleted solid or None, why not). The solid is valid, single, and has no wild tolerance."""
    global _HELPER
    from . import fingerprint as fp
    allE = shape.edges()
    want = [e.wrapped for e in edges]
    idx = [next((i for i, x in enumerate(allE) if x.wrapped.IsSame(w)), None) for w in want]
    if None in idx or not idx:
        return None, "an edge is not on this body"
    if _HELPER is None or _HELPER.p.poll() is not None:
        _HELPER = _Helper()
    m = _HELPER.ask(dict(body=fp.shape_bytes(shape), edges=idx, r=float(r), cpu=float(cpu_seconds)))
    if "lost" in m:
        _stop()
        return None, m["lost"]
    if "body" not in m:
        return None, m["why"]
    s = fp.from_bytes(m["body"]).solids()
    return (s[0], "") if len(s) == 1 else (None, "not one solid")


def max_tolerance(shape):
    """Largest vertex or edge tolerance (in). A blend can look valid and carry one of inches, which ruins every later cut."""
    from .kernel import cls
    return cls("ShapeAnalysis", "ShapeAnalysis_ShapeTolerance")().Tolerance(shape.wrapped, 1)


def _serve():
    pipe = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path[:] = [os.path.dirname(here)] + [x for x in sys.path if os.path.abspath(x or ".") != here]
    try:
        import ctypes
        ctypes.CDLL(None).prctl(1, signal.SIGKILL)
    except Exception:
        pass
    from aigineer import fingerprint as fp, kernel
    from aigineer.isolate import max_tolerance
    kernel.limit_threads(1)
    try:
        import resource
    except ImportError:
        resource = None
    while True:
        h = sys.stdin.buffer.read(8)
        if len(h) < 8:
            return
        q = pickle.loads(sys.stdin.buffer.read(struct.unpack("<q", h)[0]))
        out = dict(why="the kernel refused it")
        if resource:
            u = resource.getrusage(resource.RUSAGE_SELF)
            hard = resource.getrlimit(resource.RLIMIT_CPU)[1]
            resource.setrlimit(resource.RLIMIT_CPU, (int(u.ru_utime + u.ru_stime + q["cpu"]) + 1, hard))
        try:
            b = fp.from_bytes(q["body"])
            b = b.solids()[0] if len(b.solids()) == 1 else b
            E = b.edges()
            f = b.fillet(q["r"], [E[i] for i in q["edges"]])
            s = f.solids()
            if len(s) != len(b.solids()) or not all(x.is_valid for x in s):
                out = dict(why="the result is not a valid solid")
            elif max_tolerance(f) > 0.05:
                out = dict(why="the result carries a tolerance over 0.05")
            else:
                out = dict(body=fp.shape_bytes(s[0] if len(s) == 1 else f))
        except Exception as e:
            out = dict(why=f"the kernel refused it ({type(e).__name__})")
        d = pickle.dumps(out)
        pipe.write(struct.pack("<q", len(d)) + d); pipe.flush()


if __name__ == "__main__":
    _serve()
