"""Everything besides geometry that can change a check's answer: the rule tables and limits, as they are in memory now.

A project may add a process or a material, or a session may change a limit, without editing a file. These values go to the
check workers, so they judge by the same rules as the process that asked, and into the key of every saved result, so a result
made under other rules is not used."""
import hashlib, importlib

MODULES = ("standards", "profiles", "quality", "dfm", "toolfit", "printed", "sheet", "sheetflat", "shapes", "nearby", "checkrun")
NOT_RULES = {"STATS", "MIN_PARALLEL_SECONDS", "WORKER_MEM_GB", "SPLIT_SECONDS"}      # they change the time taken, not the answer
SCREEN_ONLY = "nearby"               # limits of the mesh screen: a full check never uses them


def _plain(v):
    if v is None or isinstance(v, (bool, int, float, str, bytes)):
        return True
    if isinstance(v, (tuple, list, set, frozenset)):
        return all(_plain(x) for x in v)
    return isinstance(v, dict) and all(_plain(k) and _plain(x) for k, x in v.items())


def current():
    out = {}
    for m in MODULES:
        mod = importlib.import_module("aigineer." + m)
        out[m] = {k: v for k, v in vars(mod).items() if k.isupper() and k not in NOT_RULES and _plain(v)}
    return out


def apply(d):
    """make this process judge by those values, in place, since other modules hold the same tables"""
    for m, vals in d.items():
        mod = importlib.import_module("aigineer." + m)
        for k, v in vals.items():
            have = getattr(mod, k, None)
            if have == v and type(have) is type(v):
                continue
            if isinstance(have, dict) and isinstance(v, dict):
                have.clear(); have.update(v)
            else:
                setattr(mod, k, v)


def _text(v):
    if isinstance(v, dict):
        return "{" + ",".join(f"{k!r}:{_text(v[k])}" for k in sorted(v, key=repr)) + "}"
    if isinstance(v, (set, frozenset)):
        return "{" + ",".join(sorted(map(repr, v))) + "}"
    if isinstance(v, (tuple, list)):
        return "(" + ",".join(map(_text, v)) + ")"
    return repr(v)


def key(screen):
    """Short id of the rules in force; screen=True adds the mesh screen's own limits."""
    return hashlib.sha256(_text({m: v for m, v in current().items() if screen or m != SCREEN_ONLY}).encode()).hexdigest()[:12]
