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
- the values it takes from other project modules (spec.C read past the tracked view, sec_gears.WEB), the functions it
  calls there, its defaults and its closure,
- the contents of each vendor STEP it loaded, the library modules it can reach, and the CAD kernel's version.
A value the cache can't describe exactly (an open file, an object printed only by its address) makes the function
rebuild every time, and report() says which. Anything else it reads (an environment variable, a file the library did
not open, a random number, the clock) is invisible to the cache: keep part functions to the SPEC, their arguments and
the library, or pass cache=False.

The same record answers "what does this dimension drive": depends_on("Z.plate_lower") lists the cached functions,
and Module.export writes DEPENDS.md (SPEC entry -> parts). Delete .aigineer_cache/ to force a clean rebuild; the
export's full check never depends on this cache, only the build time does.
"""
import copy, functools, hashlib, inspect, json, os, sys, time, weakref

from . import fingerprint as _fp
from . import hardware as _hw
from . import profiles as _profiles

CACHE_DIR = os.environ.get("AIGINEER_CACHE", ".aigineer_cache")
STATS = dict(hits=0, built=0, seconds_built=0.0, seconds_loaded=0.0)
MISSES = []           # (function, why it was rebuilt, seconds), in build order: the performance report prints these
UNCACHEABLE = {}      # cached function id -> what it reads that has no exact description
_STACK = []           # recorders of the cached calls now running (a cached call inside another records into both)
_FILES = {}           # path -> fingerprint, for files opened through the library
class _Missing:
    def __repr__(self):                                # recorded values are compared by their text: this one must not carry an address
        return "<not in the SPEC>"


_MISSING = _Missing()
_last_path = {}       # "file:<name>" -> the path it was read from
DEPMAP = {}           # cached function id -> {spec path: value hash} from its last build or load
SHAPE_SRC = {}        # id(shape) -> cached function id, so a Part knows which function made its shape
SHAPE_DEPS = {}       # id(shape) -> {spec path: value hash} for that one shape, its stages included: one function can draw two parts
_ALIVE = {}           # id(shape) -> a weak reference that takes the shape's two notes away with it (see _tag)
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
            _note(f"{p}.{k}()" if p else f"{k}()", _callable_id(v))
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
    std = os.path.dirname(os.path.abspath(os.__file__))              # in a virtual environment this is outside sys.prefix
    return not (f.startswith(lib) or "site-packages" in f or "dist-packages" in f or f.startswith((sys.prefix, std)))


class _Opaque(Exception):
    """A value with no exact, repeatable description: whatever reads it can't be cached."""


def _callable_id(v):
    """What a SPEC callable does: its code, the project functions it calls and the constants it reads (a SPEC function
    that reads CD_SC must give a new id when CD_SC changes, not only when its own text does)."""
    try:
        return _code_hash(v)
    except _Opaque as e:
        return f"opaque {e} {time.time_ns()}"          # never equal to a recorded one


def _value_key(v, what="", depth=0):
    """Exact text for a constant a cached function reads. Raises _Opaque for anything it can't pin down."""
    from build123d import Shape
    if v is None or isinstance(v, (bool, int, float, complex, str, bytes)):
        return repr(v)
    if depth > 12:
        raise _Opaque(what or type(v).__name__)
    if isinstance(v, Shape):
        return "shape:" + _fp.exact(v)
    if isinstance(v, _BuildLog):
        return "log"
    if isinstance(v, _Tracked):
        return _value_key(object.__getattribute__(v, "_obj"), what, depth + 1)
    if isinstance(v, (tuple, list)):
        return type(v).__name__ + "(" + ",".join(_value_key(x, what, depth + 1) for x in v) + ")"
    if isinstance(v, (set, frozenset)):
        return "set(" + ",".join(sorted(_value_key(x, what, depth + 1) for x in v)) + ")"
    if isinstance(v, dict):
        return "{" + ",".join(f"{k}:{x}" for k, x in ((_value_key(k, what, depth + 1), _value_key(x, what, depth + 1))
                                                     for k, x in v.items())) + "}"
    if type(v).__module__.split(".")[0] == "numpy" and hasattr(v, "tobytes"):
        return f"np:{v.dtype}:{getattr(v, 'shape', ())}:" + hashlib.sha1(v.tobytes()).hexdigest()
    if inspect.isfunction(v) or isinstance(v, functools.partial):
        return "fn:" + _code_hash(v)
    if inspect.isclass(v) or inspect.ismodule(v):
        return f"{getattr(v, '__module__', '')}.{getattr(v, '__qualname__', v.__name__)}"
    r = repr(v)
    if " at 0x" in r or "object at" in r:
        if _project_file(_source_file(type(v))):
            return _holder_key(v, what, depth)
        raise _Opaque(what or type(v).__name__)
    return f"{type(v).__module__}.{type(v).__qualname__}:{r}"


