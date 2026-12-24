"""Gear mesh check from the layout alone: center distance, face overlap, tooth bending and surface contact. Inches,
lbf, in-lbf, psi. It needs only where the two gears sit and what they carry, so it runs at the package stage on plain
disks, before any tooth is drawn. A mesh that can't carry its load is a layout problem (pitch, face width, material,
ratio split), and the cheapest time to find that out is before the parts around it are detailed.

    from aigineer.gearcheck import mesh
    c = mesh("input pair", N1=22, N2=46, DP=24, center=(p1, p2), axis=(0, 0, 1), face=(0.25, 0.25),
             z1=(4.90, 5.15), z2=(4.90, 5.15), torque1=95, grade1="4140 HT 28-32 HRC", grade2="4140 HT 28-32 HRC",
             mode="running")
    m.mesh(c)        # package_check and the full gate both read it

Contact is checked as well as bending: a tooth can be strong enough not to break and still pit and spall at the
surface. Both use the same torque from SPEC LOADS. Allowable contact stresses are typical (est) values by material
and treatment, to be replaced by the maker's or a standard's number for the real heat treat.
"""
import math

from .joints import Check
from .strength import YIELD_PSI, E_PSI, gear_tooth_stress

# Allowable surface contact stress (psi), est typical: steels by hardness and treatment, others rough.
CONTACT_PSI = {"4140 HT 28-32 HRC": 120e3, "4140 annealed": 85e3, "17-4 H900": 150e3, "1018": 75e3,
               "carburized 9310": 200e3, "carburized": 190e3, "nitrided": 170e3, "7075-T6": 45e3, "6061-T6": 30e3,
               "Ti-6Al-4V": 90e3, "PA12 SLS": 4e3, "POM": 8e3, "bronze": 50e3}
POISSON = 0.3


def _cp(g1, g2):
    """Elastic coefficient sqrt(psi) for the two materials."""
    E1, E2 = E_PSI.get(g1, 30e6), E_PSI.get(g2, 30e6)
    return math.sqrt(1.0 / (math.pi * ((1 - POISSON ** 2) / E1 + (1 - POISSON ** 2) / E2)))


def mesh(name, N1, N2, DP, center, torque1, grade1, grade2=None, axis=(0, 0, 1), face=(None, None), z1=None,
         z2=None, pa=20.0, mode="running", extra=None, kv=1.5, sf_need=2.0, internal=False, src=""):
    """center = ((x1, y1, z1), (x2, y2, z2)): the two gear axes (points on each). torque1 on gear 1 (in-lbf).
    face = (F1, F2) face widths; or give z1/z2 = (lo, hi) along the axis so the overlap is measured. mode 'running'
    allows the published extra center distance for slop (extra= overrides); 'precise' wants nominal.
    internal=True for a ring gear (N2 the ring): center distance is (N2 - N1) / (2 DP)."""
    grade2 = grade2 or grade1
    c = Check(name, "gear mesh")
    p1, p2 = center
    ax = axis
    n = math.sqrt(sum(a * a for a in ax)); ax = [a / n for a in ax]
    d = [p2[i] - p1[i] for i in range(3)]
    along = sum(d[i] * ax[i] for i in range(3))
    perp = [d[i] - along * ax[i] for i in range(3)]
    cd = math.sqrt(sum(v * v for v in perp))
    nominal = (N2 - N1) / (2.0 * DP) if internal else (N1 + N2) / (2.0 * DP)
    if extra is None:
        from .standards import RUNNING_EXTRA_BY_DP
        extra = RUNNING_EXTRA_BY_DP.get(DP, 0.003 * 20.0 / DP) if mode == "running" else 0.0
    lo, hi = nominal, nominal + extra + 0.0005
    c.values.update(cd=cd, nominal=nominal, ratio=N2 / N1)
    c.lines.append(f"{N1}T/{N2}T {DP} DP ({N2 / N1:.3f}:1), center distance {cd:.4f} vs {nominal:.4f} nominal"
                   + (f" + {extra:.4f} running" if extra else "") + f" ({mode})")
    if cd < lo - 0.0005:
        c.fails.append(f"{name}: centers {cd:.4f} apart, under the {nominal:.4f} the teeth need: they bind")
    elif cd > hi:
        c.fails.append(f"{name}: centers {cd:.4f} apart, {cd - nominal:+.4f} from nominal: past the "
                       f"{'running allowance' if extra else 'precise mesh band'}, so backlash and tip contact suffer")
    # face overlap
    F1, F2 = face
    if z1 and z2:
        F = min(z1[1], z2[1]) - max(z1[0], z2[0])
        F1 = F1 or (z1[1] - z1[0]); F2 = F2 or (z2[1] - z2[0])
    else:
        F = min(f for f in (F1, F2) if f) if (F1 or F2) else None
    if F is None:
        c.reviews.append(f"{name}: no face width given; the strength check needs one")
        return c
    if F <= 0:
        c.fails.append(f"{name}: the two gears' faces don't overlap along the axis ({F:.3f}): they don't mesh")
        return c
    if F < 0.8 * min(F1, F2):
        c.reviews.append(f"{name}: faces overlap {F:.3f} of {min(F1, F2):.3f}: the load rides on part of the tooth")
    # bending (Lewis, both gears, same tangential load)
    rp1 = N1 / (2.0 * DP)
    Wt = torque1 / rp1
    sb1 = gear_tooth_stress(torque1, N1, DP, F, kv)
    sb2 = gear_tooth_stress(torque1 * N2 / N1, N2, DP, F, kv) if not internal else sb1 * 0.8
    sf1 = YIELD_PSI.get(grade1, 0) / sb1 if sb1 else float("inf")
    sf2 = YIELD_PSI.get(grade2, 0) / sb2 if sb2 else float("inf")
    # contact (Hertz on the pitch line, AGMA geometry factor I)
    mg = N2 / N1
    phi = math.radians(pa)
    I = (math.cos(phi) * math.sin(phi) / 2.0) * (mg / (mg - 1) if internal else mg / (mg + 1))
    d1 = N1 / DP
    sH = _cp(grade1, grade2) * math.sqrt(kv * Wt / (F * d1 * I))
    allow = min(CONTACT_PSI.get(grade1, 0) or 1, CONTACT_PSI.get(grade2, 0) or 1)
    sfc = allow / sH
    c.values.update(Wt=Wt, bend_sf=(sf1, sf2), contact_psi=sH, contact_sf=sfc)
    c.lines.append(f"tangential load {Wt:,.0f} lbf at {torque1:,.0f} in-lbf; face {F:.3f}")
    c.lines.append(f"bending SF {sf1:.2f} ({grade1}) / {sf2:.2f} ({grade2}); contact {sH:,.0f} psi vs "
                   f"{allow:,.0f} allowable (est) = SF {sfc:.2f}")
    for label, v in (("bending", min(sf1, sf2)), ("contact", sfc)):
        if v < 1.0:
            c.fails.append(f"{name}: tooth {label} SF {v:.2f} under 1 at {torque1:,.0f} in-lbf. Before more face or a "
                           f"harder treatment, ask whether the load, the pitch or the ratio split is the real one")
        elif v < sf_need:
            c.reviews.append(f"{name}: tooth {label} SF {v:.2f} (1 to {sf_need:g}); fine only if the load case is real")
    if src:
        c.lines.append(f"source: {src}")
    return c
