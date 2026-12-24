"""Build only what changed, and know what each part depends on.

    S = track(spec)                 # in a section: wrap the SPEC so every number a part reads is recorded

    @part_cache
    def plate_plain():              # stage 1: the plain body (no fillets, no draft)
        z0, z1 = S.Z["plate_lower"]
        return box(-2, 2, -2, 2, z0, z1)

    @part_cache
    def plate(plain):               # stage 2: detail on top of the saved plain body
        b = safe_fillet(plain, plain.edges().filter_by(Axis.Z), 0.25, tag="G-01")
        return b - cyl(0, 0, 0.5, -1, 1)

    m.add(Part("G-01", ..., plate(plate_plain())))

A cached function's result is reused when, and only when, everything that made it is unchanged:
- its own source and the source of the project functions it calls (an edit anywhere in them rebuilds it),
- its arguments (a shape argument by its geometry fingerprint, so a detail stage reruns when its plain stage changed),
- the value of every SPEC entry it read last time (the dependency map), down to the leaf it used,
- the contents of each vendor STEP it loaded, and the library's own code.
Anything else it reads (an environment variable, a file the library did not open, a random number, the clock) is
invisible to the cache: keep part functions to the SPEC, their arguments and the library, or pass cache=False.

The same record answers "what does this dimension drive": depends_on("Z.plate_lower") lists the cached functions,
and Module.export writes DEPENDS.md (SPEC entry -> parts). Delete .aigineer_cache/ to force a clean rebuild; the
export's full check never depends on this cache, only the build time does.
"""
import functools, hashlib, inspect, json, os, sys, time

from . import hardware as _hw

CACHE_DIR = os.environ.get("AIGINEER_CACHE", ".aigineer_cache")
STATS = dict(hits=0, built=0, seconds_built=0.0, seconds_loaded=0.0)
_STACK = []           # recorders of the cached calls now running (a cached call inside another records into both)
_FILES = {}           # path -> fingerprint, for files opened through the library
_MISSING = object()
_last_path = {}       # "file:<name>" -> the path it was read from
DEPMAP = {}           # cached function id -> {spec path: value hash} from its last build or load
SHAPE_SRC = {}        # id(shape) -> cached function id, so a Part knows which function made its shape
VIA = {}              # cached function id -> the cached functions whose shapes it took as arguments (stages)


def _vh(v):
    return hashlib.sha1(repr(v).encode()).hexdigest()[:12]


def _note(path, value):
    for rec in _STACK:
        rec.setdefault(path, _vh(value))


class _Tracked:
    """A read-only view of a SPEC module or dict that records each value read. Containers come back tracked, so
    S.Z["plate_lower"] records Z.plate_lower, not all of Z. Iterating or printing a container records the whole."""
    __slots__ = ("_obj", "_path")

    def __init__(self, obj, path=""):
        object.__setattr__(self, "_obj", obj)
        object.__setattr__(self, "_path", path)

    def _wrap(self, v, path):
        if isinstance(v, (dict, _Tracked)):
            return _Tracked(v, path)
        _note(path, v)
        return v

    def __getattr__(self, k):
        o = object.__getattribute__(self, "_obj")
        v = getattr(o, k) if not isinstance(o, dict) else o[k]
        p = object.__getattribute__(self, "_path")
        if callable(v) and not isinstance(v, dict):
            try:
                _note(f"{p}.{k}()" if p else f"{k}()", inspect.getsource(v))
            except (OSError, TypeError):
                pass
            return v
        return self._wrap(v, f"{p}.{k}" if p else k)

    def __getitem__(self, k):
        o = object.__getattribute__(self, "_obj")
        p = object.__getattribute__(self, "_path")
        return self._wrap(o[k], f"{p}.{k}" if p else str(k))

    def get(self, k, default=None):
        o = object.__getattribute__(self, "_obj")
        p = object.__getattribute__(self, "_path")
        pk = f"{p}.{k}" if p else str(k)
        if k in o:
            return self._wrap(o[k], pk)
        _note(pk, _MISSING)
        return default

    def _whole(self):
        o = object.__getattribute__(self, "_obj")
        _note(object.__getattribute__(self, "_path") or "<spec>", o)
        return o

    def __contains__(self, k):
        o = object.__getattribute__(self, "_obj")
        p = object.__getattribute__(self, "_path")
        _note((f"{p}.{k}" if p else str(k)) + "?", k in o)
        return k in o

    def __iter__(self):
        return iter(self._whole())

    def __len__(self):
        return len(self._whole())

    def keys(self):
        return self._whole().keys()

    def values(self):
        return self._whole().values()

    def items(self):
        return self._whole().items()

    def __repr__(self):
        return repr(self._whole())

    def __eq__(self, other):
        return self._whole() == other

    def __hash__(self):
        return id(self)

    def __setattr__(self, k, v):
        raise AttributeError("the tracked SPEC is read-only: change spec.py, not the view")


