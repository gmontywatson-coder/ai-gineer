"""The motor as a space claim from its datasheet (the maker's STEP is behind a login), and its four screws."""
import math
from aigineer import *            # noqa
from build123d import Axis, Pos
import spec as _spec
S = track(_spec)


@part_cache
def motor_body():
    M = S.MOTOR; a = M["flange"] / 2; t = M["flange_t"]
    fl = rounded_prism(rounded_rect_pts(2 * a, 2 * a), M["corner_r"], -t, 0.0)
    n = M["body_notch"]; h = a - 0.02
    pts = [(h, -h + n), (h, h - n), (h - n, h), (-h + n, h), (-h, h - n), (-h, -h + n), (-h + n, -h), (h - n, -h)]
    pts = [(h, -h + n * 2), (h, h - n * 2), (h - n * 2, h), (-h + n * 2, h), (-h, h - n * 2), (-h, -h + n * 2), (-h + n * 2, -h), (h - n * 2, -h)]
    b = fl + rounded_prism(pts, 0.06, -M["body"], -t) + cyl(0, 0, M["pilot_d"] / 2 - 0.0005, -0.01, M["pilot_h"])
    b = b - cyl(0, 0, 0.16, -0.25, 0.2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b = b - cyl(sx * S.BH, sy * S.BH, M["hole"] / 2, -t - 0.01, 0.01)
    return b.solids()[0]


@part_cache
def motor_shaft():
    M = S.MOTOR; r = M["shaft_d"] / 2; L = M["shaft_len"]
    s = cyl(0, 0, r, -0.2, L) - box(-1, 1, M["d_af"] - r, 1, L - M["d_len"], L + 0.01)
    return s.solids()[0]


@part_cache
def screw_at(sx, sy):
    z = -S.MOTOR["flange_t"]
    s = screw(sx * S.BH, sy * S.BH, z, S.SCREW, S.SCREW_L, head="socket", down=False)
    hh = SHCS_HEAD[S.SCREW][1]
    return (s - hex_prism(sx * S.BH, sy * S.BH, 5 / 32, z - hh - 0.01, z - hh + 0.090)).solids()[0]
