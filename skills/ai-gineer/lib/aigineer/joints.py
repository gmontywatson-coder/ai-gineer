"""Bolted joints and rolling bearings as checks of their own. Inches, lbf, in-lbf, psi, rpm, hours.

A screw is not a part number with a hole: it is a spring you stretch on purpose, and the joint works only while
that stretch (preload) holds the parts together. A bearing is not a bore size: it is a life in hours at a load.
These checks run the numbers so neither is picked by habit. Every input that is a choice (the load, the life the
product needs, the friction) is a requirement with an owner, and every catalog number (C, C0, screw grade) comes
from the bought part's own page, never from memory: ask the user for it when it is missing.

    from aigineer.joints import bolt_joint, bearing_life
    j = bolt_joint("motor plate to frame", size="10-32", grade="alloy SHCS", n=4,
                   into="6061-T6", engage=0.30, shear=120, tension=60, mu=0.2)
    b = bearing_life("output 6805", C=1910, C0=1440, Fr=180, Fa=20, rpm=600, need_h=200)
    m.joint(j); m.joint(b)       # on a Module: fails and reviews go to the gate and the report

Everything tagged (est) is a typical value from general references. It is a starting point to be replaced by the
fastener maker's and the bearing maker's numbers.
"""
import math, re
from dataclasses import dataclass, field

from .strength import YIELD_PSI

# Screw proof strength (psi) by grade (est typical: SAE J429, ASTM A574, ISO 898-1, ISO 3506).
PROOF_PSI = {"grade 2": 55e3, "grade 5": 85e3, "grade 8": 120e3, "alloy SHCS": 140e3, "18-8 stainless": 40e3,
             "8.8": 87e3, "10.9": 120e3, "12.9": 141e3, "A2-70": 65e3, "A4-80": 87e3}
# Nut factor K in T = K F d (est). Real values scatter +/-25%: the preload from a torque is never exact.
NUT_K = {"dry": 0.20, "zinc": 0.20, "black oxide oiled": 0.17, "threadlocker": 0.18, "lubricated": 0.15,
         "anti-seize": 0.12}
# Friction between clamped faces, for slip (est).
MU = {"aluminum-aluminum dry": 0.2, "steel-steel dry": 0.25, "anodized": 0.15, "painted": 0.1, "plastic": 0.1}
# Shear strength of the material a screw threads into, as a fraction of its yield (von Mises 0.577).
SHEAR_FRAC = 0.577
STRIP_FACTOR_INT = 0.60     # internal-thread shear area ~ pi d Le * this (est; 0.58-0.75 in references)
STRIP_FACTOR_EXT = 0.50     # external-thread shear area ~ pi d_minor Le * this (est)
JOINT_C = 0.25              # share of an external tension the bolt sees (stiff joint, est 0.2-0.3)


def thread(size):
    """(major dia in, threads per inch) for '10-32', '1/4-20', '#6-32', 'M5x0.8', 'M6'."""
    s = size.strip().lower().replace("#", "")
    m = re.match(r"m(\d+(?:\.\d+)?)(?:x(\d+(?:\.\d+)?))?$", s)
    if m:
        d_mm = float(m.group(1))
        coarse = {3: 0.5, 4: 0.7, 5: 0.8, 6: 1.0, 8: 1.25, 10: 1.5, 12: 1.75, 16: 2.0}
        p = float(m.group(2)) if m.group(2) else coarse[int(d_mm)]
        return d_mm / 25.4, 25.4 / p
    num, tpi = s.split("-")
    numbered = {"0": 0.060, "2": 0.086, "4": 0.112, "5": 0.125, "6": 0.138, "8": 0.164, "10": 0.190, "12": 0.216}
    if num in numbered:
        d = numbered[num]
    elif "/" in num:
        a, b = num.split("/"); d = float(a) / float(b)
    else:
        d = float(num)
    return d, float(tpi)


def stress_area(d, tpi):
    return 0.7854 * (d - 0.9743 / tpi) ** 2