def track(spec):
    """Wrap the SPEC module (or a dict) so cached part functions record which entries they read."""
    return spec if isinstance(spec, _Tracked) else _Tracked(spec)


def note_file(path):
    """Record a file a cached function read (vendor STEPs call this), by size and content hash."""
    _last_path["file:" + os.path.basename(path)] = path
    try:
        st = os.stat(path)
        key = (path, st.st_size, st.st_mtime_ns)
        if key not in _FILES:
            with open(path, "rb") as f:
                _FILES[key] = hashlib.sha1(f.read()).hexdigest()[:12]
        _note("file:" + os.path.basename(path), _FILES[key])
    except OSError:
        _note("file:" + os.path.basename(path), "missing")


def _project_file(f):
    if not f:
        return False
    f = os.path.abspath(f)
    lib = os.path.dirname(os.path.abspath(__file__))
    return not (f.startswith(lib) or "site-packages" in f or "dist-packages" in f or f.startswith(sys.prefix))


def _code_hash(fn, seen=None):
    """Source of fn plus the project functions and plain constants it names (recursively). The library's own code
    is covered by its version hash, and third-party code is assumed fixed."""
    seen = set() if seen is None else seen
    fn = inspect.unwrap(fn)
    if id(fn) in seen:
        return ""
    seen.add(id(fn))
    try:
        src = inspect.getsource(fn)
    except (OSError, TypeError):
        src = repr(fn)
    parts = [src]
    code = getattr(fn, "__code__", None)
    g = getattr(fn, "__globals__", {})
    names = set()

    def walk(c):
        names.update(c.co_names)
        for k in c.co_consts:
            if hasattr(k, "co_names"):
                walk(k)
    if code is not None:
        walk(code)
    for n in sorted(names):
        if n not in g:
            continue
        v = g[n]
        if isinstance(v, _Tracked) or inspect.ismodule(v):
            continue
        if inspect.isfunction(v) or inspect.isclass(v):
            try:
                if _project_file(inspect.getsourcefile(v)):
                    parts.append(_code_hash(v, seen) if inspect.isfunction(v) else inspect.getsource(v))
            except (OSError, TypeError):
                pass
        elif isinstance(v, (int, float, str, bool, tuple, list, dict, type(None))):
            parts.append(f"{n}={v!r}")
    return hashlib.sha1("\n".join(parts).encode()).hexdigest()


def _arg_key(v):
    from build123d import Shape
    if isinstance(v, Shape):
        from .parts import _geom_hash
        return "shape:" + _geom_hash(v)
    if isinstance(v, _Tracked):
        return "spec:" + _vh(v._whole())
    if isinstance(v, (list, tuple)):
        return type(v).__name__ + "(" + ",".join(_arg_key(x) for x in v) + ")"
    if isinstance(v, dict):
        return "{" + ",".join(f"{k!r}:{_arg_key(x)}" for k, x in sorted(v.items(), key=lambda t: repr(t[0]))) + "}"
    return repr(v)