_HOLDERS = {}         # id -> (object, its key when first seen, name): project objects that hold other values


def _holder_key(v, what, depth):
    """An instance of a class the project wrote, with no repr of its own: its class and what it held when this process
    first saw it. Such objects are nearly always build logs that part functions add to. If the key followed the log, a
    part would be rebuilt whenever another part was, so later additions don't count, and report() names every one that
    did change. An object that steers geometry belongs in the SPEC, in an argument or in a plain dict: those are read
    afresh every time. For a log, use build_log(), whose notes also come back on a cache hit."""
    if id(v) in _HOLDERS and _HOLDERS[id(v)][0] is v:
        return _HOLDERS[id(v)][1]
    k = f"holder:{hashlib.sha1(_class_source(type(v)).encode()).hexdigest()}:" + _value_key(_held(v), what, depth + 1)
    _HOLDERS[id(v)] = (v, k, what)
    return k


def _held(v):
    d = dict(getattr(v, "__dict__", {}))
    for c in type(v).__mro__:
        for s in ([c.__slots__] if isinstance(getattr(c, "__slots__", ()), str) else getattr(c, "__slots__", ())):
            try:
                d[s] = object.__getattribute__(v, s)
            except AttributeError:
                pass
    return d


def _class_source(c):
    try:
        return inspect.getsource(c)
    except (OSError, TypeError):
        raise _Opaque(c.__name__)


def changed_holders():
    """names of project log objects whose contents changed after a cache key was made from them"""
    out = []
    for v, k, what in _HOLDERS.values():
        try:
            now = ":".join(k.split(":")[:2]) + ":" + _value_key(_held(v), what, 1)
        except _Opaque:
            now = ""
        if now != k:
            out.append(what)
    return sorted(set(out))


LOGS = {}


def build_log(name, start=None):
    """A dict that part functions may add notes to: {key: note or list of notes}. It is never part of a cache key, and
    what a function added is put back when that function is loaded from the cache, so the notes are complete either way."""
    return LOGS.setdefault(name, _BuildLog(start or {}))


class _BuildLog(dict):
    __hash__ = object.__hash__


def _names_of(code):
    names = set()

    def walk(c):
        names.update(c.co_names)
        for k in c.co_consts:
            if hasattr(k, "co_names"):
                walk(k)
    walk(code)
    return names


def _class_functions(c):
    for k, v in vars(c).items():
        v = getattr(v, "__func__", v)
        v = getattr(v, "fget", v)
        if inspect.isfunction(v):
            yield v


