"""What a drawn thing costs, how long a shop needs for it, and how long a part takes to swap: from its own parts list, so two ways of building the same thing are counted the same way.

    use_profile("grid_tube")        whose prices and hours: a fabrication profile (profiles.py), or shop= with a table of your own
    t = tally(rows)                 rows: a module's BOM.csv as dicts
    swap([("undo", 4), ("slide out", 1)])   minutes for one job on the bench

There is no price in here: what a cut costs and how long it takes belongs to a shop. Counting two ways with the same rates tells which is dearer far better than it tells what either costs.
"""
import csv, re

from . import profiles as _profiles

UNDO = {"turn a screw out and back": 0.8, "draw a rivet and set it again": 2.5, "slide a stage out and back": 6.0, "set a chain, belt or rope tight": 2.5, "tie off a rope end": 2.0, "set a guide's gap": 1.0, "unplug and plug a motor": 1.0, "block the lift up": 1.0, "press a bearing": 1.0, "line gears up": 3.0}


def _first(name, table):
    n = name.lower()
    return next(v for k, v in table if k in n)


def kind_of(r):
    """The part's drawing, without left and right: how many different set-ups it asks for."""
    return re.sub(r"^\S+ ", "", r["Name (Onshape)"]).split(",")[0]


def tally(rows, skip=(), rates=None, prices=(), shop=None):
    """-> dict(usd, hours, days, needs, lb, parts, made, by). skip: words in the names of parts every way has alike, left out. prices: [(word in the name, dollars)] looked at before the shop's own list. rates: hours for a process, over the shop's. shop: a whole table, in place of the chosen profile's."""
    S = shop or _profiles.rates(); R = dict(S["hours"], **(rates or {})); usd = h = lb = 0.0; seen, needs, n = {}, set(), 0; by = {}
    for r in rows:
        nm = r["Name (Onshape)"]; q = int(float(r.get("Qty") or 1)); p = r["Process"] if r["Process"] in S["cut"] else _profiles.resolve(r["Process"]); w = float(r.get("Mass lb") or 0)
        if any(s in nm.lower() for s in skip) or "space claim" in nm and "elt" not in nm and "hain" not in nm and "ope" not in nm:
            continue
        n += q
        if p == "bought":
            c = _first(nm, list(prices) + S["bought"]); t = _first(nm, S["put_on"])
        else:
            a, b = S["cut"].get(p, S["cut_other"]); c = a + b * w
            if p in S["by_foot"]:
                L = re.search(S["by_foot"][p], nm); size = next((v for k, v in S["foot"].items() if k in nm), S["foot_other"]); c = size * (float(L.group(1)) if L else 12.0) / 12
            t = R[p][0] if p in R else S["hours_other"]; k = (p, kind_of(r)); seen[k] = seen.get(k, 0) + q; needs.add(S["needs"].get(p, p))
        usd += c * q; h += t * q; by.setdefault(p, [0, 0.0, 0.0]); by[p][0] += q; by[p][1] += c * q; by[p][2] += t * q
        if "space claim" not in nm:
            lb += w * q
    h += sum(S["setup"].get(p, S["setup_other"]) for p, _k in seen)
    return dict(usd=round(usd), hours=round(h, 1), days=max([S["days"]["bought"]] + [S["days"].get(p, S["days_other"]) for p, _ in seen]), needs=sorted(needs), lb=round(lb, 2), parts=n, made=len(seen), by={k: (a, round(b), round(c, 1)) for k, (a, b, c) in by.items()})


def read(path):
    return list(csv.DictReader(open(path)))


def swap(steps):
    """steps: [(one of UNDO, how many)] -> minutes"""
    return round(sum(UNDO[k] * n for k, n in steps), 1)