@dataclass
class Check:
    name: str
    kind: str
    lines: list = field(default_factory=list)
    fails: list = field(default_factory=list)
    reviews: list = field(default_factory=list)
    values: dict = field(default_factory=dict)

    def report(self):
        return "\n".join([f"{self.kind}: {self.name}"] + [f"  {x}" for x in self.lines])


def bolt_joint(name, size, grade, n=1, into=None, engage=None, shear=0.0, tension=0.0, mu=0.2, lube="dry",
               preload_frac=0.75, sf_need=2.0, insert=False, src=""):
    """One bolted joint: n screws of size/grade, threaded into material 'into' (a strength.YIELD_PSI grade, or None
    for a nut) for engage inches of full thread, carrying total shear and total tension (lbf) from SPEC LOADS.
    preload_frac of proof is the target (0.75 reusable, 0.90 permanent). Reports preload, the tightening torque
    that gets it (est), strip margin, slip and separation margins."""
    c = Check(name, "bolted joint")
    d, tpi = thread(size)
    At = stress_area(d, tpi)
    dr = d - 1.299 / tpi
    proof = PROOF_PSI[grade]
    Fi = preload_frac * proof * At
    K = NUT_K.get(lube, 0.2)
    limited = ""
    # thread strip: the clamp can only be as high as the weaker thread allows
    if into and engage:
        ys = YIELD_PSI.get(into)
        if ys is None:
            raise ValueError(f"{into}: add its yield to strength.py")
        strip_int = SHEAR_FRAC * ys * math.pi * d * engage * STRIP_FACTOR_INT
        strip_ext = SHEAR_FRAC * proof * math.pi * dr * engage * STRIP_FACTOR_EXT
        strip = min(strip_int, strip_ext)
        bolt_break = proof * At
        c.values.update(strip=strip, bolt_break=bolt_break)
        if strip < bolt_break:
            le_need = engage * bolt_break / strip_int if strip_int < strip_ext else None
            msg = (f"threads in {into} strip at {strip:,.0f} lbf, before the screw yields at {bolt_break:,.0f} lbf")
            if le_need:
                msg += f": full strength needs about {le_need:.2f} in of engagement ({le_need / d:.1f}x dia)"
            if insert:
                msg += "; an insert is fitted, so check the insert maker's pull-out instead"
            c.lines.append(msg)
            if Fi > strip / sf_need:
                Fi = strip / sf_need
                limited = f" (cut to strip load / {sf_need:g} because the internal thread is the weak link)"
            if not insert and ys < 20e3:
                c.reviews.append(f"{name}: screws thread straight into {into}. A soft or printed material creeps and "
                                 "strips; a threaded insert, a through bolt with a nut, or a bonded insert usually wins")
    T = K * Fi * d
    c.values.update(preload=Fi, torque=T, d=d, At=At)
    c.lines.append(f"{n}x {size} {grade}: stress area {At:.4f} in^2, preload {Fi:,.0f} lbf each{limited}")
    c.lines.append(f"tightening torque about {T:,.0f} in-lbf ({T / 12:.1f} ft-lbf), {lube} threads, K={K} (est: the "
                   "torque-to-preload scatter is about +/-25%; use the maker's spec where one exists)")
    # slip
    if shear:
        cap = mu * n * Fi
        sfs = cap / shear
        c.values["slip_sf"] = sfs
        c.lines.append(f"slip: friction holds {cap:,.0f} lbf vs {shear:,.0f} lbf shear (SF {sfs:.2f}, mu {mu})")
        if sfs < 1.0:
            # does the screw carry it in shear once it slips?
            tau = shear / (n * math.pi * dr ** 2 / 4)
            sf_sh = SHEAR_FRAC * proof / tau
            c.lines.append(f"  once it slips the screws bear it: thread-root shear SF {sf_sh:.2f}")
            msg = (f"{name}: the joint slips under {shear:,.0f} lbf (friction {cap:,.0f}). A slipping joint "
                   "fret, loosens and wallows its holes. Add a dowel or shoulder to carry shear, more or bigger screws, "
                   "or more preload")
            (c.fails if sf_sh < 1.0 else c.reviews).append(msg)
        elif sfs < sf_need:
            c.reviews.append(f"{name}: slip SF {sfs:.2f} under {sf_need:g}; fine only if the shear load is well known")
    # separation and bolt load under tension
    if tension:
        P = tension / n
        sep = Fi / (1 - JOINT_C)
        sfp = sep / P
        Fb = Fi + JOINT_C * P
        sfb = proof * At / Fb
        c.values.update(sep_sf=sfp, bolt_sf=sfb)
        c.lines.append(f"tension {tension:,.0f} lbf: separation SF {sfp:.2f}, bolt load {Fb:,.0f} lbf (SF {sfb:.2f} "
                       f"on proof), joint share C={JOINT_C} (est)")
        if sfp < 1.0:
            c.fails.append(f"{name}: the joint opens under {tension:,.0f} lbf; once open, the screw takes the full "
                           "load and fatigues. More preload or more screws")
        elif sfp < sf_need:
            c.reviews.append(f"{name}: separation SF {sfp:.2f}; vibration or a load spike can open it")
        if sfb < 1.0:
            c.fails.append(f"{name}: screws yield under preload plus load (SF {sfb:.2f})")
    if src:
        c.lines.append(f"source: {src}")
    return c


