"""Check a section against its real neighbours while it is still being drawn.

Sections used to be checked against simple stand-ins, so real clashes first showed at integration. When a section is
accepted, publish(m, "fork", DIR) keeps its solids and check fields as a numbered, unchangeable snapshot. Another section
then runs check(m, "case", DIR): its own parts against every published neighbour within reach, plus its service steps and
motions with the neighbours in the way. This adds an early look and replaces nothing: the integration build, its full
check and the export stay as they are, and nothing here edits another section's parts or passes a part.

    v = publish(m, "fork", DIR, note="pass 4")
    r = check(m, "case", DIR);  print(r.text())
    changes("fork", DIR)          # which parts differ between the last two versions, and who published against the old one
"""
import hashlib, json, os, pickle, time
from dataclasses import fields

_SKIP = ("shape", "simple", "detail", "fea")


def _sec(d, section):
    return os.path.join(d, section)


def versions(section, d):
    try:
        return sorted(int(x[1:]) for x in os.listdir(_sec(d, section)) if x.startswith("v") and x[1:].isdigit())
    except OSError:
        return []


def _standin(p):
    return p.internal or p.mat == "SC" or p.pn.startswith("NB-")


def publish(m, section, d, note="", standins=None):
    """Save the section's real parts (not its stand-ins: SC claims, NB-* parts, or the part numbers in standins) as its
    next version. The same geometry and fields as the last version gives that version back, not a new one."""
    from . import fingerprint as fp
    from .parts import _part_key
    standins = set(standins or ())
    ps = [p for p in m.parts if p.pn not in standins and not _standin(p)]
    ids = {p.pn: _part_key(p) for p in ps}
    old = versions(section, d)
    if old:
        man = manifest(section, d)
        if man["ids"] == ids and man["rules"] == _rules(m):
            return old[-1]
    n = (old[-1] if old else 0) + 1
    tmp = os.path.join(_sec(d, section), f".v{n}.{os.getpid()}")
    os.makedirs(tmp)
    rows = {}
    for i, p in enumerate(ps):
        data, rid = fp.snapshot(p.shape)
        with open(os.path.join(tmp, f"{i}.bin"), "wb") as f:
            f.write(data)
        b = fp.bbox(p.shape)
        rows[p.pn] = dict(file=f"{i}.bin", sha=hashlib.sha256(data).hexdigest(), id=rid, detailed=bool(p.detail is None or getattr(p, "_detailed", False)),
                          box=[b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z], made=hashlib.sha256(repr(ids[p.pn]).encode()).hexdigest()[:16])
    with open(os.path.join(tmp, "fields.pkl"), "wb") as f:
        pickle.dump({p.pn: {x.name: getattr(p, x.name) for x in fields(p) if x.name not in _SKIP} for p in ps}, f)
    seen = getattr(m, "_neighbor_versions", {})
    with open(os.path.join(tmp, "manifest.json"), "w") as f:
        json.dump(dict(section=section, version=n, note=note, time=time.strftime("%Y-%m-%d %H:%M"), parts=rows, ids=ids, rules=_rules(m),
                       checked_against=seen, kernel=fp.kernel_id()), f, indent=1)
    os.rename(tmp, os.path.join(_sec(d, section), f"v{n}"))
    return n


def _rules(m):
    return sorted([a, b, g] for (a, b), g in m.rules.items())


def manifest(section, d, version=None):
    v = version or versions(section, d)[-1]
    return json.load(open(os.path.join(_sec(d, section), f"v{v}", "manifest.json")))


def load(section, d, version=None, near=None, reach=0.25):
    """Parts of a published section, only those within reach of the box near = (x0, y0, z0, x1, y1, z1) if given."""
    from . import fingerprint as fp
    from .parts import Part
    man = manifest(section, d, version)
    root = os.path.join(_sec(d, section), f"v{man['version']}")
    F = pickle.load(open(os.path.join(root, "fields.pkl"), "rb"))
    out = []
    for pn, r in man["parts"].items():
        b = r["box"]
        if near and any(b[i] > near[i + 3] + reach or b[i + 3] < near[i] - reach for i in range(3)):
            continue
        data = open(os.path.join(root, r["file"]), "rb").read()
        if hashlib.sha256(data).hexdigest() != r["sha"]:
            raise ValueError(f"{section} v{man['version']} {pn}: the snapshot file has changed")
        s = fp.from_bytes(data)
        if fp.exact(s) != r["id"]:
            raise ValueError(f"{section} v{man['version']} {pn} does not read back as published (another CAD kernel?)")
        sols = s.solids()
        p = Part(shape=sols[0] if len(sols) == 1 else s, **F[pn])
        p.neighbor = f"{section} v{man['version']}"
        out.append(p)
    return out, man


class Result:
    def __init__(self):
        self.problems, self.service, self.against, self.plain = [], [], {}, []

    def __bool__(self):
        return bool(self.problems or self.service)

    def text(self):
        L = ["against " + ", ".join(f"{k} v{v}" for k, v in self.against.items()) if self.against else "no neighbour is published yet"]
        L += [f"- {p['a'].split()[0]} / {p['b'].split()[0]}: {p['kind']} "
              + (f"{p['vol_in3']} in^3" if p["kind"] == "overlap" else f"{p['nominal']} nominal, {p['worst']} worst, needs {p['need']}")
              for p in self.problems]
        L += [f"- service: {s}" for s in self.service]
        if self.plain:
            L.append("- published with fine detail not drawn, so gaps to it are approximate: " + ", ".join(self.plain))
        if not self and self.against:
            L.append("- clear of them; the integration's full check still decides")
        return "\n".join(L)


