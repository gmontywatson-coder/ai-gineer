"""Fabrication profiles: a shop's own standard, chosen by name, never assumed.

    use_profile("grid_tube")                       one or more, by name or by the path of a .json file laid out the same way
    use_profile()                                  none: only the general rules

The library itself knows processes and their limits. What belongs to one kind of shop (box tube drilled on a half inch
grid, what that shop pays for a cut, the product names it uses for motors) sits in a file under profile_data/ and does
nothing until a build picks it. The rows in force are plain data: they travel to the check workers and are part of the key
of every saved result (settings.py), so a result made under one profile is never used under another."""
import hashlib, json, os

from .standards import PROCESS

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile_data")
ACTIVE = {}          # name -> the whole profile, as read
_on_shelf = {}       # what shelf() has read: not a rule, so not in capitals (settings.py takes every capital name for one)


def shelf():
    """Every profile that comes with the library: {name: profile}"""
    if not _on_shelf:
        for fn in sorted(os.listdir(HERE)):
            if fn.endswith(".json"):
                _on_shelf[fn[:-5]] = _read(os.path.join(HERE, fn))
    return _on_shelf


def _read(path):
    with open(path) as f:
        p = json.load(f)
    if not p.get("name") or "revision" not in p:
        raise ValueError(f"{path}: a fabrication profile needs a name and a revision")
    return p


def use_profile(*names):
    """Judge by these profiles from here on, and by no other. Call it once, before the first part."""
    want = {}
    for n in names:
        p = _read(n) if str(n).endswith(".json") else shelf().get(n)
        if p is None:
            raise ValueError(f"no fabrication profile '{n}'. There are: {', '.join(shelf())}, or give the path of a .json file")
        want[p["name"]] = json.loads(json.dumps(p))
    keep = {k for k in PROCESS if not any(k in p.get("process", {}) for p in ACTIVE.values())}
    clash = [k for p in want.values() for k in p.get("process", {}) if k in keep]
    if clash:
        raise ValueError(f"the profile would replace the library's own process {clash[0]}: give it another name")
    for k in [k for k in PROCESS if k not in keep]:
        del PROCESS[k]
    ACTIVE.clear(); ACTIVE.update(want)
    for p in want.values():
        PROCESS.update(p.get("process", {}))
    return list(want)


def stamp():
    """Which profiles are in force, with their revision and a hash of what they say: 'none' without one."""
    return ", ".join(f"{n} rev {p['revision']} ({hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()[:8]})"
                     for n, p in sorted(ACTIVE.items())) or "none"


def resolve(process, strict=True):
    """The process under its present name. A name that moved into a profile stops the build until the profile is chosen,
    since its checks would otherwise be skipped without a word. strict=False leaves it as written: quality.process_issues
    then fails the part."""
    out = []
    for w in (process or "").split("+"):
        k = w.strip()
        new = next((p["was"][k] for p in ACTIVE.values() if k in p.get("was", {})), None)
        if strict and new is None and k not in PROCESS:
            home = needs(k)
            if home:
                name = shelf()[home]["was"].get(k, k)
                raise ValueError(f"process '{k}' " + ("belongs to" if name == k else f"is now '{name}' in") + f" the fabrication profile '{home}': add "
                                 f"use_profile('{home}') before the first part (its checks and prices come with it), or "
                                 "name another process")
        out.append(w.replace(k, new) if new else w)
    return "+".join(out)


def needs(process):
    """The profile on the shelf that a process belongs to, or '' (it's the library's own, or nobody's)."""
    return next((n for n, p in shelf().items() if process in p.get("process", {}) or process in p.get("was", {})), "")


def words(kind):
    """Extra names a profile gives for a class of bought part: words('motor')"""
    return tuple(w for p in ACTIVE.values() for w in p.get("component_words", {}).get(kind, ()))


def rates():
    """The price and time table of the profile in force."""
    t = [p["rates"] for p in ACTIVE.values() if p.get("rates")]
    if len(t) != 1:
        raise ValueError("no shop's prices are in force: pick a profile that has them (use_profile('grid_tube')) or pass "
                         "shop=, a table laid out like that profile's rates" if not t else
                         "two of the chosen profiles have prices: pass shop= with the one to use")
    return t[0]
