"""A short view of a long SPEC for one job, made from what the part functions actually read. The SPEC stays the only
authority: a view is a copy with an index, never edited, and out of date the moment the SPEC changes (it says so).

    python3 -m aigineer.specview spec.py --functions sec_fork -o views/fork.md
    python3 -m aigineer.specview --stale views/fork.md spec.py

A view has, in order: every module-wide entry in full (limits, loads, constraints, functions, interfaces, service, locks,
challenges, open questions: ALWAYS below, plus --always), each entry this section's cached functions read in their last
build with its value and which other sections read it too, and the names of everything else in the SPEC with where to
find it. So nothing is hidden: what isn't shown is listed. A function the cache has no record of is listed as well, and
its reads must be looked up in the SPEC."""
import argparse, ast, glob, hashlib, importlib.util, json, os, pprint, sys

ALWAYS = ("SPEC_REV", "MODULE", "LIMITS", "LOADS", "CONSTRAINTS", "FUNCTIONS", "INTERFACES", "SERVICE", "KEEP_OPEN", "LOCKS", "INHERIT",
          "CHALLENGES", "DELETED", "OPEN", "GAPS", "FITS", "MATERIALS")      # and every name that starts with WAITING


def _load(path, data):
    sp = importlib.util.spec_from_file_location("_spec_view_", path)
    m = importlib.util.module_from_spec(sp)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    try:
        exec(compile(data, os.fspath(path), "exec", dont_inherit=True), vars(m))
    finally:
        sys.path.pop(0)
    return m


def _names(data):
    """top-level names in the SPEC and the line each is on"""
    out = {}
    for n in ast.parse(data).body:
        ts = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, (ast.AnnAssign, ast.AugAssign)) else []
        for t in ts:
            for x in ast.walk(t):
                if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store):
                    out.setdefault(x.id, n.lineno)
        if isinstance(n, ast.FunctionDef):
            out.setdefault(n.name + "()", n.lineno)
    return out


def reads(cache=None):
    """{cached function: {SPEC path: value hash}} from the newest record of each function in the part cache"""
    from .buildcache import CACHE_DIR
    out, when = {}, {}
    for p in glob.glob(os.path.join(cache or CACHE_DIR, "parts", "*.json")):
        try:
            d = json.load(open(p))
        except (OSError, ValueError):
            continue
        t = os.path.getmtime(p)
        if d.get("fn") and t >= when.get(d["fn"], -1):
            when[d["fn"]] = t; out[d["fn"]] = {k: v for k, v in d.get("deps", {}).items() if not k.startswith("file:")}
    return out


def _get(root, path):
    from .buildcache import _walk, _key
    o, k = _walk(path, root)
    return o[_key(o, k)] if isinstance(o, dict) else getattr(o, k)


def _fmt(v, n=100):
    s = repr(v)
    return s if len(s) <= n else pprint.pformat(v, width=116, compact=True, sort_dicts=False)


def view(spec, functions, always=(), cache=None, known=()):
    """Markdown for the cached functions whose names start with one of functions (a section module's name, usually)."""
    from .buildcache import _vh
    with open(spec, "rb") as src:
        data = src.read()
    m, names, rec = _load(spec, data), _names(data), reads(cache)
    fns = sorted(f for f in rec if any(f == x or f.startswith(x + ".") for x in functions))
    if not fns:
        raise SystemExit(f"no cached build of {', '.join(functions)} yet: build it once, or read the SPEC itself")
    sha = hashlib.sha256(data).hexdigest()[:16]
    who, stale = {}, []
    for f, d in rec.items():
        for p in d:
            who.setdefault(p, set()).add(f)
    top = [n for n in names if n in tuple(ALWAYS) + tuple(always) or n.startswith("WAITING")]
    L = [f"# SPEC view for {', '.join(functions)}", "",
         f"Made from {os.path.basename(spec)}, sha256 {sha}. The SPEC is the authority. If it has changed since, make this again.", "",
         "## Module-wide entries, in full", ""]
    for n in top:
        L += [f"### {n} (line {names[n]})", "```", _fmt(getattr(m, n)), "```", ""]
    L += ["## What these parts read in their last build", ""]
    seen = set()
    for p in sorted({p for f in fns for p in rec[f]}):
        base = p.rstrip("?").split(".")[0]
        seen.add(base)
        if base in top:
            continue
        others = sorted({f.split(".")[0] for f in who[p] if f not in fns})
        shared = f"  (also read by {', '.join(others)}: a change here is an interface change)" if others else ""
        if p.endswith("()"):
            L.append(f"- `{p}` is a SPEC function, line {names.get(base if base.endswith('()') else base + '()', names.get(base, '?'))}{shared}")
            continue
        if p.endswith("?"):
            L.append(f"- `{p[:-1]}`: only checked for being there{shared}")
            continue
        try:
            v = _get(m, p)
        except Exception:
            L.append(f"- `{p}`: no longer in the SPEC{shared}"); stale.append(p)
            continue
        if all(_vh(v) != rec[f][p] for f in fns if p in rec[f]):
            stale.append(p); shared += "  (changed since that build)"
        L.append(f"- `{p}` = {_fmt(v)}{shared}")
    rest = [f"{n} ({names[n]})" for n in names if n not in top and n not in seen and n.rstrip("()") not in seen]
    L += ["", "## In the SPEC but not shown here (name, line)", "", ", ".join(rest) or "nothing", "",
          "Read any of these in the SPEC before using a neighbour's dimension or adding a feature that needs one."]
    miss = [k for k in known if k not in rec]
    if miss:
        L += ["", "Functions with no cached record, so their reads aren't covered: " + ", ".join(miss)]
    with open(spec, "rb") as src:
        if data != src.read():
            raise RuntimeError("SPEC changed while generating the view")
    return "\n".join(L) + "\n", dict(functions=len(fns), entries=len(seen), not_shown=len(rest), changed_since=stale, spec_sha=sha,
                                     spec_bytes=len(data))


def is_stale(view_path, spec):
    t = open(view_path, encoding="utf-8").read()
    return f"sha256 {hashlib.sha256(open(spec, 'rb').read()).hexdigest()[:16]}" not in t


def main(argv=None):
    a = argparse.ArgumentParser(prog="aigineer.specview")
    a.add_argument("spec"); a.add_argument("--functions", nargs="+", default=[]); a.add_argument("--always", nargs="*", default=[])
    a.add_argument("--cache"); a.add_argument("-o", "--out"); a.add_argument("--stale")
    o = a.parse_args(argv)
    if o.stale:
        s = is_stale(o.stale, o.spec)
        print("out of date: make it again" if s else "current")
        sys.exit(1 if s else 0)
    t, info = view(o.spec, o.functions, o.always, o.cache)
    if o.out:
        os.makedirs(os.path.dirname(o.out) or ".", exist_ok=True)
        open(o.out, "w", encoding="utf-8").write(t)
        print(f"{o.out}: {len(t) / 1024:.0f} KB from a {info['spec_bytes'] / 1024:.0f} KB SPEC; {info['functions']} functions, "
              f"{info['not_shown']} SPEC names listed but not shown"
              + (f"; changed since the last build: {', '.join(info['changed_since'][:8])}" if info["changed_since"] else ""))
    else:
        print(t)


if __name__ == "__main__":
    main()
