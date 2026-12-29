"""A driven surface pressed on something it has to move: what limits it, and what still has to be measured.

Use it for any gripping face: a roller on a part, a gripper pad, a feed wheel, a belt over a pulley. Units are whatever you
pass, as long as they agree (lbf, in, in-lbf; or N, mm, N-mm).

- The two bodies, the skin, what is behind it and the frame are springs in a row. The one normal force squeezes all of them, so
  the closure you set is shared out and the softest takes nearly all of it.
- The push along the surface is the least of three: friction on the piece, the drive's torque, and what gets from the core to
  the skin. A better skin does nothing once one of the other two is the least.
- Friction is not known until it is measured on this pair of surfaces. Hardness does not give it: `friction()` refuses. With
  friction open the answer is the friction that would be needed, and that number is what a test has to beat.
- Nothing here passes a design. The answer is "screened out" or "needs experiment".
"""
import math
from dataclasses import dataclass

KINDS = ("vendor", "measured", "team report", "calculated", "unverified")
SCREENED, TEST = "screened out", "needs experiment"


# ------------------------------------------------------------------------------------------ numbers that say where they came from
@dataclass(frozen=True)
class Val:
    """A number with its low and high ends, the kind of evidence behind it, and where to look it up."""
    v: float
    kind: str = "unverified"
    src: str = ""
    lo: float = None
    hi: float = None

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"kind of evidence must be one of {KINDS}, got {self.kind!r}")
        for x in (self.v, self.lo, self.hi):
            if x is not None and (isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x)):
                raise ValueError(f"not a finite number: {x!r}")
        if self.kind in ("vendor", "measured", "team report") and not self.src:
            raise ValueError(f"{self.kind} evidence needs its source")
        if not self.low <= self.v <= self.high:
            raise ValueError("lo <= v <= hi")

    @property
    def low(self):
        return self.v if self.lo is None else self.lo

    @property
    def high(self):
        return self.v if self.hi is None else self.hi


def as_val(x):
    """A bare number is taken as unverified, and says so in the answer."""
    return x if isinstance(x, Val) else Val(x)


def friction(v, kind, src, lo=None, hi=None):
    """A friction coefficient, low end first in mind. Only a test on this pair of surfaces (or a report of one) gives it; anything worked out
    from hardness is refused, and a guess stays marked as one."""
    s = src.lower()
    if kind in ("calculated", "vendor") or any(w in s for w in ("durometer", "shore", "hardness")):
        raise ValueError("friction is measured on the two surfaces it is for. Hardness or a catalog figure does not give it: leave it open (mu=None)")
    return Val(v, kind, src, lo, hi)


def _pos(name, x, zero=False):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0 or (x == 0 and not zero):
        raise ValueError(f"{name} must be a finite number {'of 0 or more' if zero else 'above 0'}, got {x!r}")
    return float(x)


# ------------------------------------------------------------------------------------------ springs in a row
class Curve:
    """A measured force against closure for one body, straight between the points. Outside the points it refuses to answer."""

    def __init__(self, points, src):
        p = sorted((float(a), float(b)) for a, b in points)
        if len(p) < 2 or p[0] != (0.0, 0.0) or any(b[0] <= a[0] or b[1] <= a[1] for a, b in zip(p, p[1:])):
            raise ValueError("a curve starts at (0, 0) and rises")
        if not src:
            raise ValueError("a measured curve needs its source")
        self.p, self.src, self.kind = p, src, "measured"

    def give(self, F):
        if F > self.p[-1][1] + 1e-9:
            raise ValueError(f"force {F:.3g} is past the end of the measured curve ({self.p[-1][1]:.3g})")
        for (x0, f0), (x1, f1) in zip(self.p, self.p[1:]):
            if F <= f1 + 1e-12:
                return x0 + (x1 - x0) * (F - f0) / (f1 - f0)
        return self.p[-1][0]