def _code_hash(fn, seen=None):
    """Everything in the project that decides what fn returns, other than its arguments and its tracked SPEC reads:
    its source, its defaults and closure, the constants it names, and the same for every project function, class and
    project-module attribute it can reach. The library is covered by _lib_id and third-party code by the kernel id."""
    seen = set() if seen is None else seen
    fn = inspect.unwrap(fn)
    if isinstance(fn, functools.partial):
        return hashlib.sha1((_code_hash(fn.func, seen) + _value_key(list(fn.args)) + _value_key(fn.keywords)).encode()).hexdigest()
    if id(fn) in seen:
        return ""
    seen.add(id(fn))
    try:
        src = inspect.getsource(fn)
    except (OSError, TypeError):
        code = getattr(fn, "__code__", None)
        if code is None:
            if inspect.isbuiltin(fn):
                return repr(getattr(fn, "__qualname__", fn))
            raise _Opaque(getattr(fn, "__qualname__", repr(type(fn))))
        src = code.co_code.hex() + repr([k for k in code.co_consts if not hasattr(k, "co_names")]) + repr(code.co_names)
    parts = [src]
    code = getattr(fn, "__code__", None)
    g = getattr(fn, "__globals__", {})

    def add(label, v):
        """one value the code can see under this name"""
        if isinstance(v, _Tracked):
            return                                     # its reads are recorded one by one as they happen
        if inspect.isfunction(v) or isinstance(v, functools.partial):
            f = inspect.unwrap(v) if inspect.isfunction(v) else v
            if isinstance(f, functools.partial) or _project_file(_source_file(f)):
                parts.append(f"{label}:" + _code_hash(v, seen))
        elif inspect.isclass(v):
            if _project_file(_source_file(v)) and id(v) not in seen:
                seen.add(id(v))
                try:
                    parts.append(f"{label}:" + inspect.getsource(v))
                except (OSError, TypeError):
                    raise _Opaque(label)
                for f in _class_functions(v):
                    parts.append(_code_hash(f, seen))
        elif inspect.ismodule(v) or inspect.isbuiltin(v) or inspect.isroutine(v):
            return                                     # modules are read by attribute, below
        else:
            parts.append(f"{label}={_value_key(v, label)}")

    if code is not None:
        names = _names_of(code)
        for n in sorted(names):
            if n not in g:
                continue
            v = g[n]
            if inspect.ismodule(v):
                if _project_file(getattr(v, "__file__", None)):
                    for m in sorted(names):            # mod.X: any name this code uses that the module has
                        if m in vars(v) and not inspect.ismodule(vars(v)[m]):
                            add(f"{n}.{m}", vars(v)[m])
                continue
            add(n, v)
        for n, c in zip(code.co_freevars, getattr(fn, "__closure__", None) or ()):
            try:
                add("closure " + n, c.cell_contents)
            except ValueError:
                pass
        for n, v in list(enumerate(getattr(fn, "__defaults__", None) or ())) + sorted((getattr(fn, "__kwdefaults__", None) or {}).items()):
            add(f"default {n}", v)
    return hashlib.sha1("\n".join(parts).encode()).hexdigest()


def _source_file(v):
    try:
        return inspect.getsourcefile(v)
    except (OSError, TypeError):
        return None


# ---------------- which library code a cached function rests on ----------------
_LIB_IMPORTS = {}


def _lib_files():
    here = os.path.dirname(os.path.abspath(__file__))
    return {fn[:-3]: os.path.join(here, fn) for fn in os.listdir(here) if fn.endswith(".py")}


def _lib_closure(mods):
    """Library modules reachable from mods through the library's own imports, wherever in the file they are written."""
    import ast
    files = _lib_files()
    out, todo = set(), list(mods)
    while todo:
        m = todo.pop()
        if m in out or m not in files:
            continue
        out.add(m)
        if m not in _LIB_IMPORTS:
            got = set()
            for n in ast.walk(ast.parse(open(files[m], encoding="utf-8").read())):
                if isinstance(n, ast.ImportFrom) and n.level:
                    if n.module:
                        got.add(n.module.split(".")[0])
                    else:
                        got.update(a.name for a in n.names)
            _LIB_IMPORTS[m] = got
        todo += list(_LIB_IMPORTS[m])
    return out


def _lib_id(fn):
    """Hash of the library modules this function can reach, so a new wall-thickness rule doesn't throw away solids it
    has nothing to do with. Checks are different: any library change throws every cached check away (parts._lib_version)."""
    mods, seen = {"buildcache", "fingerprint"}, set()
    lib = os.path.dirname(os.path.abspath(__file__))

    def owner(v):
        f = getattr(v, "__file__", None) if inspect.ismodule(v) else _source_file(v)
        f = os.path.abspath(f) if f else ""
        return os.path.basename(f)[:-3] if os.path.dirname(f) == lib and f.endswith(".py") else None

    def walk(f):
        f = inspect.unwrap(f)
        code = getattr(f, "__code__", None)
        if id(f) in seen or code is None:
            return
        seen.add(id(f))
        g = getattr(f, "__globals__", {})
        names = _names_of(code)
        cand = [g[n] for n in names if n in g]
        cand += [vars(m)[n] for m in list(cand) if inspect.ismodule(m) and _project_file(getattr(m, "__file__", None))
                 for n in names if n in vars(m)]
        cand += [c.cell_contents for c in (getattr(f, "__closure__", None) or ()) if _filled(c)]
        for v in cand:
            if inspect.ismodule(v) or inspect.isfunction(v) or inspect.isclass(v):
                o = owner(inspect.unwrap(v) if inspect.isfunction(v) else v)
                if o == "__init__":
                    mods.update(_lib_files())          # the whole package by name: it can reach anything
                elif o:
                    mods.add(o)
                elif inspect.isfunction(v):
                    walk(v)
                elif inspect.isclass(v) and _project_file(_source_file(v)):
                    for m in _class_functions(v):
                        walk(m)
            elif not isinstance(v, (int, float, str, bool, tuple, list, dict, set, type(None), _Tracked)):
                o = _lib_module_of(type(v), lib)       # an instance of a library class
                if o:
                    mods.add(o)
    walk(fn)
    files = _lib_files()
    h = hashlib.sha1()
    for m in sorted(_lib_closure(mods)):
        h.update(m.encode()); h.update(open(files[m], "rb").read())
    return h.hexdigest()[:12]