def _current(path, spec_root):
    """Value hash of a recorded SPEC path now, or None if it can no longer be read."""
    if path.startswith("file:"):
        return None                      # files are re-checked by running note_file on the recorded path
    if path.endswith("()"):
        o = _current_obj(path[:-2], spec_root)
        try:
            return _vh(inspect.getsource(o)) if o is not _MISSING else None
        except (OSError, TypeError):
            return None
    probe = path.endswith("?")
    keys = (path[:-1] if probe else path).split(".")
    o = spec_root
    try:
        for i, k in enumerate(keys):
            last = i == len(keys) - 1
            if probe and last:
                return _vh(k in o if isinstance(o, dict) else hasattr(o, k))
            if isinstance(o, dict):
                if k not in o:
                    kk = next((x for x in o if str(x) == k), _MISSING)
                    if kk is _MISSING:
                        return _vh(_MISSING) if last else None
                    k = kk
                o = o[k]
            else:
                o = getattr(o, k)
        return _vh(o)
    except Exception:
        return None


def _current_obj(path, root):
    o = root
    try:
        for k in path.split("."):
            o = o[k] if isinstance(o, dict) else getattr(o, k)
        return o
    except Exception:
        return _MISSING


def _save(result, base):
    from build123d import Shape, export_brep
    if isinstance(result, Shape):
        export_brep(result, base + ".brep")
        return dict(kind="shape")
    if isinstance(result, (tuple, list)) and all(isinstance(x, Shape) or isinstance(x, (int, float, str, bool,
                                                  type(None))) for x in result):
        items = []
        for i, x in enumerate(result):
            if isinstance(x, Shape):
                export_brep(x, f"{base}.{i}.brep")
                items.append(dict(kind="shape"))
            else:
                items.append(dict(kind="value", value=x))
        return dict(kind=type(result).__name__, items=items)
    raise TypeError("part_cache keeps a shape or a tuple of shapes and plain values; this returned "
                    f"{type(result).__name__}. Use cache=False for it.")


def _load(meta, base):
    from build123d import import_brep, Solid, Compound

    def one(p):
        s = import_brep(p)
        sols = s.solids()
        if len(sols) == 1 and type(s).__name__ != "Compound":
            return sols[0]
        return s
    if meta["kind"] == "shape":
        return one(base + ".brep")
    out = [one(f"{base}.{i}.brep") if it["kind"] == "shape" else it["value"] for i, it in enumerate(meta["items"])]
    return tuple(out) if meta["kind"] == "tuple" else out


def _registries():
    return {"VENDOR_VOL": _hw.VENDOR_VOL, "FILLET_LOG": FILLET_LOG}