def _give(body, F, end):
    if isinstance(body, Curve):
        return body.give(F)
    return F / _pos("stiffness", getattr(as_val(body), end))


def squeeze_force(bodies, closure, end="v"):
    """The one normal force that squeezes bodies in a row by closure in total, and how much each gives.
    bodies: {name: stiffness (number or Val), a Curve, or None for rigid}. end: "low", "v" or "high" of every stiffness."""
    soft = {k: b for k, b in bodies.items() if b is not None}
    if not soft:
        raise ValueError("at least one body has to give: name its stiffness")
    if closure <= 0:
        return 0.0, {k: 0.0 for k in bodies}
    curves = [b for b in soft.values() if isinstance(b, Curve)]
    if not curves:
        F = closure / sum(1.0 / _pos(f"stiffness of {k}", getattr(as_val(b), end)) for k, b in soft.items())
    else:
        top = min(c.p[-1][1] for c in curves)
        total = lambda F: sum(_give(b, F, end) for b in soft.values())
        if total(top) < closure - 1e-9:
            raise ValueError("this closure is past the end of a measured curve")
        a, b_ = 0.0, top
        for _ in range(80):
            F = (a + b_) / 2
            a, b_ = (F, b_) if total(F) < closure else (a, F)
    return F, {k: (_give(b, F, end) if b is not None else 0.0) for k, b in bodies.items()}


# ------------------------------------------------------------------------------------------ the screen
def screen(*, piece, closure, tol, radius, drive_torque, transfer_torque, need, normal_limit,
           skin=None, backing=None, structure=None, mu=None):
    """One driven contact against a passive support, slow enough that nothing bounces.

    piece, skin, backing, structure: stiffness of each (number, Val, Curve; None = rigid beside the others).
    closure, tol: how far the two are set to overlap, and everything that moves that (size, runout, bending, bearings), added up.
    radius: from the axis to the LOADED surface. drive_torque, transfer_torque: at the roller, at its working speed; and from core to skin.
    need: the push wanted along the surface, other drags and reserve already in it. mu: friction(...) or None while it is not measured;
    the two torques may be None in the same way. The ceiling is then the least of what is known, and `open` lists the rest.
    """
    bodies = dict(piece=piece, skin=skin, backing=backing, structure=structure)
    d, e = (_pos(n, as_val(x).v, True) for n, x in (("closure", closure), ("tol", tol)))
    r, N_max, F = (_pos(n, as_val(x).v) for n, x in (("radius", radius), ("normal_limit", normal_limit), ("need", need)))
    Td, Tt = (None if x is None else _pos(n, as_val(x).low, True) for n, x in (("drive_torque", drive_torque), ("transfer_torque", transfer_torque)))
    lo, _ = squeeze_force(bodies, d - e, "low")
    hi, give = squeeze_force(bodies, d + e, "high")
    mid, give_mid = squeeze_force(bodies, d) if d > 0 else (0.0, {k: 0.0 for k in bodies})
    m = None if mu is None else _pos("mu", as_val(mu).low, True)
    limits = dict(surface=None if m is None else m * lo, drive=None if Td is None else Td / r, core_to_skin=None if Tt is None else Tt / r)
    known = {k: v for k, v in limits.items() if v is not None}
    cap, why, open_ = min(known.values(), default=None), [], []
    if lo == 0:
        why.append("can lose contact")
    if hi > N_max * (1 + 1e-9):
        why.append("too much normal force")
    for k, words in (("surface", "friction can't make the push"), ("drive", "the drive can't make the push"), ("core_to_skin", "the skin slips on its core first")):
        if limits[k] is not None and limits[k] < F * (1 - 1e-9) and not (k == "surface" and lo == 0):
            why.append(words)
    open_ += [w for x, w in ((Td, "the drive's torque at its working speed"), (Tt, "the torque that gets from core to skin")) if x is None]
    if m is None:
        open_.append("friction on this piece, new and worn")
    elif as_val(mu).kind != "measured":
        open_.append("the friction used is not a measurement")
    basis = {k: (b.kind if hasattr(b, "kind") else as_val(b).kind) for k, b in dict(bodies, closure=closure, tol=tol, radius=radius, drive_torque=drive_torque,
             transfer_torque=transfer_torque, need=need, normal_limit=normal_limit, mu=mu).items() if b is not None}
    open_ += [f"{k} is unverified" for k, v in basis.items() if v == "unverified" and k not in ("need", "mu", "closure")]
    return dict(state=SCREENED if why else TEST, reasons=why, open=open_, normal=(lo, hi), normal_nominal=mid, gives=give_mid, limits=limits, ceiling=cap,
                bottleneck=min(known, key=known.get, default=None), friction_needed=F / lo if lo > 0 else None, torque_needed=F * r,
                window=None if m is None else window(bodies, tol, F, N_max, m, min((t for t in (Td, Tt) if t is not None), default=math.inf) / r), basis=basis, verified=False)


