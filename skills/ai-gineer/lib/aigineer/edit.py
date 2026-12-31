"""Change one thing in an accepted part, and show that nothing else moved.

In a section file, name what a person would want to change later. The name is on top of the part cache: an unchanged feature loads.

    @feature("relief.left", does="cut", datum="left cheek, plane y = S.CHEEK", check="wall left behind it")
    def relief_left(): ...                              # reads S.RELIEF["left"]["depth"]
    @feature("body", does="body")
    def body(raw, *cuts): ...                           # body(raw(), relief_left(), relief_right())

In the SPEC, two small tables:

    EDIT = {"RELIEF.left.depth": dict(unit="in", least=0.04, most=0.12, why="wall over 0.09 behind it")}      # open to a patch
    CHANGE = dict(part="C-01", asked="less material in the two cheeks", by="<name, date>", base=dict(file="accepted/C-01.step", sha256="..."),
                  may_cut={"left": (x0, x1, y0, y1, z0, z1)}, may_add={}, opens={"left mouth": (box)}, keep={"bore": (box)})
    m.change(S.CHANGE)          # in build(m). Everything outside may_cut and may_add is protected; opens= is where the skin may be broken

On the command line, from the folder you always run in:

    python3 -m aigineer.edit release sec_x.py --set "RELIEF.left.depth-=2mm"      change that number, build the full release, or put it back and say why
    python3 -m aigineer.edit map sec_x.py                                         where each feature is controlled and what uses it
    python3 -m aigineer.edit try sec_x.py --set RELIEF.left.depth=2mm             a preview in a copy. --check adds the working check
    python3 -m aigineer.edit accept sec_x.py .try/patch.json                      write the same patch to the real spec.py
    python3 -m aigineer.edit undo sec_x.py .try/patch.json                        take back that value and no other
    python3 -m aigineer.edit compare old.step new.step                            what was taken and added between two files

PREVIEW: drawn and compared, nothing checked. CHECKED: the working check as well (check_changed). Only m.export() makes a release."""
import argparse, ast, hashlib, json, math, os, re, shutil, sys, time

FEATURES = {}            # feature name -> dict(fid, does, datum, check, file, line, fn), in the order they are defined
STAGES = ("preview", "check", "map")
PATCHING = None          # while `release` runs: dict(set=[...], every=bool), read by Module.export before it publishes
# One tolerance, a length: 0.0001 in. Two copies of one face from a Boolean, or a STEP file and its part, agree to about 1e-5; no shop holds 1e-4.
# A piece of material counts when it is thicker than that (2 V / A), a piece of skin when it is wider (2 A / perimeter). Neither its volume nor its
# area excuses it: a slit 0.001 wide counts at any length. What is thinner is reported, with its width, as rounding.
THIN = 1e-4
UNITS = {"in": 1.0, "mm": 1 / 25.4, "deg": 1.0, "": 1.0, "count": 1.0}


class EditError(ValueError):
    """The edit can't be made as asked. Nothing was changed."""


# ---------------- naming what can be changed ----------------
def feature(name, does="body", datum="", check=""):
    """does: body | cut | add | finish. datum: what it is placed from, in words. check: what to look at again when it changes."""
    from .buildcache import part_cache

    def deco(fn):
        fid = f"{fn.__module__}.{fn.__qualname__}"
        if name in FEATURES and FEATURES[name]["fid"] != fid:
            raise EditError(f"two features are called {name}: {FEATURES[name]['fid']} and {fid}")
        FEATURES[name] = dict(fid=fid, does=does, datum=datum, check=check, file=os.path.basename(fn.__code__.co_filename), line=fn.__code__.co_firstlineno, fn=fn)
        return part_cache(fn)
    return deco


def pick(things, where, n=1, what="face"):
    """The faces or edges where `where` is true, and exactly n of them. A change upstream that makes it none, or two, stops here
    with the name of what was looked for, so nothing is ever cut into a face that happened to be next in a list."""
    got = [t for t in things if where(t)]
    if len(got) != n:
        near = "; ".join(f"({c.X:.3f}, {c.Y:.3f}, {c.Z:.3f})" for c in (g.center() for g in got[:4]))
        raise EditError(f"{what}: found {len(got)}, expected {n}" + (f", at {near}" if near else "") + ". The reference no longer means one thing: name it again")
    return got[0] if n == 1 else got


def accepted(file, sha256=None, unit="mm"):
    """The solid in an accepted STEP file, in inches, where the file has it. sha256: refuse any other bytes."""
    from build123d import import_step
    from .buildcache import note_file
    from .hardware import to_inches
    from .release import sha
    if sha256 and sha(file) != sha256:
        raise EditError(f"{os.path.basename(file)} is not the file this change was written for. Somebody changed it, or it is another revision: compare them first")
    note_file(file)
    s = import_step(file).solids()
    if len(s) != 1:
        raise EditError(f"{os.path.basename(file)} holds {len(s)} bodies, not one part")
    return to_inches(s[0]) if unit == "mm" else s[0]


# ---------------- which feature, which number, which part ----------------
def _up(fid, seen):
    from .buildcache import VIA
    if fid not in seen:
        seen.add(fid)
        for f in VIA.get(fid, []):
            _up(f, seen)
    return seen


def _value(spec, path):
    from .buildcache import _MISSING, _current_obj
    v = _current_obj(path, spec)
    if v is _MISSING:                                  # an entry in a list, which the tracked view records whole
        up, _, k = path.rpartition("."); v = _current_obj(up, spec) if up else v
        if not isinstance(v, (list, tuple)) or not k.isdigit() or int(k) >= len(v):
            raise EditError(f"{path} is not in the SPEC")
        v = v[int(k)]
    return v


def index(m, spec=None):
    """{feature: does, datum, check, at (file:line), reads {SPEC entry: value}, from [], into [], parts []} from the build that has just
    run, so it can't say anything the code doesn't do. A feature this build never reached has parts [] and used False."""
    from .buildcache import DEPMAP, _Tracked, _current_obj
    name = {f["fid"]: k for k, f in FEATURES.items()}
    out = {}
    from .buildcache import VIA
    for k, f in FEATURES.items():
        root = spec or next((object.__getattribute__(v, "_obj") for v in f["fn"].__globals__.values() if isinstance(v, _Tracked)), None)
        reads = {p: _current_obj(p, root) for p in DEPMAP.get(f["fid"], {}) if not p.startswith("file:") and not p.endswith(("()", "?"))} if root is not None else {}
        out[k] = {**{x: f[x] for x in ("does", "datum", "check")}, "at": f"{f['file']}:{f['line']}", "used": f["fid"] in DEPMAP, "reads": reads,
                  "from": [name.get(x, x) for x in VIA.get(f["fid"], [])], "into": [name.get(x, x) for x, v in VIA.items() if f["fid"] in v],
                  "parts": [p.pn for p in m.parts if getattr(p, "built_by", "") and f["fid"] in _up(p.built_by, set())]}
    return out