def _lib_module_of(cls, lib):
    f = _source_file(cls)
    return os.path.basename(f)[:-3] if f and os.path.dirname(os.path.abspath(f)) == lib else None


def _filled(c):
    try:
        c.cell_contents
        return True
    except ValueError:
        return False


def _arg_key(v):
    if isinstance(v, _Tracked):
        return "spec:" + _vh(v._whole())
    if inspect.isfunction(v) or isinstance(v, functools.partial):
        return "fn:" + _code_hash(v)
    return _value_key(v, "argument")


def _current(path, spec_root):
    """Value hash of a recorded SPEC path now, or None if it can no longer be read."""
    if path.startswith("file:"):
        return None                      # files are re-checked by hashing the recorded path
    if path.endswith("()"):
        o = _current_obj(path[:-2], spec_root)
        return _vh(_callable_id(o)) if o is not _MISSING else None
    probe = path.endswith("?")
    try:
        o, k = _walk(path[:-1] if probe else path, spec_root)
        if probe:
            return _vh(_key(o, k) is not _MISSING if isinstance(o, dict) else hasattr(o, k))
        if isinstance(o, dict):
            kk = _key(o, k)
            return _vh(_MISSING) if kk is _MISSING else _vh(o[kk])
        return _vh(getattr(o, k))
    except Exception:
        return None


def _key(d, k):
    """The key of d that is written k in a recorded path (a number is recorded as its text)."""
    if k in d:
        return k
    hit = next((x for x in d if str(x) == k), _MISSING)
    if hit is _MISSING and "." in k:                   # asked for as 240.0, kept as 240: the same key to Python
        try:
            hit = next((x for x in d if x == float(k)), _MISSING)
        except ValueError:
            pass
    return hit


def _walk(path, root):
    """(container, last key) of a recorded path. A key may hold a dot itself (a 240.0 degree position), so in a dict the
    longest key that is there is the one meant. A last key that isn't there comes back as written."""
    o, keys = root, path.split(".")
    while True:
        if isinstance(o, dict):
            n = next((n for n in range(len(keys), 0, -1) if _key(o, ".".join(keys[:n])) is not _MISSING), len(keys))
        else:
            n = 1
        k = ".".join(keys[:n])
        if n == len(keys):
            return o, k
        o = o[_key(o, k)] if isinstance(o, dict) else getattr(o, k)
        keys = keys[n:]


def _current_obj(path, root):
    try:
        o, k = _walk(path, root)
        return o[_key(o, k)] if isinstance(o, dict) else getattr(o, k)
    except Exception:
        return _MISSING


def _write_atomic(path, data):
    """Whole file or no file: a killed worker can't leave half a solid under a good name."""
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _save(result, base):
    from build123d import Shape

    def put(x, path):
        data, rid = _fp.snapshot(x)
        _write_atomic(path, data)
        return dict(kind="shape", sha=hashlib.sha256(data).hexdigest()[:24], id=rid)
    if isinstance(result, Shape):
        return put(result, base + ".bin")
    if isinstance(result, (tuple, list)) and all(isinstance(x, Shape) or isinstance(x, (int, float, str, bool,
                                                  type(None))) for x in result):
        items = []
        for i, x in enumerate(result):
            items.append(put(x, f"{base}.{i}.bin") if isinstance(x, Shape) else dict(kind="value", value=x))
        return dict(kind=type(result).__name__, items=items)
    raise TypeError("part_cache keeps a shape or a tuple of shapes and plain values; this returned "
                    f"{type(result).__name__}. Use cache=False for it.")