def window(bodies, tol, need, normal_limit, mu, torque_push=math.inf):
    """Least and most nominal closure that keep the lightest contact pushing and the heaviest under its limit, or None. Straight-line stiffness only:
    it has to be cut down further to what the parts, the room and the measured range allow."""
    if any(isinstance(b, Curve) for b in bodies.values()) or mu <= 0 or torque_push < need * (1 - 1e-9):
        return None
    k = {q: 1.0 / sum(1.0 / getattr(as_val(b), q) for b in bodies.values() if b is not None) for q in ("low", "high")}
    e = as_val(tol).v
    lo, hi = e + need / (mu * k["low"]), normal_limit / k["high"] - e
    return (lo, hi) if lo <= hi * (1 + 1e-12) else None


# ------------------------------------------------------------------------------------------ a sleeve stretched over a core
def stretched(free_id, free_od, core_od, length="held"):
    """A rubber sleeve's size once it is on a core bigger than its bore. Rubber keeps its volume, so the wall thins.
    length: "held" if it keeps the length it had (put on over air, gripped before it can shorten), "free" if it shortens as it likes. The real one is between.
    Returns wall, od, the hoop stretch at the bore and mid-wall, and the length it ends at as a share of what was cut."""
    a, b, c = (_pos(n, x) for n, x in (("free_id", free_id), ("free_od", free_od), ("core_od", core_od)))
    if b <= a:
        raise ValueError("a sleeve's outside is bigger than its bore")
    if length not in ("held", "free"):
        raise ValueError("length is 'held' or 'free'")
    share, core = 1.0, max(c, a)
    for _ in range(60):
        od = math.sqrt(core * core + (b * b - a * a) / share)
        mid = (core + od) / (a + b)
        nxt = 1.0 if length == "held" else 1.0 / math.sqrt(mid)
        if abs(nxt - share) < 1e-12:
            break
        share = nxt
    return dict(wall=(od - core) / 2, od=od, stretch_bore=core / a, stretch_mid=mid, length_share=share, loose=c <= a, length=length)


