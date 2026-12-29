"""What a drawn thing costs, how long a shop needs for it, and how long a part takes to swap: from its own parts list, so two ways of building the same thing are counted the same way.

    t = tally(rows)                 rows: a module's BOM.csv as dicts
    swap([("undo", 4), ("slide out", 1)])   minutes for one job on the bench or in the pit

Every rate is an estimate for a school shop with a saw, a drill press, a router and printers, unless a price says where it was read. Counting two ways with the same rates tells which is dearer far better than it tells what either costs.
"""
import csv, re

# dollars: (maker's page, read 2026-12-29) or (est)
FOOT = {"2 x 1 x 0.0625": 6.38, "2 x 1 x 0.125": 14.30, "1 x 1 x 1/16": 5.36, "1 x 1 x 1/8": 8.17, "1-1/2 x 1-1/2 x 1/8": 11.0}
CUT = dict(laser=(3.0, 9.0), sheet_metal=(9.0, 14.0), cnc=(22.0, 30.0), tube_frc=(0.0, 0.0), fdm=(0.3, 14.0))      # (est) a part ordered in the tens: dollars, and dollars a pound on top. One published example: 3.29 each for ten 3.6 x 2.5 x 3/16 plates
BOUGHT = [("pulley", 13.99), ("idler", 14.0), ("belt, 5m", 22.0), ("chain,", 9.0), ("rope,", 2.0), ("sprocket", 12.0), ("gear,", 24.0), ("pinion", 16.0), ("collar", 6.0), ("shaft,", 14.0), ("bearing", 2.0), ("shoulder screw", 2.2),
          ("eye bolt", 1.8), ("standoff", 1.6), ("cross rod", 3.0), ("dowel", 0.4), ("rivet, ", 0.15), ("pad", 0.4), ("shim", 1.0), ("screw", 0.45), ("bolt", 0.45), ("washer", 0.10), ("", 1.0)]
HOURS = dict(tube_frc=(0.35, 0.02), laser=(0.10, 0.0), sheet_metal=(0.15, 0.0), cnc=(0.45, 0.0), fdm=(0.12, 0.0))      # (est) hands-on time for each part; for a milled part it is loading, turning over, deburring and tapping
SETUP = dict(cnc=2.0, laser=0.5, sheet_metal=0.3, fdm=0.2, tube_frc=0.5)      # (est) once for every different part made that way
PUT_ON = [("rivet, ", 0.025), ("screw", 0.02), ("bolt", 0.02), ("bearing", 0.03), ("eye bolt", 0.05), ("", 0.02)]
NEEDS = dict(cnc="router or mill", laser="sheet vendor", sheet_metal="sheet vendor", fdm="printer", tube_frc="saw and drill")
DAYS = dict(cnc=7, laser=4, sheet_metal=6, fdm=2, tube_frc=1, bought=5)      # (est; the sheet vendor prints 2 to 4 days for cutting, 1 to 2 more to bend, 2 to 7 for milling)
UNDO = {"turn a screw out and back": 0.8, "draw a rivet and set it again": 2.5, "slide a stage out and back": 6.0, "set a chain, belt or rope tight": 2.5, "tie off a rope end": 2.0, "set a guide's gap": 1.0, "unplug and plug a motor": 1.0, "block the lift up": 1.0, "press a bearing": 1.0, "line gears up": 3.0}


def _first(name, table):
    n = name.lower()
    return next(v for k, v in table if k in n)


def kind_of(r):
    """The part's drawing, without left and right: how many different set-ups it asks for."""
    return re.sub(r"^\S+ ", "", r["Name (Onshape)"]).split(",")[0]


def tally(rows, skip=(), rates=None, prices=()):
    """-> dict(usd, hours, days, needs, lb, parts, made, by). skip: words in the names of parts every way has alike, left out. prices: [(word in the name, dollars)] looked at before the list here."""
    R = dict(HOURS, **(rates or {})); usd = h = lb = 0.0; seen, needs, n = {}, set(), 0; by = {}
    for r in rows:
        nm = r["Name (Onshape)"]; q = int(float(r.get("Qty") or 1)); p = r["Process"]; w = float(r.get("Mass lb") or 0)
        if any(s in nm.lower() for s in skip) or "space claim" in nm and "elt" not in nm and "hain" not in nm and "ope" not in nm:
            continue
        n += q
        if p == "bought":
            c = _first(nm, list(prices) + BOUGHT); t = _first(nm, PUT_ON)
        else:
            a, b = CUT.get(p, (5.0, 10.0)); c = a + b * w
            if p == "tube_frc":
                L = re.search(r"tube x ([\d.]+)", nm); size = next((v for k, v in FOOT.items() if k in nm), 5.36); c = size * (float(L.group(1)) if L else 12.0) / 12
            t = R.get(p, (0.2, 0))[0]; k = (p, kind_of(r)); seen[k] = seen.get(k, 0) + q; needs.add(NEEDS.get(p, p))
        usd += c * q; h += t * q; by.setdefault(p, [0, 0.0, 0.0]); by[p][0] += q; by[p][1] += c * q; by[p][2] += t * q
        if "space claim" not in nm:
            lb += w * q
    h += sum(SETUP.get(p, 0.3) for p, _k in seen)
    return dict(usd=round(usd), hours=round(h, 1), days=max([DAYS["bought"]] + [DAYS.get(p, 5) for p, _ in seen]), needs=sorted(needs), lb=round(lb, 2), parts=n, made=len(seen), by={k: (a, round(b), round(c, 1)) for k, (a, b, c) in by.items()})


def read(path):
    return list(csv.DictReader(open(path)))


def swap(steps):
    """steps: [(one of UNDO, how many)] -> minutes"""
    return round(sum(UNDO[k] * n for k, n in steps), 1)