def part_cache(fn=None, *, cache=True, spec=None):
    """Cache a function that builds a solid (or a tuple of solids and numbers). See the module notes for what the
    key covers. spec: the SPEC module, if the function reads it under a name other than a tracked global."""
    if fn is None:
        return lambda f: part_cache(f, cache=cache, spec=spec)
    if not cache:
        return fn

    @functools.wraps(fn)
    def run(*args, **kw):
        from .parts import _lib_version
        root = spec
        if root is None:
            root = next((v for v in fn.__globals__.values() if isinstance(v, _Tracked)), None)
        root_obj = object.__getattribute__(root, "_obj") if isinstance(root, _Tracked) else root
        fid = f"{fn.__module__}.{fn.__qualname__}"
        key = hashlib.sha1((_lib_version() + _code_hash(fn) + _arg_key(args) + _arg_key(kw)).encode()).hexdigest()[:16]
        d = os.path.join(CACHE_DIR, "parts")
        os.makedirs(d, exist_ok=True)
        base = os.path.join(d, f"{_safe_id(fid)}_{key}")
        idx_p = base + ".json"
        if os.path.exists(idx_p):
            t0 = time.time()
            try:
                idx = json.load(open(idx_p))
                ok = True
                for path, h in idx["deps"].items():
                    if path.startswith("file:"):
                        fp = idx.get("files", {}).get(path)
                        if not fp or _file_hash(fp) != h:
                            ok = False
                            break
                    elif root_obj is None or _current(path, root_obj) != h:
                        ok = False
                        break
                if ok:
                    res = _load(idx["meta"], base)
                    for name, entries in idx.get("side", {}).items():   # replay what the build told the library
                        reg = _registries().get(name)
                        if reg is not None:
                            reg.update(entries)
                    for rec in _STACK:
                        rec.update(idx["deps"])
                    DEPMAP[fid] = idx["deps"]
                    _via(fid, args, kw)
                    _tag(res, fid)
                    STATS["hits"] += 1
                    STATS["seconds_loaded"] += time.time() - t0
                    return res
            except Exception:
                pass
        t0 = time.time()
        rec = {}
        before = {k: dict(v) for k, v in _registries().items()}
        files_before = set(_FILES)
        _STACK.append(rec)
        try:
            res = fn(*args, **kw)
        finally:
            _STACK.pop()
        for outer in _STACK:
            outer.update(rec)
        side = {}
        for k, v in _registries().items():
            new = {kk: vv for kk, vv in v.items() if kk not in before[k] or before[k][kk] != vv}
            if new:
                side[k] = new
        files = {"file:" + os.path.basename(p): p for (p, _s, _m) in set(_FILES) - files_before}
        files.update({k: _last_path.get(k) for k in rec if k.startswith("file:") and k not in files and _last_path.get(k)})
        try:
            meta = _save(res, base)
            json.dump(dict(fn=fid, deps=rec, files=files, meta=meta, side=side), open(idx_p, "w"), default=repr)
        except TypeError:
            raise
        except Exception:
            pass
        DEPMAP[fid] = rec
        _via(fid, args, kw)
        _tag(res, fid)
        STATS["built"] += 1
        STATS["seconds_built"] += time.time() - t0
        return res
    run.uncached = fn
    return run