def drives(m, path):
    """part numbers whose shape rests on this SPEC entry"""
    return [p.pn for p in m.parts if any(x.rstrip("?") == path or x.startswith(path + ".") for x in getattr(p, "rests_on", {}))]


def reach(driven, moved, unrecorded, alone):
    """driven: for each number in the edit, the parts its notes name. -> (part numbers an edit shapes by the build's own notes, the others it may have moved). The notes miss a part drawn outside the cache, and one
    drawn from a value that was worked out from the number somewhere else. What moved since the last release misses neither. alone: this edit is the only
    change since then, so whatever moved, it moved. If it isn't, a part with notes that don't name the number moved for the other change, and only the
    ones nobody has notes on are added."""
    known, moved = set().union(*(d or () for d in driven)), set(moved or [])
    return sorted(known), sorted((moved if alone or not all(driven) else moved & set(unrecorded)) - known)


def unrecorded(m):
    """part numbers drawn outside the part cache: nothing says what they rest on"""
    return [p.pn for p in m.parts if not getattr(p, "built_by", "")]


def only_change(released, now, spec_name, before):
    """Is the edited number all that differs from the release in this folder? now: source() of this build. before: SHA-256 of the SPEC without the edit"""
    from .parts import _lib_version
    try:
        man = json.load(open(os.path.join(released, "manifest.json")))
    except (OSError, ValueError):
        return False
    return man.get("lib") == _lib_version() and bool(man.get("source")) and man["source"] == {**now, spec_name: before}


def map_text(m, spec=None):
    ix = index(m, spec); edit = getattr(spec, "EDIT", None) or {}
    L = [f"# {m.name}: what can be changed, and where", "", "Made from the build. The code and spec.py are the only place to change anything.", ""]
    for k, f in ix.items():
        L.append(f"- **{k}** ({f['does']}, {f['at']})" + ("" if f["used"] else ": not reached in this build") + (f", part {', '.join(f['parts'])}" if f["parts"] else ""))
        if f["datum"]:
            L.append(f"  - placed from: {f['datum']}")
        for p, v in f["reads"].items():
            e = edit.get(p); others = [n for n, g in ix.items() if n != k and p in g["reads"]]
            L.append(f"  - {p} = {v!r}" + (f" {e.get('unit', '')}, open to a patch from {e.get('least')} to {e.get('most')} ({e.get('why', 'no reason given')})" if e else "")
                     + (f"; also read by {', '.join(others)}" if others else ""))
        if f["into"]:
            L.append(f"  - redrawn after it: {', '.join(f['into'])}")
        if f["check"]:
            L.append(f"  - look again at: {f['check']}")
    return "\n".join(L) + "\n"


# ---------------- a patch: numbers only, on the list, on the values it was made for ----------------
def _node(tree, path):
    """the source node of a plain number in the SPEC: NAME, NAME.key.key, or NAME.0 in a list"""
    keys = path.split("."); node = None
    for st in tree.body:
        for t in getattr(st, "targets", [getattr(st, "target", None)]):
            if isinstance(t, ast.Name) and t.id == keys[0]:
                node = st.value
    for k in keys[1:]:
        if isinstance(node, ast.Dict):
            node = next((v for a, v in zip(node.keys, node.values) if isinstance(a, ast.Constant) and str(a.value) == k), None)
        elif isinstance(node, ast.Call) and getattr(node.func, "id", "") == "dict" and not node.args:
            node = next((a.value for a in node.keywords if a.arg == k), None)
        elif isinstance(node, (ast.Tuple, ast.List)) and k.isdigit() and int(k) < len(node.elts):
            node = node.elts[int(k)]
        else:
            node = None
    n = node.operand if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) else node
    if not (isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool)):
        raise EditError(f"{path} is not a plain number in the SPEC (it is worked out from others, or isn't there): change what it is worked out from")
    return node