def check(m, section, d, sections=None, names=None, reach=0.25, allow=(), rules=None, extra_paths=True):
    """This section's parts against its published neighbours, by the gate's own clearance and sweep rules.
    names: stand-in -> real part numbers, so an allowed touch or a declared gap written against a stand-in applies to the
    part it stood for. allow: further (pn, pn) pairs that touch by design. rules: further {(pn, pn): gap}."""
    from . import fingerprint as fp
    from .parts import Module
    names = names or {}
    r = Result()
    mine = [p for p in m.parts if not _standin(p) and p.pn not in names]
    if not mine:
        return r
    bs = [fp.bbox(p.shape) for p in mine]
    box = [min(b.min.X for b in bs), min(b.min.Y for b in bs), min(b.min.Z for b in bs),
           max(b.max.X for b in bs), max(b.max.Y for b in bs), max(b.max.Z for b in bs)]
    if extra_paths:                                    # service steps reach beyond the section itself
        for _, moving, path, _, _ in getattr(m, "removals", []):
            at = [0.0] * 3
            for leg in path:
                at = [at[i] + leg[i] for i in range(3)]
                for i in range(3):
                    box[i] = min(box[i], box[i] + at[i]); box[i + 3] = max(box[i + 3], box[i + 3] + at[i])
    J = Module(f"{m.name}_with_neighbors")
    J.rules = {}
    own = {p.pn for p in mine}
    others = [s for s in (sections or sorted(os.listdir(d) if os.path.isdir(d) else [])) if s != section and versions(s, d)]
    near = []
    for s in others:
        ps, man = load(s, d, near=box, reach=reach)
        r.against[s] = man["version"]
        r.plain += [p.pn for p in ps if not man["parts"][p.pn]["detailed"]]
        near += [p for p in ps if p.pn not in own]
        for a, b, g in man["rules"]:
            J.rules[(a, b)] = g
    real = lambda n: names.get(n, [n])                 # noqa: E731
    keep = {id(p): p.allow for p in mine}
    try:
        for p in mine:
            p.allow = tuple(x for a in p.allow for x in real(a)) + tuple(b if a == p.pn else a for a, b in allow if p.pn in (a, b))
        for (a, b), g in list(m.rules.items()) + list((rules or {}).items()):
            for x in real(a):
                for y in real(b):
                    k = (y, x) if (y, x) in J.rules else (x, y)
                    J.rules[k] = min(g, J.rules.get(k, g))
        J.parts = mine + near
        J.workers = getattr(m, "workers", None)
        J._mode = "screen"                             # advice while the section is being drawn; the integration export measures in full
        have = {p.pn for p in J.parts}
        J.removals = [(n, [y for x in mv for y in real(x) if y in have], path, [y for x in rm for y in real(x)], why)
                      for n, mv, path, rm, why in getattr(m, "removals", [])]
        other = {p.pn for p in near}
        units = [u for u in J._pair_units() if (J.parts[u["i"]].pn in other) != (J.parts[u["j"]].pn in other)]
        sweeps = J._sweep_units()
        got = J._solve(units + [u for _, us in sweeps for u in us if J.parts[u["o"]].pn in other])
        for u in units:
            res = got[u["key"]][1]
            if res:
                r.problems.append(dict(a=J.parts[u["i"]].full_name, b=J.parts[u["j"]].full_name, **res))
        for (n, mv, *_), us in sweeps:
            hits = [(got[u["key"]][0], J.parts[u["o"]]) for u in us if u["key"] in got and got[u["key"]]]
            if hits:
                k, o = min(hits, key=lambda h: h[0])
                r.service.append(f"{n}: {', '.join(mv[:4])} hit {o.pn} ({o.neighbor}) at step {k}")
    finally:
        for p in mine:
            p.allow = keep[id(p)]
    m._neighbor_versions = dict(r.against)
    return r


def changes(section, d):
    """What moved between a section's last two versions, and which sections were last checked against an older one."""
    vs = versions(section, d)
    if not vs:
        return dict(section=section, version=None)
    new = manifest(section, d)
    old = manifest(section, d, vs[-2]) if len(vs) > 1 else dict(parts={}, rules=[])
    a, b = old["parts"], new["parts"]
    out = dict(section=section, version=vs[-1], added=[k for k in b if k not in a], removed=[k for k in a if k not in b],
               changed=[k for k in b if k in a and a[k]["made"] != b[k]["made"]],
               rules=[x for x in new["rules"] if x not in old["rules"]] + [x for x in old["rules"] if x not in new["rules"]], recheck=[])
    for s in sorted(os.listdir(d)):
        if s != section and versions(s, d):
            m = manifest(s, d)
            if m.get("checked_against", {}).get(section, 0) < vs[-1]:
                out["recheck"].append(s)
    return out