def bearing_life(name, C, C0, Fr, Fa=0.0, rpm=0.0, need_h=None, kind="ball", shock=False, e=0.3, X=0.56, Y=1.5,
                 limit_rpm=None, src=""):
    """Rolling bearing: basic L10 life and static margin. C, C0 (lbf) from the bearing maker's page for this part
    number. Fr, Fa (lbf) from SPEC LOADS at the bearing (do the shaft free-body, don't split loads by eye).
    need_h: the life the product needs (a requirement with an owner). e, X, Y: equivalent-load factors (est for a
    deep-groove ball bearing at light axial load; use the catalog's table for real ones)."""
    c = Check(name, "bearing")
    P = Fr if (Fr == 0 or Fa / Fr <= e) else X * Fr + Y * Fa
    p = 3.0 if kind == "ball" else 10.0 / 3.0
    L10 = (C / P) ** p * 1e6 if P > 0 else float("inf")
    P0 = max(Fr, 0.6 * Fr + 0.5 * Fa)
    s0 = C0 / P0 if P0 > 0 else float("inf")
    s0_need = 2.0 if shock else 1.0
    c.values.update(P=P, L10_rev=L10, s0=s0)
    c.lines.append(f"equivalent load {P:,.0f} lbf (Fr {Fr:,.0f}, Fa {Fa:,.0f}); C {C:,.0f}, C0 {C0:,.0f}")
    if rpm:
        hrs = L10 / (60.0 * rpm)
        c.values["L10_h"] = hrs
        c.lines.append(f"L10 life {hrs:,.0f} h at {rpm:,.0f} rpm (90% survive; {L10 / 1e6:,.1f} million rev)")
        if need_h:
            if hrs < need_h:
                c.fails.append(f"{name}: L10 {hrs:,.0f} h is under the {need_h:,.0f} h the product needs")
            elif hrs > 20 * need_h:
                c.reviews.append(f"{name}: L10 {hrs:,.0f} h is {hrs / need_h:.0f}x the need. A smaller, lighter bearing may "
                                 "do, unless the size is set by the shaft, stiffness or a static load")
        else:
            c.reviews.append(f"{name}: no life requirement given. Ask how long it must run (hours at what speed)")
    c.lines.append(f"static margin s0 {s0:.2f} (need {s0_need:g}{' for shock' if shock else ''})")
    if s0 < s0_need:
        c.fails.append(f"{name}: static margin {s0:.2f} under {s0_need:g}: the races will brinell")
    if limit_rpm and rpm and rpm > limit_rpm:
        c.fails.append(f"{name}: {rpm:,.0f} rpm is above the bearing's limiting speed {limit_rpm:,.0f}")
    if src:
        c.lines.append(f"source: {src}")
    return c