def same(a, b):
    """numbers to 12 digits, containers item by item, and nothing else by guess"""
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if num(a) and num(b):
        return math.isfinite(a) and math.isfinite(b) and math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-15)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if hasattr(a, "keys") and hasattr(b, "keys"):
        return set(a) == set(b) and all(same(a[k], b[k]) for k in a)
    return type(a) is type(b) and a == b


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def quantity(text):
    """'2 mm' -> (2.0, 'mm')"""
    g = re.fullmatch(r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*([a-z]*)\s*", str(text))
    if not g or g[2] not in UNITS:
        raise EditError(f"{text!r} is not a number with a unit ({', '.join(u for u in UNITS if u)})")
    return float(g[1]), g[2]


def make_patch(sets, spec, by=""):
    """sets: {SPEC entry: '2 mm'}, or {'ENTRY-': '2 mm'} to take that much off and {'ENTRY+': ...} to add it. Unit and limits come from the SPEC's EDIT table.
    A number that isn't in it can be tried by whoever owns the file, with its unit said, and has no limits to hold it to."""
    edit, out = getattr(spec, "EDIT", None) or {}, []
    for path, text in sets.items():
        sign, path = {"-": -1, "+": 1}.get(path[-1:], 0), path.rstrip("+-").strip(); e = edit.get(path) or {}
        v, u = quantity(text)
        if path not in edit and not u:
            raise EditError(f"{path} isn't in the SPEC's EDIT table, so say its unit: {text}in, {text}mm, {text}deg or {text}count")
        want = e.get("unit", "in") if e else "in" if u == "mm" else u
        u = "count" if want == "count" and not u else u
        if u != want and {u, want} != {"in", "mm"}:
            raise EditError(f"{path} is in {want or 'no unit'}: {text!r} doesn't say so")
        v = v if u == want else v * UNITS[u] / UNITS[want]
        was = _value(spec, path)
        if not _num(was):
            raise EditError(f"{path} is {was!r}, not a number: a material, a process or a choice changes what the checks rest on. Change it in the SPEC and go through the checks that use it")
        v = was + sign * v if sign else v
        out.append(dict(at=path, was=was, to=int(v) if isinstance(was, int) and v == int(v) else round(v, 6), unit=want))
    return dict(set=out, by=by, rests_on={}, spec=getattr(spec, "SPEC_REV", ""))


def refuse(patch, spec, own=False):
    """[] if the patch can go on this SPEC, else why not. own: made here just now, so it may name a number that isn't open to other people's patches. Text in it is never put in the source unless it is that same number."""
    edit, bad = getattr(spec, "EDIT", None) or {}, []
    if not isinstance(patch, dict) or not patch.get("set"):
        return ["this is not a patch: it sets nothing"]
    for s in patch["set"]:
        p = s.get("at")
        if p not in edit and not own:
            bad.append(f"{p} is not in the SPEC's EDIT table"); continue
        e = edit.get(p) or dict(unit=s.get("unit"))
        if not _num(s.get("to")) or s.get("unit") != e.get("unit", "in"):
            bad.append(f"{p}: {s.get('to')!r} {s.get('unit')} is not a number in {e.get('unit', 'in')}"); continue
        if s.get("to_text") and not (re.fullmatch(r"-?[0-9.eE+-]+", s["to_text"]) and float(s["to_text"]) == s["to"]):
            bad.append(f"{p}: {s['to_text']!r} is not {s['to']}"); continue
        lo, hi = e.get("least"), e.get("most")
        if (lo is not None and s["to"] < lo) or (hi is not None and s["to"] > hi):
            bad.append(f"{p}: {s['to']} is outside {lo} to {hi} ({e.get('why', 'no reason given')})")
        now = _value(spec, p)
        if not same(now, s.get("was")):
            bad.append(f"{p} is {now}, and the patch was made when it was {s.get('was')}: somebody changed it since")
    for p, was in (patch.get("rests_on") or {}).items():
        try:
            now = _value(spec, p)
        except EditError:
            bad.append(f"{p}, which this was placed from, is gone"); continue
        if not same(now, was):
            bad.append(f"{p}, which this was placed from, was {was} and is {now}: look at both changes together")
    return bad


def write(patch, path, spec, own=False):
    """Put the patch into a spec.py. Only the digits change."""
    bad = refuse(patch, spec, own)
    if bad:
        raise EditError("; ".join(bad))
    src = open(path, encoding="utf-8").read()
    for s in patch["set"]:
        n = _node(ast.parse(src), s["at"]); lines = src.splitlines(keepends=True); i = n.lineno - 1
        b = lines[i].encode()
        if n.end_lineno != n.lineno:
            raise EditError(f"{s['at']} is written over more than one line")
        s["was_text"] = b[n.col_offset:n.end_col_offset].decode()          # 0.90 goes back as 0.90, so an undo leaves no trace in a diff
        lines[i] = (b[:n.col_offset] + (s.get("to_text") or repr(s["to"])).encode() + b[n.end_col_offset:]).decode(); src = "".join(lines)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(src)
    os.replace(path + ".tmp", path)


def flip(patch):
    """The patch that takes this one back. It goes on only while these values are still the ones it set."""
    text = lambda s: {"to_text": s["was_text"]} if re.fullmatch(r"-?[0-9.eE+-]+", str(s.get("was_text"))) and float(s["was_text"]) == s["was"] else {}
    return {**patch, "set": [{"at": s["at"], "was": s["to"], "to": s["was"], "unit": s["unit"], **text(s)} for s in patch["set"]]}


# ---------------- did it stay where it was allowed? ----------------
def zone(z):
    """(x0, x1, y0, y1, z0, z1), or a solid"""
    if hasattr(z, "wrapped"):
        return z
    from .geom import box
    if len(z) != 6 or not all(_num(v) for v in z) or any(z[i] >= z[i + 1] for i in (0, 2, 4)):
        raise EditError(f"a zone is (x0, x1, y0, y1, z0, z1), low before high: {z}")
    return box(*z)


def _far(piece, others):
    """how far the piece reaches from the nearest of `others`, over its corners, points along its edges and the middles of its triangles. An average can
    hide a lump on the end of a long film; this finds it"""
    from build123d import Vertex
    V, T = piece.tessellate(0.001, 0.3); pts = [e.position_at(t) for e in piece.edges() for t in (0, 0.25, 0.5, 0.75, 1)] + [(V[i] + V[j] + V[k]) / 3 for i, j, k in T]
    return max((min(o.distance_to(Vertex(p.X, p.Y, p.Z)) for o in others) for p in pts), default=0.0)


def _bits(s, beside):
    """(real pieces, thickest of the rounding between two copies of a face). beside: what the rounding would lie against"""
    real, dust = [], 0.0
    for q in (s.solids() if s is not None and hasattr(s, "solids") else []):
        t = 2 * q.volume / q.area if q.area else 0.0
        if t > THIN or (beside and q.volume > 0 and _far(q, beside) > 2 * THIN):
            real.append(q)
        else:
            dust = max(dust, t)
    return real, dust


def _less(a, tools):
    for t in tools:
        if a is None or not a.solids():
            return None
        a = a - t
    return a


def _at(q):
    b = q.bounding_box()
    return f"x {b.min.X:.3f} to {b.max.X:.3f}, y {b.min.Y:.3f} to {b.max.Y:.3f}, z {b.min.Z:.3f} to {b.max.Z:.3f}"


def _wide(f):
    """average width of a face: twice its area over its edge length, so a long slit is as wide as it is"""
    e = sum(x.length for x in f.edges())
    return 2 * f.area / e if e else 0.0


def _faces(s):
    return list(s.faces()) if s is not None and hasattr(s, "faces") else []


def lost_skin(old, new, cut, zones):
    """The old part's surface that is no longer there, and how much of it is outside every zone. Each old face near the cut is trimmed by the new
    solid, and what is left by the zones: whole surfaces, not points on them. Zones add up, so an opening may run from one into the next.
    -> (lost faces, faces outside the zones, widest rounding, problems)"""
    lost, over, dust, bad = [], [], 0.0, []
    near = [q.bounding_box() for q in cut]
    touch = lambda a, b: all(getattr(a.min, k) <= getattr(b.max, k) + THIN and getattr(b.min, k) <= getattr(a.max, k) + THIN for k in "XYZ")
    for f in old.faces():
        if not any(touch(f.bounding_box(), b) for b in near):
            continue
        gone = _faces(f - new); stays = _faces(f & new)
        if abs(sum(x.area for x in gone + stays) - f.area) > THIN * sum(e.length for e in f.edges()):
            bad.append(f"INCOMPLETE: the old face at {_at(f)} doesn't add up ({f.area:.5g} sq in, {sum(x.area for x in gone):.5g} gone, {sum(x.area for x in stays):.5g} left), so its opening isn't checked")
            continue
        for g in gone:
            if _wide(g) <= THIN and _far(g, [new]) <= THIN:
                dust = max(dust, _wide(g)); continue
            lost.append(g); rest = [g]
            for z in zones:
                rest = [y for x in rest for y in _faces(x - z)]
            for r in rest:
                if _wide(r) > THIN or (zones and _far(r, zones) > 2 * THIN):
                    over.append(r)
                else:
                    dust = max(dust, _wide(r))
    return lost, over, dust, bad


def compare(old, new, may_cut=None, may_add=None, opens=None, keep=None, up=None):
    """What was taken from `old` and what was added, each held to the zones it was allowed in. Zones of one kind add up.
    -> dict(problems[], notes[], removed, added (in^3), cut[], add[], opened[(where, area)], old, new)"""
    from .parts import _copy_of
    P, N = [], []
    old, new = _copy_of(old), _copy_of(new)            # a Boolean loosens the corners of what it is given: never the real part
    try:
        if not new.is_valid or len(new.solids()) != 1:
            P.append(f"the new part is not one valid solid ({len(new.solids())} bodies)")
        cut, d1 = _bits(old - new, [new]); add, d2 = _bits(new - old, [old])
        rem, plus = sum(q.volume for q in cut), sum(q.volume for q in add)
        if abs(old.volume - rem + plus - new.volume) > 1e-5 * old.volume + THIN * 1e-2 * old.area:
            P.append("the two solids can't be compared: what was taken and what was added don't make up the difference. Look at both before going on")
    except Exception as e:
        return dict(problems=[f"the two solids can't be compared ({type(e).__name__}: {str(e)[:100]})"], notes=[], removed=None, added=None, cut=[], add=[], opened=[], old=old, new=new)
    for what, bits, zones in (("taken from", cut, may_cut), ("added to", add, may_add)):
        zs = [zone(z) for z in (zones or {}).values()]
        for q in bits:
            over = _bits(_less(q, zs), zs)[0]
            P += [f"{o.volume:.2g} in^3 {what} the part outside what was agreed, at {_at(o)}" for o in over]
    for n, z in (keep or {}).items():
        for q in cut + add:
            hit = _bits(q & zone(z), None)[0]
            P += [f"{n} was to be left alone, and {h.volume:.2g} in^3 changed in it, at {_at(h)}" for h in hit]
    try:
        lost, over, d3, bad = lost_skin(old, new, cut, [zone(z) for z in (opens or {}).values()])
        P += bad
    except Exception as e:
        lost, over, d3 = [], [], 0.0
        P.append(f"INCOMPLETE: which of the old skin is gone couldn't be worked out ({type(e).__name__}: {str(e)[:100]})")
    opened = [(_at(f), round(f.area, 4)) for f in lost]; facing = [0.0, 0.0, 0.0]
    for f in lost:
        n = f.normal_at() * f.area; facing = [facing[0] + n.X, facing[1] + n.Y, facing[2] + n.Z]
    P += [f"it opens {f.area:.3g} sq in of the old skin outside what was agreed, {_wide(f):.2g} wide on average, at {_at(f)}" for f in over]
    if d3:
        N.append(f"openings meet what was agreed within {d3:.1e} in")
    if max(d1, d2):
        N.append(f"faces that didn't move agree within {max(d1, d2):.1e} in")
    if up is not None:
        from .printed import cups
        was, now = cups(old, up), cups(new, up)
        N += [f"PRINT: {c}" for c in now if c not in was]
    return dict(problems=P, notes=N, removed=rem, added=plus, cut=cut, add=add, opened=opened, facing=facing, old=old, new=new)


def run_change(m, c, here="."):
    """Module.change: the contract against the part as it is now"""
    known = {"part", "asked", "by", "base", "may_cut", "may_add", "opens", "keep", "also"}
    if set(c) - known:
        return dict(problems=[f"CHANGE has {', '.join(sorted(set(c) - known))}, which means nothing here"], notes=[], removed=None, added=None, cut=[], add=[], opened=[])
    p = m.get(c["part"]); b = c.get("base")
    if hasattr(b, "wrapped"):
        old = b
    else:
        if not b or not b.get("sha256"):
            raise EditError("CHANGE needs base=dict(file=, sha256=): which accepted part is this a change to?")
        old = accepted(os.path.join(here, b["file"]), b["sha256"], b.get("unit", "mm"))
    up = tuple(p.build) if (p.process or "").split("+")[0].strip() == "sla" and p.build else None
    r = compare(old, p.shape, c.get("may_cut"), c.get("may_add"), c.get("opens"), c.get("keep"), up)
    if not c.get("asked") or not c.get("by"):
        r["problems"].append("CHANGE has no asked= or by=: what was asked for, and who said yes to where it may go?")
    return r


def contract_key(m, c, here="."):
    """Everything the comparison rests on: both solids, the zones, the accepted file's bytes, how it is printed. Any of them changes, and it is made again."""
    from .parts import _geom_hash
    from .release import sha
    p = m.get(c["part"]); b = c.get("base")
    said = lambda x: _geom_hash(x) if hasattr(x, "wrapped") else {str(k): said(v) for k, v in x.items()} if isinstance(x, dict) else [said(v) for v in x] if isinstance(x, (list, tuple)) else x
    f = os.path.join(here, b["file"]) if isinstance(b, dict) and b.get("file") else ""
    return repr((_geom_hash(p.shape), said(c), sha(f) if os.path.isfile(f) else "", tuple(p.build or ()), p.process))


def contract(m, released):
    """The CHANGE as a whole -> (comparison, everything that breaks it). released: the folder of the last release, to see which other parts moved."""
    c = m.change_asked; r = m.change_result(); extra = [p for p in moved_parts(m, released) or [] if p != c["part"] and p not in (c.get("also") or ())]
    return r, r["problems"] + ([f"{', '.join(extra)} changed since the last release too, and the change was to {c['part']} (also=[...] names others that were agreed)"] if extra else [])


HAD = "the accepted part has this too, so it is not this change's to fix without asking: "


def already(m, p, probs):
    """Which of the part's problems were there before. Each still counts and still shows. The ones about how it looks are marked, because a gate that asks
    for every raw corner to be broken would otherwise have the outside of an accepted part redrawn for a change to its inside. A wall, a load or a
    process finding is never waved on: it gets what the accepted part had beside it, better or worse."""
    import copy
    r = m.change_result()
    if r.get("old") is None:
        return probs
    if "had" not in r:
        from .quality import REVIEW, form_issues, part_issues
        q = copy.copy(p); q.shape = r["old"]; r["had"] = [x for x in part_issues(q) if not x.startswith(REVIEW)]; r["looks"] = {_head(x) for x in form_issues(q)} | {"faceted curve"}
    out = []
    for x in probs:
        o = next((h for h in r["had"] if _head(h) == _head(x)), None)
        out.append(x if o is None or (o == x and _head(x) not in r["looks"]) else HAD + x if o == x else f"{x} [the accepted part: {o.split(':')[0]}]")
    return out


def _head(x):
    """a finding without its numbers"""
    return re.sub(r"[\d.]+", "#", re.split(r"[(:]", x)[0]).strip()


def _few(L, n=8):
    return L[:n] + ([f"  and {len(L) - n} more like these (edit.json has them all)"] if len(L) > n else [])


def change_text(r, name=""):
    ml = 16.387064
    if r["removed"] is None:
        L = [f"{name}: no comparison"]
    else:
        L = [f"{name}: {r['removed']:.4f} in^3 taken ({r['removed'] * ml:.2f} mL), {r['added']:.4f} added ({r['added'] * ml:.2f} mL), "
             f"{r['old'].volume * ml:.2f} -> {r['new'].volume * ml:.2f} mL of solid"]
    L += _few([f"  NOT AGREED: {x}" for x in r["problems"]]) + _few([f"  opens the skin at {w}: {a} sq in" for w, a in r["opened"]]) + [f"  {x}" for x in r["notes"]]
    return "\n".join(L)


def _shade(shape, cam, mid, half, px):
    """(brightness, depth) seen from cam=(right, up, toward the eye), px square: a depth buffer, because sorting triangles by distance
    draws holes that aren't there, and a picture people judge an edit by can't do that"""
    import numpy as np
    V, T = shape.tessellate(half / 250, 0.3)
    if not T:
        return np.zeros((px, px)), np.full((px, px), -np.inf)
    P = np.array([(v.X, v.Y, v.Z) for v in V]) - mid; T = np.array(T); C = P @ np.array(cam).T
    X = (C[:, 0] / half + 1) * px / 2; Y = (1 - C[:, 1] / half) * px / 2; Z = C[:, 2]
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); L = np.linalg.norm(n, axis=1); sun = np.array(cam).T @ np.array([-0.35, 0.55, 0.76])
    lit = 0.35 + 0.65 * np.abs(n @ sun) / np.where(L > 0, L, 1)
    img, zb = np.zeros((px, px)), np.full((px, px), -np.inf)
    for (i, j, k), g in zip(T, lit):
        x, y = X[[i, j, k]], Y[[i, j, k]]; d = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        x0, x1, y0, y1 = max(int(x.min()), 0), min(int(x.max()) + 2, px), max(int(y.min()), 0), min(int(y.max()) + 2, px)
        if abs(d) < 1e-9 or x0 >= x1 or y0 >= y1:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        b1 = ((gx - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (gy - y[0])) / d; b2 = ((x[1] - x[0]) * (gy - y[0]) - (gx - x[0]) * (y[1] - y[0])) / d
        z = Z[i] + b1 * (Z[j] - Z[i]) + b2 * (Z[k] - Z[i]); w = zb[y0:y1, x0:x1]; hit = (b1 >= -1e-9) & (b2 >= -1e-9) & (b1 + b2 <= 1 + 1e-9) & (z > w)
        w[hit] = z[hit]; img[y0:y1, x0:x1][hit] = g
    return img, zb


def picture(r, path, title="", px=520):
    """Before and after from one camera, facing the skin that was opened; what was taken (red) and added (green), pale where the part hides
    it; and one section through the biggest change"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from build123d import Plane, Rectangle
    old, new = r["old"], r["new"]; bb = (old.bounding_box(), new.bounding_box())
    lo = np.array([min(getattr(b.min, a) for b in bb) for a in "XYZ"]); hi = np.array([max(getattr(b.max, a) for b in bb) for a in "XYZ"]); mid = (lo + hi) / 2
    bits = [(q, (.84, .15, .16)) for q in r["cut"]] + [(q, (.17, .63, .17)) for q in r["add"]]
    eye = np.array(r.get("facing") or (0, 0, 0), float)
    if np.linalg.norm(eye) < 0.1 and bits:
        eye = np.mean([[getattr(q.center(), a) for a in "XYZ"] for q, _ in bits], axis=0) - mid
    eye = eye / (np.linalg.norm(eye) or 1) + np.array([0.35, -0.45, 0.45 if eye[2] >= -0.5 * np.linalg.norm(eye) else -0.45]); eye /= np.linalg.norm(eye)
    right = np.cross((0, 0, 1), eye) if abs(eye[2]) < 0.98 else np.array([1.0, 0, 0]); right = right / np.linalg.norm(right); cam = (right, np.cross(eye, right), eye)
    half = 0.52 * float(np.linalg.norm(hi - lo)); blue = np.array((.62, .70, .78)); rgb = lambda g, c: np.where(g[..., None] > 0, g[..., None] * np.array(c) * 1.15, 1).clip(0, 1)
    fig, ax = plt.subplots(2, 2, figsize=(13, 11), dpi=80); a, _ = _shade(old, cam, mid, half, px); b, zb = _shade(new, cam, mid, half, px)
    third = rgb(b, blue)
    for q, c in bits:
        g, z = _shade(q, cam, mid, half, px); on = g > 0; front = on & (z >= zb - half / 100); back = on & ~front
        third[front] = rgb(g, c)[front]; third[back] = .55 * third[back] + .45 * np.array(c)
    for x, im, name in zip(ax.flat, (rgb(a, blue), rgb(b, blue), third), ("before", "after", "taken red, added green; pale where it is inside")):
        x.imshow(im); x.set_axis_off(); x.set_title(name)
    x = ax[1][1]; x.set_aspect("equal")
    if bits:
        q = max(bits, key=lambda t: t[0].volume)[0]; e = q.bounding_box().size; n = max(range(3), key=lambda k: (e.X, e.Y, e.Z)[k]); c = q.center()
        pl = Plane(origin=(c.X, c.Y, c.Z), z_dir=[(1, 0, 0), (0, 1, 0), (0, 0, 1)][n]); u, v = [k for k in range(3) if k != n]
        for s, col in ((old, "#f0a0a0"), (new, "#9fb3c8")) if r["cut"] else ((new, "#8fcf8f"), (old, "#9fb3c8")):
            cut = s & (pl * Rectangle(8 * half, 8 * half))
            for f in (cut.faces() if cut else []):
                P, T = f.tessellate(half / 500, 0.2); X = [((p.X, p.Y, p.Z)[u], (p.X, p.Y, p.Z)[v]) for p in P]
                x.tripcolor([i for i, _ in X], [j for _, j in X], T, facecolors=[0] * len(T), cmap=matplotlib.colors.ListedColormap([col]))
        x.set_xlabel("xyz"[u] + " in"); x.set_ylabel("xyz"[v] + " in"); x.set_title(f"section at {'xyz'[n]} = {(c.X, c.Y, c.Z)[n]:.3f}")
    else:
        x.set_axis_off(); x.set_title("nothing changed")
    fig.suptitle(title); fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def since(m, final, most=8, faces=500, keep=None):
    """Every part that isn't the solid in the last release, compared with it: what was taken and added, and where. Costs nothing when nothing moved.
    It is for reading. It permits nothing and refuses nothing: that is CHANGE, which has no limit on size.
    keep: a folder for the old STEP of a part that is left out for its size, because the release is about to take its place.
    -> {part number: comparison, or why there is none}, or None when there is no earlier release"""
    import shutil
    from .parts import _geom_hash, _lib_version
    from .release import sha
    if not os.path.isfile(os.path.join(final, "manifest.json")):
        return None
    try:
        man = json.load(open(os.path.join(final, "manifest.json"))); was = {k.split(" ")[0]: v for k, v in man["parts"].items()}
    except (OSError, ValueError, KeyError) as e:
        return {"the last release": f"can't be read ({type(e).__name__}), so nothing was compared with it"}
    out, n, facts = {}, 0, {}
    for p in m.parts:
        w = was.pop(p.pn, None)
        if w is None:
            out[p.pn] = "new since the last release"; continue
        if _plain(p):
            out[p.pn] = "NOT COMPARED: its fine detail isn't drawn in a preview"; continue
        same_shape = man.get("lib") == _lib_version() and w["sha1"] == _geom_hash(p.shape); how = made(p); was_how = w.get("how") or how
        new = {k: f"{was_how.get(k)} -> {how[k]}" for k in how if k not in ("sf", "note") and how[k] != was_how.get(k)}
        if new:
            facts[p.pn] = "made differently (" + ", ".join(f"{k} {v}" for k, v in new.items()) + "): strength, fits, process and weight have to be judged again, even where the shape is the same"
        elif not same_shape and how["sf"] is not None and p.fea is None and "how" not in w:
            facts[p.pn] = f"the safety factor is {how['sf']}, and the last release doesn't say what that rested on: see that the part's note= covers this shape"
        elif not same_shape and how["sf"] is not None and p.fea is None and (how["sf"], how["note"]) == (was_how.get("sf"), was_how.get("note")):
            facts[p.pn] = f"the safety factor is still written as {how['sf']} for the same reason, and the shape isn't what it was worked out on: work it out again, or say in the part's note= why it holds"
        if same_shape:
            continue
        f = os.path.join(final, w["file"]); n += 1; k = len(p.shape.faces())
        if not os.path.isfile(f) or sha(f) != man["files"].get(w["file"], {}).get("sha256"):
            out[p.pn] = "CHANGED, NOT COMPARED: the released STEP isn't there as it was released"
        elif n > most or k > faces:
            how = "a release keeps the old file, to compare by hand"
            if keep:
                os.makedirs(keep, exist_ok=True); old = shutil.copy2(f, os.path.join(keep, os.path.basename(f))); how = f"python3 -m aigineer.edit compare {old} {f}, which can take minutes"
            out[p.pn] = f"CHANGED, NOT COMPARED ({f'it has {k} faces' if k > faces else f'{most} others were'}): {how}"
        else:
            r = compare(accepted(f), p.shape)
            if r["cut"] or r["add"] or _unfinished(r):
                out[p.pn] = r
    return {**out, **{k: "gone since the last release" for k in was}, **{k + " EVIDENCE": v for k, v in facts.items()}}


def made(p):
    """how a part is made and what its strength was put at: a change in one of these is a change, whatever the shape does"""
    return dict(mat=p.mat, grade=p.grade or "", process=p.process or "", build=[round(float(v), 6) for v in p.build] if p.build else None, sf=p.sf, note=p.note or "")


def flags_since(final, qual, chk):
    """what the full check says now and didn't say in the last release, and how much of it is as it was -> (new, still there, gone)"""
    try:
        old = json.load(open(os.path.join(final, "check.json")))
    except (OSError, ValueError):
        return None
    flat = lambda q, c: {f"{k}: {x}" for k, v in q.items() for x in v} | {"CLEARANCE: " + json.dumps(x, sort_keys=True, default=str) for x in c}
    a, b = flat(old.get("quality", {}), old.get("problems", [])), flat(qual, chk)
    return sorted(b - a), sorted(a & b), sorted(a - b)


def flags_text(f):
    if f is None:
        return "no earlier check to set this one against"
    new, same, gone = f
    return "; ".join(([f"{len(new)} NEW: " + " | ".join(x[:300] for x in new[:6])] if new else ["none new"]) + ([f"{len(same)} as in the last release"] if same else []) + ([f"{len(gone)} gone"] if gone else []))


def _unfinished(r):
    """why this comparison doesn't show what stayed as it was, or None"""
    if isinstance(r, str):
        return r if "NOT COMPARED" in r else None
    return next((x for x in r["problems"] if x.startswith("INCOMPLETE") or "can't be compared" in x or "not one valid solid" in x), None)


def since_text(d):
    if d is None:
        return "there is none here to compare with"
    L, no = [], [k for k, r in d.items() if _unfinished(r)]
    for pn, r in d.items():
        if isinstance(r, str):
            L.append(f"{pn}: {r}"); continue
        if pn in no:
            L.append(f"{pn}: " + (_unfinished(r) if _unfinished(r).startswith("INCOMPLETE") else "INCOMPLETE: " + _unfinished(r)))
            if r["removed"] is None:
                continue
        L.append(f"{pn}: {r['removed']:.4g} in^3 taken, {r['added']:.4g} added" + (", as far as it could be told" if pn in no else "; the rest is the same solid, to 0.0001 in"))
        for w, bits in (("taken", r["cut"]), ("added", r["add"])):
            L += [f"  {w} {q.volume:.3g} at {_at(q)}" for q in bits[:8]] + ([f"  and {len(bits) - 8} more {w}"] if len(bits) > 8 else [])
    return "\n".join(L + ([f"NOT ALL COMPARED: {len(no)} changed part(s) weren't, or not to the end ({', '.join(no)}). Nothing here shows that the rest of them stayed as it was"] if no else [])) or "no part differs from it"


# ---------------- a build that stops short of a release ----------------
def _plain(p):
    """its fine detail (teeth, threads) isn't drawn yet, so it can't be held against a released part that has it"""
    return p.detail is not None and not getattr(p, "_detailed", False)


def moved_parts(m, released):
    """part numbers whose geometry differs from the release in this folder, or None if there is no whole release to compare with"""
    from .parts import _geom_hash, _lib_version
    try:
        man = json.load(open(os.path.join(released, m.name, "manifest.json")))
    except (OSError, ValueError):
        return None
    was = {k.split(" ")[0]: v["sha1"] for k, v in man["parts"].items()}
    return [p.pn for p in m.parts if was.get(p.pn) != _geom_hash(p.shape) and not _plain(p)] + [k for k in was if k not in {p.pn for p in m.parts}] if man.get("parts") else None


def the_spec():
    """the SPEC the named features read"""
    from .buildcache import _Tracked
    return next((object.__getattribute__(v, "_obj") for f in FEATURES.values() for v in f["fn"].__globals__.values() if isinstance(v, _Tracked)), None)


def source():
    """{file: SHA-256} of the project's own modules in this build, so a map or a package can tell whether it is still about them"""
    from .release import sha
    main = getattr(sys.modules.get("__main__"), "__file__", None); main = RUNNING or main
    if not main or not os.path.isfile(main):
        return {}
    here = os.path.dirname(os.path.abspath(main)); own = {os.path.abspath(main)} | {os.path.abspath(f) for f in (getattr(x, "__file__", None) for x in list(sys.modules.values())) if f and os.path.dirname(os.path.abspath(f)) == here}
    return {os.path.basename(f): sha(f) for f in sorted(own) if f.endswith(".py")}


RUNNING = None           # the section this process is running for a try, a map or a release


def stop_short(m, stage, out_dir):
    """What Module.export does when AIGINEER_STAGE says preview or check: no release, and nothing that could be taken for one."""
    from . import buildcache as bc
    if stage not in STAGES:
        raise EditError(f"AIGINEER_STAGE={stage}: say {' or '.join(STAGES)}")
    t0 = time.time(); root = os.path.join(out_dir, f"{m.name}.{stage}"); shutil.rmtree(root, ignore_errors=True); os.makedirs(root)
    spec = the_spec()
    if FEATURES:
        open(os.path.join(root, "FEATURES.md"), "w").write(map_text(m, spec))
    if stage == "map":                                 # the names and numbers only: nothing is compared, checked or drawn
        json.dump(dict(stage=stage, release=False, module=m.name, features=index(m, spec), quality={"MAP": ["nothing was checked"]}), open(os.path.join(root, "edit.json"), "w"), indent=1, default=str)
        m.last_quality, m.last_check_mode = {"MAP": ["nothing was checked"]}, stage
        return root, m.mass_report(), [], []
    c = getattr(m, "change_asked", None); moved = moved_parts(m, os.environ.get("AIGINEER_RELEASED", out_dir)); r, bad = None, []
    if c is not None:
        r, bad = contract(m, os.environ.get("AIGINEER_RELEASED", out_dir))
    last = since(m, os.path.join(os.environ.get("AIGINEER_RELEASED", out_dir), m.name)); shown = next(((k, v) for k, v in (last or {}).items() if not isinstance(v, str) and v["removed"] is not None), None)
    chk, qual = [dict(kind="PREVIEW: clearance not checked")], {"PREVIEW": ["not checked: this is a drawing to look at"]}
    if stage == "check":
        chk, qual, _ = m.check_changed(detail=True)
    t1 = time.time()
    try:
        if r and r["removed"] is not None:
            picture(r, os.path.join(root, "change.png"), f"{m.name} {c['part']}: {c.get('asked', '')} ({stage.upper()}, not a release)")
        elif shown:
            picture(shown[1], os.path.join(root, "change.png"), f"{m.name} {shown[0]}: since the last release ({stage.upper()}, not a release)")
        else:
            from .render import render
            render(m, os.path.join(root, "look.png"), only=[p for p in moved or [] if any(q.pn == p for q in m.parts)] or None)
    except Exception as e:                             # the comparison stands without its picture, and says so
        print(f"no picture ({type(e).__name__}: {str(e)[:80]})")
    mr = m.mass_report()
    at = lambda p: [round(v, 4) for b in [p.shape.bounding_box()] for v in (b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z)]
    d = dict(stage=stage, release=False, module=m.name, where={p.pn: dict(name=p.name, group=p.group, box=at(p), src=getattr(p, "src", "") or "", bought=p.process == "bought") for p in m.parts}, mass_lb=mr["mass_lb"], moved_parts=moved, unrecorded=unrecorded(m), source=source(), not_agreed=bad, rebuilt=[f"{f}: {w}" for f, w, _ in bc.MISSES], reused=bc.STATS["hits"],
             removed_in3=r and r["removed"], added_in3=r and r["added"], clearance=chk, quality=qual, review=getattr(m, "review", {}) if stage == "check" else {},
             since={k: v if isinstance(v, str) else dict(taken=v["removed"], added=v["added"]) for k, v in (last or {}).items()}, features=index(m, spec), drives={k: drives(m, k) or drives(m, k.rpartition(".")[0]) for k in getattr(spec, "EDIT", None) or {}}, seconds=dict(compare_and_check=round(t1 - t0, 1), pictures=round(time.time() - t1, 1)))
    json.dump(d, open(os.path.join(root, "edit.json"), "w"), indent=1, default=str)
    print(f"{stage.upper()} (not a release) in {root}: mass {mr['mass_lb']} lb; redrawn: {', '.join(f.split('.')[-1] for f, _, _ in bc.MISSES) or 'nothing'}; {bc.STATS['hits']} from the cache; "
          f"parts that differ from the release: {'no release to compare with' if moved is None else ', '.join(moved) or 'none'}")
    if r:
        print(change_text(r, c["part"]))
    if last or last is None or moved == []:
        print("Since the last release, " + since_text(last))
    for b in bad[len(r["problems"]) if r else 0:]:
        print("  NOT AGREED:", b)
    m.last_quality, m.last_check_mode = qual, stage
    return root, mr, chk, [q for q in moved or []]


def _load(path, name="_spec_"):
    import importlib.util
    sp = importlib.util.spec_from_file_location(name, path); mod = importlib.util.module_from_spec(sp)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path))); sys.dont_write_bytecode = True
    try:
        sp.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    return mod