def _load(meta, base):
    def one(p, m):
        with open(p, "rb") as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest()[:24] != m["sha"]:
            raise ValueError(f"{os.path.basename(p)} is not the file that was saved")
        s = _fp.from_bytes(data)
        if _fp.exact(s) != m["id"]:
            raise ValueError(f"{os.path.basename(p)} does not read back as the solid that was saved")
        sols = s.solids()
        if len(sols) == 1 and type(s).__name__ != "Compound":
            return sols[0]
        return s
    if meta["kind"] == "shape":
        return one(base + ".bin", meta)
    out = [one(f"{base}.{i}.bin", it) if it["kind"] == "shape" else it["value"] for i, it in enumerate(meta["items"])]
    return tuple(out) if meta["kind"] == "tuple" else out


def _registries():
    return {"VENDOR_VOL": _hw.VENDOR_VOL, "FILLET_LOG": FILLET_LOG, **{"log:" + k: v for k, v in LOGS.items()}}


def part_cache(fn=None, *, cache=True, spec=None):
    """Cache a function that builds a solid (or a tuple of solids and numbers). See the module notes for what the
    key covers. spec: the SPEC module, if the function reads it under a name other than a tracked global."""
    if fn is None:
        return lambda f: part_cache(f, cache=cache, spec=spec)
    if not cache:
        return fn

    @functools.wraps(fn)
    def run(*args, **kw):
        root = spec
        if root is None:
            root = next((v for v in fn.__globals__.values() if isinstance(v, _Tracked)), None)
        root_obj = object.__getattribute__(root, "_obj") if isinstance(root, _Tracked) else root
        fid = f"{fn.__module__}.{fn.__qualname__}"
        try:
            parts = dict(kernel=_fp.SCHEME + _fp.kernel_id(), library=_lib_id(fn), code=_code_hash(fn), profile=_profiles.stamp(),
                         arguments=hashlib.sha1((_arg_key(args) + _arg_key(kw)).encode()).hexdigest())
        except _Opaque as e:                           # it reads something with no exact description: never reuse it
            UNCACHEABLE[fid] = str(e)
            parts = None
        key = hashlib.sha1("|".join(parts.values()).encode()).hexdigest()[:20] if parts else f"once-{os.getpid()}"
        d = os.path.join(CACHE_DIR, "parts")
        os.makedirs(d, exist_ok=True)
        base = os.path.join(d, f"{_safe_id(fid)}_{key}")
        idx_p = base + ".json"
        why = _why_new(d, fid, parts) if parts and not os.path.exists(idx_p) else ("reads " + UNCACHEABLE.get(fid, "") if not parts else "")
        if parts and os.path.exists(idx_p):
            t0 = time.time()
            try:
                idx = json.load(open(idx_p))
                for path, h in idx["deps"].items():
                    if path.startswith("file:"):
                        fp = idx.get("files", {}).get(path)
                        if not fp or _vh(_file_hash(fp)) != h:     # recorded through _note, which hashes what it is given
                            why = why or f"file {path[5:]} changed"
                    elif root_obj is None or _current(path, root_obj) != h:
                        why = why or f"SPEC {path} changed"
                if not why:
                    res = _load(idx["meta"], base)
                    for name, entries in idx.get("side", {}).items():   # replay what the build told the library
                        reg = _registries().get(name)
                        if reg is not None:
                            reg.update(entries)
                    for rec in _STACK:
                        rec.update(idx["deps"])
                    for k, p_ in idx.get("files", {}).items():
                        _last_path.setdefault(k, p_)
                    DEPMAP[fid] = idx["deps"]
                    _via(fid, args, kw)
                    _tag(res, fid, idx["deps"], args, kw)
                    STATS["hits"] += 1
                    STATS["seconds_loaded"] += time.time() - t0
                    return res
            except Exception as e:                     # damaged or unreadable: rebuild it, and say so
                why = f"saved copy unusable ({type(e).__name__}: {str(e)[:80]})"
        t0 = time.time()
        rec = {}
        before = {k: copy.deepcopy(dict(v)) for k, v in _registries().items()}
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
            was = before.get(k, {})
            new = {kk: vv for kk, vv in v.items() if kk not in was or was[kk] != vv}
            if new:
                side[k] = new
        files = {"file:" + os.path.basename(p): p for (p, _s, _m) in set(_FILES) - files_before}
        files.update({k: _last_path.get(k) for k in rec if k.startswith("file:") and k not in files and _last_path.get(k)})
        try:
            if parts:
                meta = _save(res, base)
                back = _load(meta, base)               # hand on what every later run will load, so a first build and a
                _write_atomic(idx_p, json.dumps(dict(fn=fid, made_from=parts, deps=rec, files=files, meta=meta, side=side),
                                                default=repr).encode())
                res = back                             # cached one can't differ, not even in the last digit
        except TypeError:
            raise
        except Exception:
            pass
        DEPMAP[fid] = rec
        _via(fid, args, kw)
        _tag(res, fid, rec, args, kw)
        STATS["built"] += 1
        STATS["seconds_built"] += time.time() - t0
        MISSES.append((fid, why or "first build", round(time.time() - t0, 2)))
        return res
    run.uncached = fn
    return run