def stretch_fit(free_id, free_od, core_od, modulus_100, width, core_tol=0.0, length="held", mu_core=None):
    """What a stretched sleeve holds by its own squeeze. modulus_100: the maker's stress at 100% stretch (psi or MPa).
    Rubber taken as neo-Hookean, one number fixed by that stress (calculated; good to about half as much again for a filled rubber).
    The torque is given for each unit of friction between sleeve and core, which nobody has measured until you have."""
    G = as_val(modulus_100).low / 1.75                                     # pulled to twice its length: stress on the first section = G (2 - 1/4)
    out = {}
    for tag, c in (("smallest core", core_od - core_tol), ("nominal", core_od), ("largest core", core_od + core_tol)):
        s = stretched(free_id, free_od, c, length)
        q = s["stretch_mid"]
        hoop = 0.0 if s["loose"] else G * (q * q - (q ** -2 if length == "held" else 1.0 / q))
        p = hoop * s["wall"] / ((max(c, free_id) + s["wall"]) / 2)            # thin ring: pressure = stress x wall / radius
        per_mu = p * math.pi * c * width * c / 2
        out[tag] = dict(s, hoop_stress=hoop, pressure=p, torque_per_friction=per_mu, axial_per_friction=p * math.pi * c * width)
    low = min(out.values(), key=lambda s: s["torque_per_friction"])
    m = None if mu_core is None else as_val(mu_core).low
    return dict(cases=out, holds=None if m is None else m * low["torque_per_friction"], holds_per_friction=low["torque_per_friction"],
                axial_per_friction=low["axial_per_friction"], friction_for=lambda T: math.inf if low["torque_per_friction"] <= 0 else T / low["torque_per_friction"])


# how a skin is kept on its core. stops: what it stops; bad: how it goes wrong; swap_min: extra minutes at a swap (est)
RETENTION = {
    "stretch only": dict(stops=("turning, by friction",), bad="walks along the core under a sideways push; lets go when hot or wet", swap_min=0, needs="nothing"),
    "end cap": dict(stops=("walking",), bad="does not stop turning; the cap must not stand proud of the skin", swap_min=2, needs="a cap over both ends that also fits the core"),
    "clamp ring": dict(stops=("turning at the ends", "walking"), bad="cuts the skin if over-tightened; the skin between the rings can still wind up", swap_min=4, needs="room for a ring under the working surface"),
    "bonded": dict(stops=("turning", "walking"), bad="peels from an edge; the core is scrap or an hour of scraping when the skin wears out", swap_min=0, needs="an adhesive both makers accept, and its cure time"),
}


def retention(how, fit, torque, side_push=0.0, mu_core=None, bond_shear=None, bond_area=None):
    """Does the skin stay put. The squeeze's friction is shared between turning and walking: the two add as sides of a right angle.
    An end cap takes the walking away; a bond is checked on its own strength. Unknown strength comes back as the break-even."""
    if how not in RETENTION:
        raise ValueError(f"how is one of {sorted(RETENTION)}")
    if how == "bonded":
        c = fit["cases"]["nominal"]
        r = c["od"] / 2 - c["wall"]
        A = _pos("bond_area", bond_area)
        ask = math.hypot(torque / r, side_push) / A
        s = None if bond_shear is None else as_val(bond_shear).low
        return dict(how=how, needs_shear=ask, holds=None if s is None else s >= ask, open=[] if s is not None else ["the bond's shear strength on this core"], **RETENTION[how])
    side = 0.0 if how in ("end cap", "clamp ring") else side_push
    lo_t, lo_a = fit["holds_per_friction"], fit["axial_per_friction"]
    ask = math.inf if lo_t <= 0 else math.hypot(torque / lo_t, side / lo_a)
    m = None if mu_core is None else as_val(mu_core).low
    return dict(how=how, friction_needed=ask, holds=None if m is None else m >= ask, open=[] if m is not None else ["friction between skin and core, as fitted"], **RETENTION[how])


# ------------------------------------------------------------------------------------------ across the width, and speed
def sag(load, span, EI, spread=0.0):
    """How far the middle of a roller drops, held at both ends. spread: the length the load covers, centred (0 = a point)."""
    P, L, w = _pos("load", load, True), _pos("span", span), min(_pos("spread", spread, True), span)
    return P * (8 * L ** 3 - 4 * L * w * w + w ** 3) / (384.0 * _pos("EI", EI))


def tube_EI(E, od, id_=0.0):
    return E * math.pi * (od ** 4 - id_ ** 4) / 64.0


def loaded_radius(free_radius, gives):
    """The free radius less what the roller's own soft parts give under the load. gives: from screen() or squeeze_force()."""
    r = free_radius - sum(gives.get(k, 0.0) for k in ("skin", "backing"))
    return _pos("loaded radius", r)