def copy_for_try(section, spec_name="spec.py"):
    """<module>/.try/work: the python files copied, everything else linked. The accepted source is not touched."""
    here = os.path.dirname(os.path.abspath(section)); work = os.path.join(here, ".try", "work")
    shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    for x in os.listdir(here):
        if x.startswith((".", "__")) or x == "out":
            continue
        a = os.path.join(here, x)
        shutil.copy2(a, work) if x.endswith(".py") else os.symlink(a, os.path.join(work, x))
    return here, work


def run_section(path, **env):
    """Run a section in this process, as if it were started by itself: loading the CAD kernel takes longer than a small edit does, so it is loaded once.
    One process runs one section."""
    import runpy
    import aigineer.edit as E
    from . import buildcache as bc
    bc.CACHE_DIR = os.path.abspath(bc.CACHE_DIR); E.RUNNING = path
    for k, v in dict(env, AIGINEER_LIB=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), AIGINEER_CACHE=bc.CACHE_DIR).items():
        os.environ[k] = v
    os.environ.pop("AIGINEER_RESULT_ID", None); argv, sys.argv = sys.argv, [path]; sys.dont_write_bytecode = True
    here = os.path.dirname(os.path.abspath(path)); mine = {x[:-3] for x in os.listdir(here) if x.endswith(".py")}; sys.path.insert(0, here)
    for x in mine:
        sys.modules.pop(x, None)
    try:
        runpy.run_path(path, run_name="__main__")
        for x in mine:                                 # a build that read somebody else's copy of the SPEC would show the old value and look fine
            f = getattr(sys.modules.get(x), "__file__", None)
            if f and os.path.realpath(os.path.dirname(f)) != os.path.realpath(here):
                raise EditError(f"the build used {f}, not the {x}.py beside the section")
    except SystemExit as e:
        if e.code:
            raise EditError(f"the build stopped (exit {e.code})")
    except EditError:
        raise
    except Exception as e:
        import traceback
        at = [f for f in traceback.extract_tb(e.__traceback__) if os.path.dirname(os.path.abspath(f.filename)) == os.path.dirname(os.path.abspath(path))]
        raise EditError(f"the build stopped: {type(e).__name__}: {str(e)[:600]}" + (f" ({os.path.basename(at[-1].filename)}:{at[-1].lineno})" if at else "")) from e
    finally:
        sys.argv = argv


