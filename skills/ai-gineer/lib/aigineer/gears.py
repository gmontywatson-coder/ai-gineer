"""Spur gears: full detail (real involute teeth) and the simplified disk (team convention).
DP gears, 20 or 14.5 deg pressure angle, full depth (addendum 1/P, dedendum 1.25/P) (doc AGMA)."""
import math
from .geom import poly_prism, cyl, ann, rev_profile
from .standards import SIMPLE_GROOVE_DEPTH, MESH_MODES, RUNNING_EXTRA_BY_DP


def gear_dims(N, DP, pa=20.0, internal=False):
    rp = N / (2.0 * DP)
    a, b = 1.0 / DP, 1.25 / DP
    ro = rp - a if internal else rp + a
    rr = rp + b if internal else rp - b
    return dict(N=N, DP=DP, pa=pa, rp=rp, rb=rp * math.cos(math.radians(pa)), ro=ro, rr=rr, pd=2 * rp)


def center_distance(N1, N2, DP, mode="precise", extra=None):
    """Centre distance for a mesh. mode 'running' adds the running extra for that DP (see mesh_extra);
    'precise' is nominal for little slop. Pass extra= to use the SPEC's own value for this mesh."""
    return (N1 + N2) / (2.0 * DP) + mesh_extra(DP, mode, extra)[0]


def mesh_extra(DP, mode, extra=None):
    """(extra_in, source) for a mesh. source is 'spec' when the SPEC gives the value, 'confirmed' when DP is
    in RUNNING_EXTRA_BY_DP, and 'est' otherwise: scaled with module (1/DP) from the nearest confirmed DP.
    Report every 'est' value as an OPEN item for the user to confirm; it is a guess, not a rule."""
    if mode not in MESH_MODES:
        raise ValueError(f"mesh mode must be one of {list(MESH_MODES)}, got {mode!r}")
    if mode == "precise":
        return 0.0, "confirmed"
    if extra is not None:
        return float(extra), "spec"
    if DP in RUNNING_EXTRA_BY_DP:
        return RUNNING_EXTRA_BY_DP[DP], "confirmed"
    ref = min(RUNNING_EXTRA_BY_DP, key=lambda d: abs(d - DP))
    return RUNNING_EXTRA_BY_DP[ref] * ref / DP, "est"


def backlash_from_extra(extra, pa=20.0):
    """Added circular backlash (in) from extra centre distance: 2 * extra * tan(pa) (calc, AGMA)."""
    return 2.0 * extra * math.tan(math.radians(pa))


def _inv(a):
    return math.tan(a) - a


def involute_outline(x, y, N, DP, pa=20.0, thin=0.0, phase_deg=0.0, flank_pts=10, root_pts=4):
    """Closed (x, y) outline of an external spur gear. thin = circular tooth thinning at the pitch
    circle (in) for backlash, split over both gears of a mesh. phase_deg rotates tooth 0 off +x."""
    g = gear_dims(N, DP, pa)
    rp, rb, ro, rr = g["rp"], g["rb"], g["ro"], g["rr"]
    psi = math.pi / (2 * N) - thin / (2 * rp)            # half tooth angle at the pitch circle
    inv_p = _inv(math.radians(pa))

    def theta(r):  # half angle of the tooth at radius r (r >= rb)
        al = math.acos(min(1.0, rb / r))
        return psi + inv_p - _inv(al)

    r_start = max(rb, rr)
    radii = [r_start + (ro - r_start) * i / flank_pts for i in range(flank_pts + 1)]
    pts = []
    step = 2 * math.pi / N
    ph = math.radians(phase_deg)
    for k in range(N):
        c = ph + k * step
        tb = theta(r_start)
        if rr < r_start:                                 # radial flank below the base circle
            pts.append((rr, c - tb))
        for r in radii:
            pts.append((r, c - theta(r)))
        tt = theta(ro)
        pts.append((ro, c))                              # tip land midpoint (tt may be tiny)
        for r in reversed(radii):
            pts.append((r, c + theta(r)))
        if rr < r_start:
            pts.append((rr, c + tb))
        a0, a1 = c + tb, c + step - tb                   # root land to the next tooth
        for i in range(1, root_pts):
            pts.append((rr, a0 + (a1 - a0) * i / root_pts))
    return [(x + r * math.cos(a), y + r * math.sin(a)) for r, a in pts]


def spur_gear(x, y, N, DP, z0, z1, pa=20.0, thin=0.0, phase_deg=0.0, chamfer=None):
    """Toothed gear blank (no bore) from z0 to z1. Cut bores/hubs/lightening after.
    chamfer: tip chamfer size on both faces (revolved cut), e.g. 0.01."""
    g = gear_dims(N, DP, pa)
    s = poly_prism(involute_outline(x, y, N, DP, pa, thin, phase_deg), z0, z1)
    if chamfer:
        ro = g["ro"]
        c = chamfer
        cutter = rev_profile(x, y, [(ro - c, z0 - 0.001), (ro + 0.05, z0 - 0.001), (ro + 0.05, z0 + c + 0.05),
                                    (ro - c, z0 - 0.001)])
        cutter2 = rev_profile(x, y, [(ro - c, z1 + 0.001), (ro + 0.05, z1 - c - 0.05), (ro + 0.05, z1 + 0.001)])
        s = s - cutter - cutter2
    return s


def simple_disk(x, y, r_od, r_pitch, r_root, z0, z1, groove=SIMPLE_GROOVE_DEPTH):
    """Team 'simplified' model for a gear, pulley or sprocket: a disk at the OD (full swept volume),
    with a 0.020 deep annular groove on each face from the root dia to the pitch dia, so a viewer can
    see where root and pitch are."""
    d = cyl(x, y, r_od, z0, z1)
    lo, hi = sorted((r_root, r_pitch))
    d = d - ann(x, y, hi, lo, z0 - 0.01, z0 + groove) - ann(x, y, hi, lo, z1 - groove, z1 + 0.01)
    return d


def simple_gear(x, y, N, DP, z0, z1, pa=20.0):
    g = gear_dims(N, DP, pa)
    return simple_disk(x, y, g["ro"], g["rp"], g["rr"], z0, z1)


def mesh_phase(N_driver, phase_driver_deg, xy_driver, xy_driven, N_driven):
    """Phase (deg) for the driven gear so its teeth sit in the driver's gaps on the line of centres.
    f = fraction of a pitch the driver's nearest tooth is past the line (0 = tooth on the line);
    meshing gears turn opposite ways, so the driven gear needs g = 0.5 - f on its side."""
    ang = math.degrees(math.atan2(xy_driven[1] - xy_driver[1], xy_driven[0] - xy_driver[0]))
    f = ((ang - phase_driver_deg) / (360.0 / N_driver)) % 1.0
    g = (0.5 - f) % 1.0
    back = ang + 180.0
    return back - g * (360.0 / N_driven)