def surface_speed(rpm, radius_loaded):
    """Length units a second. Take the loaded radius: a soft wheel's surface runs slower than its outside says."""
    return rpm / 60.0 * 2 * math.pi * radius_loaded


def rpm_for(speed, radius_loaded):
    return speed / (2 * math.pi * radius_loaded) * 60.0


def dip(piece_radius, opening):
    """How much further a round piece sits in when it is over an opening than when it is on a full-width face. None when it drops through."""
    if opening >= 2 * piece_radius:
        return None
    return piece_radius - math.sqrt(piece_radius ** 2 - (opening / 2.0) ** 2)


def press(zones, closure, k_per_width, piece_len, at, round_r=None, spread=0.5, steps=120):
    """The normal force of a piece lying across a face made of strips, and where it acts.
    zones: [(z0, z1, height, name)] height: how far this strip stands below the tallest one. at: the piece's middle along the face.
    k_per_width: the piece's stiffness for each unit of contact length. round_r: a ball's radius (None: it lies along the whole of piece_len).
    spread: a strip presses a soft piece a little past its own edges, by this share of the closure each side (unverified).
    Returns the total, the total by zone name, and the line of small pieces it was added up from: [(place from the piece's middle, force, name)]."""
    half = piece_len / 2.0
    dz, tot, by, line = piece_len / steps, 0.0, {}, []
    for i in range(steps):
        z = -half + (i + 0.5) * dz
        c = closure - (0.0 if round_r is None else round_r - math.sqrt(max(round_r ** 2 - z * z, 0.0)))
        if c <= 0:
            continue
        best = None
        for z0, z1, h, name in zones:
            e = spread * (c - h)
            if c > h and z0 - e <= z + at <= z1 + e and (best is None or c - h > best[0]):
                best = (c - h, name)
        if best:
            n = k_per_width * best[0] * dz
            tot += n; by[best[1]] = by.get(best[1], 0.0) + n; line.append((z, n, best[1]))
    return dict(total=tot, by=by, line=line)


def straightening(line, share, piece_len, guide_deg, guide_mu, overspeed=2.0):
    """A long piece comes in askew and one end meets a guide. How hard the guide has to push, as a share of the whole drive, and what is left.

    line: from press(); the end that meets the guide is the one at +piece_len/2. share: each strip's friction beside the main one's.
    turning: held at that end, the piece swings about it until the pull of the part that lags the roller balances the part that leads it, both with their
    levers from that end. What does not balance is on the guide: 0.41 of the drive for an even face. A face that grips only near the piece's middle leaves less.
    sideways: the guide also slides it across. Friction points against the slip, so the more the roller outruns the piece the less of it is sideways.
    A strip with less friction pulls less and drags less sideways by the same share, so slick strips help the turning only, never the sliding.
    left: 1 less both at once (the worst case). Under 0 it can stay wedged."""
    pull = [(piece_len / 2.0 - z, n * share.get(k, 1.0)) for z, n, k in line]
    F = sum(f for _, f in pull)
    if F <= 0:
        return dict(left=None, turning=None, sideways=None)
    pull.sort()
    half, run, on_guide = sum(s * f for s, f in pull) / 2.0, 0.0, 0.0
    for s, f in pull:
        lag = 1.0 if run + s * f <= half else (-1.0 if run >= half else 2.0 * (half - run) / (s * f) - 1.0)
        on_guide += lag * f
        run += s * f
    a, ph = math.radians(guide_deg), math.atan(guide_mu)
    slip = math.tan(a) / max(overspeed - 1.0, 1e-6)
    sideways = slip * (math.tan(a + ph) if a + ph < math.pi / 2 else math.inf)
    turning = max(0.0, on_guide / F)
    return dict(left=1.0 - turning - sideways, turning=turning, sideways=sideways)