def staged(section, stage, patch=None, spec_name="spec.py", own=False):
    """Draw the section in a copy, with the patch if there is one -> (edit.json, its folder)"""
    here, work = copy_for_try(section, spec_name)
    if patch:
        write(patch, os.path.join(work, spec_name), _load(os.path.join(here, spec_name)), own)
    run_section(os.path.join(work, os.path.basename(section)), AIGINEER_STAGE=stage, AIGINEER_RELEASED=os.path.join(here, "out"))
    got = [os.path.join(d, "edit.json") for d, _, fs in os.walk(os.path.join(work, "out")) if "edit.json" in fs]
    if not got:
        raise EditError("the build wrote nothing. The accepted design is as it was")
    return json.load(open(got[0])), os.path.dirname(got[0])


def _rests(patch, ix):
    sets = {s["at"] for s in patch["set"]}; plain = lambda v: isinstance(v, (int, float, str, bool, list))
    return {p: v for f in ix.values() if sets & set(f["reads"]) for p, v in f["reads"].items() if p not in sets and plain(v)}


def try_patch(section, patch, check=False, spec_name="spec.py", every=False, own=False):
    """Draw the patched design in a copy and compare it. -> (its results, their folder, the patch with what it rests on)"""
    from .release import sha
    here = os.path.dirname(os.path.abspath(section)); d, root = staged(section, "check" if check else "preview", patch, spec_name, own)
    alone = only_change(os.path.join(here, "out", d["module"]), d["source"], spec_name, sha(os.path.join(here, spec_name)))
    one_part(reach([d["drives"].get(s["at"]) for s in patch["set"]], d["moved_parts"], d["unrecorded"], alone), patch, every)
    patch = {**patch, "rests_on": _rests(patch, d["features"])}
    json.dump(patch, open(os.path.join(here, ".try", "patch.json"), "w"), indent=1)
    return d, root, patch