def _file_hash(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()[:12]
    except OSError:
        return "missing"


def _tag(res, fid):
    from build123d import Shape
    for s in (res if isinstance(res, (tuple, list)) else (res,)):
        if isinstance(s, Shape):
            SHAPE_SRC[id(s)] = fid


def _via(fid, args, kw):
    src = []
    for v in list(args) + list(kw.values()):
        for x in (v if isinstance(v, (tuple, list)) else (v,)):
            f = SHAPE_SRC.get(id(x))
            if f and f != fid:
                src.append(f)
    VIA[fid] = src


def all_deps(fid, seen=None):
    """Every SPEC entry a cached function's result rests on, its earlier stages included."""
    seen = set() if seen is None else seen
    if fid in seen:
        return {}
    seen.add(fid)
    out = dict(DEPMAP.get(fid, {}))
    for f in VIA.get(fid, []):
        out.update(all_deps(f, seen))
    return out


def _safe_id(t):
    import re
    return re.sub(r"[^A-Za-z0-9._-]+", "-", t)[-80:]


def depends_on(path):
    """Cached functions that read this SPEC entry (or anything under it) in their last build."""
    return sorted(f for f in DEPMAP if any(p == path or p.startswith(path + ".") or p.rstrip("?") == path
                                           for p in all_deps(f)))


def report():
    s = STATS
    return (f"parts from cache: {s['hits']} loaded in {s['seconds_loaded']:.1f} s, {s['built']} built in "
            f"{s['seconds_built']:.1f} s")


# ---------------- fillets that fail soft and say where ----------------
FILLET_LOG = {}       # tag (part number) -> list of notes on edges that were not filleted as asked


def safe_fillet(shape, edges, r, tag="", min_frac=0.5, steps=(1.0, 0.75, 0.5), check_vol=True):
    """Fillet edges at radius r without losing the part. Tries all edges at once; if the kernel refuses or the
    result is not one valid solid of sensible volume, it fillets each connected chain of edges separately, largest
    first, at r, then 0.75 r, then 0.5 r (never under min_frac * r). A chain that still fails is left sharp and
    logged with its location under tag, and the part's quality check lists it for review: a sharp edge may be
    fine, or it may be the one that cracks, so somebody decides. A reduced radius is logged too.
    Detail order matters more than any retry: fillet the plain body first, then cut bores and pockets, so a blend
    never has to run into a bore it can break."""
    from build123d import Compound
    edges = list(edges)
    log = FILLET_LOG.setdefault(tag, []) if tag else []
    if not edges or r <= 0:
        return shape
    v0 = shape.volume

    def good(s, n_edges, rr):
        try:
            sols = s.solids()
            if len(sols) != len(shape.solids()) or not s.is_valid:
                return False
            if check_vol:
                L = sum(e.length for e in n_edges)
                if abs(s.volume - v0) > 1.5 * L * rr * rr + 1e-6:       # a blend moves about (1 - pi/4) L r^2
                    return False
            return True
        except Exception:
            return False

    try:
        out = shape.fillet(r, edges)
        if good(out, edges, r):
            return out
    except Exception:
        pass
    chains = _chains(edges)
    chains.sort(key=lambda c: -sum(e.length for e in c))
    cur = shape
    for ch in chains:
        done = False
        for f in steps:
            rr = r * f
            if f < min_frac:
                break
            try:
                tgt = _same_edges(cur, ch)
                if not tgt:
                    break
                nxt = cur.fillet(rr, tgt)
                if good(nxt, tgt, rr):
                    v0 = nxt.volume
                    cur = nxt
                    done = True
                    if f < 1.0:
                        log.append(f"radius {rr:.3f} in place of {r:.3f} near {_where(ch)}")
                    break
            except Exception:
                continue
        if not done:                       # the chain as a whole failed: try its edges one by one
            sharp, reduced = [], []
            for e in ch:
                ok = False
                for f in steps:
                    if f < min_frac:
                        break
                    rr = r * f
                    try:
                        tgt = _same_edges(cur, [e])
                        if not tgt:
                            break            # the edge was consumed by a neighbour's blend
                        nxt = cur.fillet(rr, tgt)
                        if good(nxt, tgt, rr):
                            v0 = nxt.volume
                            cur, ok = nxt, True
                            if f < 1.0:
                                reduced.append(rr)
                            break
                    except Exception:
                        continue
                if not ok and _same_edges(cur, [e]):
                    sharp.append(e)
            if reduced:
                log.append(f"{len(reduced)} edge(s) at R{min(reduced):.3f}+ in place of R{r:.3f} near {_where(ch)}")
            if sharp:
                log.append(f"{len(sharp)} edge(s) left sharp near {_where(sharp)} (wanted R{r:.3f}): the kernel refused it")
    return cur


def _where(ch):
    c = ch[len(ch) // 2].center()
    return f"({c.X:.3f}, {c.Y:.3f}, {c.Z:.3f})"


def _chains(edges):
    """Group edges that share a vertex into chains (a blend along a chain must be done together)."""
    def vkey(v):
        return (round(v.X, 5), round(v.Y, 5), round(v.Z, 5))
    ends = []
    for e in edges:
        ends.append({vkey(v) for v in e.vertices()})
    parent = list(range(len(edges)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(len(edges)):
        for j in range(i + 1, len(edges)):
            if ends[i] & ends[j]:
                parent[find(i)] = find(j)
    groups = {}
    for i, e in enumerate(edges):
        groups.setdefault(find(i), []).append(e)
    return list(groups.values())


def _same_edges(shape, ch):
    """The edges of shape that match the chain's edges (by midpoint and length): edge objects change identity
    after every fillet, so each chain is found again on the current body."""
    out = []
    cand = shape.edges()
    for e in ch:
        c, L = e.center(), e.length
        for f in cand:
            if abs(f.length - L) < 1e-5 and (f.center() - c).length < 1e-5:
                out.append(f)
                break
    return out if len(out) == len(ch) else []