def _why_new(d, fid, parts):
    """No entry has this key: which ingredient is new, judged against the newest earlier entry of the same function."""
    import glob
    try:
        olds = sorted(glob.glob(os.path.join(d, glob.escape(_safe_id(fid)) + "_*.json")), key=os.path.getmtime)
        for p in reversed(olds):
            m = json.load(open(p))
            if m.get("fn") == fid and "made_from" in m:
                return " and ".join(k for k in parts if m["made_from"].get(k) != parts[k]) + " changed"
    except Exception:
        pass
    return "first build"


def _file_hash(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()[:12]
    except OSError:
        return "missing"


def _given(args, kw):
    return [x for v in list(args) + list(kw.values()) for x in (v if isinstance(v, (tuple, list)) else (v,))]


def _tag(res, fid, rec, args, kw):
    from build123d import Shape
    deps = dict(rec)
    for x in _given(args, kw):
        deps.update(SHAPE_DEPS.get(id(x), {}))
    for s in (res if isinstance(res, (tuple, list)) else (res,)):
        if isinstance(s, Shape):
            i = id(s)
            SHAPE_SRC[i] = fid; SHAPE_DEPS[i] = deps
            _ALIVE[i] = weakref.ref(s, lambda _, i=i: _forget(i))


def _forget(i):
    """A shape is gone. Python gives its id to the next object that fits there, often another shape, which would be taken for a
    part made by that function from those SPEC entries. This runs before the id can be used again."""
    for d in (SHAPE_SRC, SHAPE_DEPS, _ALIVE):
        d.pop(i, None)


def _via(fid, args, kw):
    VIA[fid] = [f for f in (SHAPE_SRC.get(id(x)) for x in _given(args, kw)) if f and f != fid]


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
            f"{s['seconds_built']:.1f} s" + (f"; never cached (they read something with no exact description): "
            + ", ".join(f"{k} ({v})" for k, v in sorted(UNCACHEABLE.items())) if UNCACHEABLE else "")
            + ("; treated as build logs, not as inputs: " + ", ".join(changed_holders()) if changed_holders() else ""))


# ---------------- fillets that fail soft and say where ----------------
FILLET_LOG = {}       # tag (part number) -> list of notes on edges that were not filleted as asked


def safe_fillet(shape, edges, r, tag="", min_frac=0.5, steps=(1.0, 0.75, 0.5), check_vol=True, isolate=False, cpu_seconds=60):
    """Fillet edges at radius r without losing the part. Tries all edges at once; if the kernel refuses or the
    result is not one valid solid of sensible volume, it fillets each connected chain of edges separately, largest
    first, at r, then 0.75 r, then 0.5 r (never under min_frac * r). A chain that still fails is left sharp and
    logged with its location under tag, and the part's quality check lists it for review: a sharp edge may be
    fine, or it may be the one that cracks, so somebody decides. A reduced radius is logged too.
    isolate=True runs each attempt in a helper process: use it on castings big enough to crash or hang the kernel. A
    hang is cut off after cpu_seconds of processor time (never clock time: see isolate.py), and that is logged as well.
    Detail order matters more than any retry: fillet the plain body first, then cut bores and pockets, so a blend
    never has to run into a bore it can break."""
    from build123d import Compound
    edges = list(edges)
    log = FILLET_LOG.setdefault(tag, []) if tag else []
    if not edges or r <= 0:
        return shape
    v0 = shape.volume

    def fil(body, rr, es):
        if not isolate:
            return body.fillet(rr, es)
        from . import isolate as iso
        out, why = iso.fillet(body, es, rr, cpu_seconds)
        if out is None:
            if "time" in why or "crash" in why:
                log.append(f"R{rr:.3f} near {_where(es)}: {why}")
            raise RuntimeError(why)
        return out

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
        out = fil(shape, r, edges)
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
                nxt = fil(cur, rr, tgt)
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
                        nxt = fil(cur, rr, tgt)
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