def one_part(parts, patch, every):
    driven, others = parts
    if len(driven) + len(others) > 1 and not every:
        what = (f"shapes {', '.join(driven)}" + (f", and {', '.join(others)} moved as well" if others else "")) if driven else f"moves {', '.join(others)}"
        raise EditError(f"{', '.join(s['at'] for s in patch['set'])} {what}: say --all if every one is meant, or give the one a number of its own")


def release_patch(section, patch, spec_name="spec.py", every=False, own=False):
    """Put the patch in the SPEC and make the full release from it. If the release isn't made, for any reason, the SPEC goes back as it was."""
    import aigineer.edit as E
    here = os.path.dirname(os.path.abspath(section)); sp = os.path.join(here, spec_name); was = open(sp, "rb").read(); os.makedirs(os.path.join(here, ".try"), exist_ok=True)
    open(os.path.join(here, ".try", "spec.before"), "wb").write(was)
    write(patch, sp, _load(sp), own); mine = open(sp, "rb").read(); E.PATCHING = dict(patch=patch, every=every, done=False, spec=spec_name, before=hashlib.sha256(was).hexdigest()); os.environ.pop("AIGINEER_STAGE", None)
    try:
        run_section(os.path.abspath(section))
        if not E.PATCHING["done"]:
            raise EditError("the section made no release")
        json.dump({**patch, "rests_on": E.PATCHING["rests_on"]}, open(os.path.join(here, ".try", "patch.json"), "w"), indent=1)
    except BaseException:
        if not E.PATCHING["done"]:
            if open(sp, "rb").read() == mine:
                open(sp, "wb").write(was)
            else:
                print(f"{spec_name} was edited by somebody else meanwhile, so it was left alone. What it was before is .try/spec.before")
        raise
    finally:
        E.PATCHING = None


