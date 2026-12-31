"""Sun S-01, planets P-01a/b/c. Teeth from gearteeth.py, every number from spec.py."""
import math
from aigineer import *            # noqa
from build123d import Axis, Face, Location, Plane, Pos, Rot, Vector, extrude
import spec as _spec
import gearteeth as G
S = track(_spec)


def tip_chamfer(s, N, z0, z1, c):
    ro = N / (2 * S.DP) + 1 / S.DP
    for a, b, d in ((z0, z0 - 0.02, 1), (z1, z1 + 0.02, -1)):
        s = s - rev_profile(0, 0, [(ro - c, a), (ro - c, b), (ro + 0.05, b), (ro + 0.05, a + d * (c + 0.05))], smooth=False)
    return s.solids()[0]


@part_cache
def sun():
    """18 teeth, tooth 0 on +x. D bore wire-cut in the same setup as the teeth, so bore and teeth share one axis; the wire
    runs past each corner of the D so the motor shaft's sharp corners have room."""
    z0, z1 = S.Z["gear"]; M = S.MOTOR
    s = tip_chamfer(G.prism(G.outline(S.NS, S.DP, S.PA, thin=S.THIN, rho=S.R_ROOT), z0, z1), S.NS, z0, z1, S.TIP_CH)
    r = M["shaft_d"] / 2 + 0.00015; f = M["d_af"] - M["shaft_d"] / 2 + 0.0003
    hole = cyl(0, 0, r, z0 - 0.01, z1 + 0.01) - box(-1, 1, f, 1, z0 - 0.02, z1 + 0.02)
    a = math.sqrt(r * r - f * f)
    for sx in (-1, 1):
        hole = hole + cyl(sx * (a - 0.004), f - 0.002, 0.012, z0 - 0.01, z1 + 0.01)
    return (s - hole).solids()[0]


@part_cache
def planet():
    """27 teeth, drawn on the +x pin. Gap toward the sun, tooth toward the ring: with 27 (odd) and Zs, Zr multiples of 3
    the same drawing fits all three stations."""
    z0, z1 = S.Z["gear"]
    s = tip_chamfer(G.prism(G.outline(S.NP, S.DP, S.PA, thin=S.THIN, rho=S.R_ROOT), z0, z1), S.NP, z0, z1, S.TIP_CH)
    rb = BEARINGS[S.BRG_PLANET][1] / 2 - 0.0002                          # press band, mid-limit
    s = s - cyl(0, 0, rb, z0 - 0.01, z1 + 0.01)
    for a, d in ((z0, 1), (z1, -1)):
        s = s - rev_profile(0, 0, [(0, a - d * 0.001), (rb + 0.011, a - d * 0.001), (rb - 0.001, a + d * 0.011), (0, a + d * 0.011)], smooth=False)
    return Pos(S.R["pin"], 0, 0) * s.solids()[0]


def planet_at(k):
    return Rot(0, 0, 120 * k) * planet()