def before_publish(m, released):
    """Module.export asks this once everything is drawn: does the number that was changed shape only what was meant?"""
    if PATCHING:
        p = PATCHING["patch"]; ix = index(m, the_spec()) if FEATURES else {}
        got = [drives(m, s["at"]) or drives(m, s["at"].rpartition(".")[0]) for s in p["set"]]; alone = only_change(os.path.join(released, m.name), source(), PATCHING["spec"], PATCHING["before"])
        one_part(reach(got, moved_parts(m, released), unrecorded(m), alone), p, PATCHING["every"])
        for s in p["set"]:
            also = [k for k, f in ix.items() if s["at"] in f["reads"]]
            print(f"{s['at']}: {s['was']} -> {s['to']} {s['unit']}" + (f", read by {', '.join(also)}" if also else ""))
        PATCHING["rests_on"] = _rests(p, ix)


def main(a=None):
    P = argparse.ArgumentParser(prog="python3 -m aigineer.edit"); P.add_argument("do", choices=("release", "map", "try", "accept", "undo", "compare")); P.add_argument("section"); P.add_argument("patch", nargs="?")
    P.add_argument("--set", action="append", default=[]); P.add_argument("--check", action="store_true"); P.add_argument("--all", action="store_true"); P.add_argument("--by", default=""); P.add_argument("--spec", default="spec.py")
    o = P.parse_args(a); t0 = time.time(); here = os.path.dirname(os.path.abspath(o.section)); sp = os.path.join(here, o.spec)
    try:
        if o.do == "compare":                          # two STEP files in one frame: a part too big for the automatic look, or one somebody changed elsewhere
            r = compare(accepted(o.section), accepted(o.patch or "")); r["problems"] = [x for x in r["problems"] if "agreed" not in x]; print(change_text(r, os.path.basename(o.patch)))
            print("\n".join(_few([f"  {w} {q.volume:.3g} at {_at(q)}" for w, b in (("taken", r["cut"]), ("added", r["add"])) for q in b], 20)) or ("  no difference was found, but the comparison didn't finish" if r["problems"] else "  the same solid, to 0.0001 in")); return 1 if r["problems"] else 0
        if o.do == "map":
            print(map_now(o.section, o.spec)); return 0
        p = json.load(open(o.patch)) if o.patch else make_patch(dict(re.split(r"(?<=[^=])=", s, maxsplit=1) for s in o.set), _load(sp), o.by)
        own = not o.patch or os.path.dirname(os.path.abspath(o.patch)) == os.path.join(here, ".try")      # made here, not sent by somebody
        for s in p.get("set", []) if own else []:
            if s["at"] not in (getattr(_load(sp), "EDIT", None) or {}):
                print(f"{s['at']} has no limits in the SPEC's EDIT table: nothing here knows how far it may go")
        if o.do == "try":
            d, root, p = try_patch(o.section, p, o.check, o.spec, o.all, own)
            print(f"{d['stage'].upper()} in {time.time() - t0:.1f} s. Pictures and edit.json: {root}. Nothing outside .try has changed; the patch is .try/patch.json")
            return 1 if d["not_agreed"] else 0
        if o.do == "release":
            release_patch(o.section, p, o.spec, o.all, own)
            print(f"RELEASED in {time.time() - t0:.1f} s; {o.spec} has the new value. `undo {o.section} {os.path.relpath(os.path.join(here, '.try', 'patch.json'))}` puts the old one back"); return 0
        write(flip(p) if o.do == "undo" else p, sp, _load(sp), own)
        print(f"{o.do}: " + ", ".join(f"{s['at']} = {s['was'] if o.do == 'undo' else s['to']}" for s in p["set"]) + f" in {o.spec}. Export when you want a release")
        return 0
    except (EditError, OSError, ValueError) as e:
        print("STOPPED:", e); return 2


def map_now(section, spec_name="spec.py"):
    """The map from the last release if every source file is still the one it was made from, else a new one"""
    from .parts import _lib_version
    from .release import sha
    here = os.path.dirname(os.path.abspath(section)); out = os.path.join(here, "out")
    for n in sorted(os.listdir(out)) if os.path.isdir(out) else []:
        f = os.path.join(out, n, "FEATURES.md")
        try:
            man = json.load(open(os.path.join(out, n, "manifest.json"))); src = man["source"]
        except (OSError, ValueError, KeyError):
            continue
        if os.path.isfile(f) and os.path.basename(section) in src and man["lib"] == _lib_version() and all(os.path.isfile(os.path.join(here, k)) and sha(os.path.join(here, k)) == v for k, v in src.items()):
            return open(f).read()
    d, root = staged(section, "map", None, spec_name); f = os.path.join(root, "FEATURES.md")
    return open(f).read() if os.path.isfile(f) else "no feature is named in this section"


if __name__ == "__main__":
    sys.exit(main())
