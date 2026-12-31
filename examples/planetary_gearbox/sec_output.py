"""Carrier with its output shaft C-01, planet pins C-02, clip, shim and key. Every number from spec.py."""
import math
from aigineer import *            # noqa
from build123d import (Align, Axis, Box, Cylinder, Edge, Face, Plane, Pos, Rot, Vector, Wire, extrude, revolve)
import spec as _spec
S = track(_spec)


@part_cache
def carrier_plain():
    """Three arms on a hub, and the shaft, in one piece."""
    R, Z = S.R, S.Z
    z0, z1 = Z["plate"]
    w = 2 * R["lobe"]
    b = cyl(0, 0, R["hub"], z0, z1)
    for k in range(3):
        b = b + Rot(0, 0, 120 * k) * slot(0, 0, R["pin"], 0, w, z0, z1)
    b = b.solids()[0]
    V = [e for e in b.edges() if e.geom_type.name == "LINE" and e.length > 0.2 and edge_kind(b, e) == "concave"]
    b = b.fillet(R["blend"], V).solids()[0]
    rim = [e for f in (b.faces().sort_by(Axis.Z)[0], b.faces().sort_by(Axis.Z)[-1]) for e in f.edges()]
    b = b.chamfer(0.015, None, rim).solids()[0]
    # shaft: shoulder, journal, end chamfer, with the fillets drawn in the profile
    rs, rj, f1, f2, c = R["shoulder"], R["shaft"], 0.040, 0.010, 0.030
    zs, ze = Z["shoulder"][1], Z["shaft_end"]
    P = lambda r, z: Vector(r, 0, z); k = 1 - math.sqrt(0.5)
    L, A = Edge.make_line, Edge.make_three_point_arc
    e = [L(P(0, z1 - 0.05), P(rs + f1, z1 - 0.05)), L(P(rs + f1, z1 - 0.05), P(rs + f1, z1)),
         A(P(rs + f1, z1), P(rs + f1 * k, z1 + f1 * k), P(rs, z1 + f1)),
         L(P(rs, z1 + f1), P(rs, zs - 0.012)), L(P(rs, zs - 0.012), P(rs - 0.012, zs)), L(P(rs - 0.012, zs), P(rj + f2, zs)),
         A(P(rj + f2, zs), P(rj + f2 * k, zs + f2 * k), P(rj, zs + f2)), L(P(rj, zs + f2), P(rj, ze - c)),
         L(P(rj, ze - c), P(rj - c, ze)), L(P(rj - c, ze), P(0, ze)), L(P(0, ze), P(0, z1 - 0.05))]
    b = b + revolve(Face(Wire(e)), Axis.Z)
    for k_ in range(3):                                                 # bosses that touch only the planet bearings' inner rings
        b = b + Rot(0, 0, 120 * k_) * rev_profile(R["pin"], 0, [(0, z0 + 0.02), (R["pin_head"] , z0 + 0.02), (R["pin_head"], Z["boss"][0] + 0.006),
                                                                (R["pin_head"] - 0.006, Z["boss"][0]), (0, Z["boss"][0])], smooth=False)
    return b.solids()[0]


@part_cache
def carrier():
    R, Z = S.R, S.Z
    b = carrier_plain()
    zp = R["pocket_top"]; rp = R["pocket"]
    b = b - rev_profile(0, 0, [(0, Z["plate"][0] - 0.02), (rp + 0.032, Z["plate"][0] - 0.02), (rp + 0.012, Z["plate"][0]), (rp, Z["plate"][0] + 0.012),
                               (rp, zp), (0, zp)], smooth=False)
    pr = S.R["pin_d"] / 2 - 0.0003
    for k in range(3):
        b = b - Rot(0, 0, 120 * k) * cyl(R["pin"], 0, pr, Z["boss"][0] - 0.01, Z["plate"][1] + 0.01)
    g0, g1 = Z["groove"]
    b = b - ann(0, 0, R["shaft"] + 0.05, R["clip_groove"], g0, g1)
    # keyseat on +y, end-milled: 1/8 cutter, floor 0.070 down, plus a #10-32 in the end for the turntable's screw
    kw, (k0, k1) = S.KEY["w"], Z["keyseat"]
    kr = kw / 2 + 0.0005
    fy = R["shaft"] - S.KEY["seat"]
    prof = Pos(0, 0, 0) * (box(-kr, kr, fy, 0.5, k0 + kr, k1 - kr) + Plane(origin=(0, fy, k0 + kr), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * Cylinder(kr, 0.3, align=(Align.CENTER, Align.CENTER, Align.MIN))
                          + Plane(origin=(0, fy, k1 - kr), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * Cylinder(kr, 0.3, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    prof = prof.solids()[0]
    prof = prof.fillet(S.KEY["corner"], [e for e in prof.edges() if abs(e.center().Y - fy) < 1e-6 and e.bounding_box().size.Y < 1e-4]).solids()[0]
    b = b - prof
    tr, mj, ze = SCREWS[S.SCREW]["tap"] / 2, SCREWS[S.SCREW]["d"] / 2, Z["shaft_end"]
    b = b - rev_profile(0, 0, [(0, ze + 0.01), (mj + 0.016, ze + 0.01), (tr, ze - (mj + 0.006 - tr)), (tr, ze - 0.55), (0, ze - 0.55 - 0.6 * tr)], smooth=False)
    return b.solids()[0]


@part_cache
def pin():
    """Headed planet pin on the +x station: the head holds the bearings' inner rings against the carrier boss."""
    R, Z = S.R, S.Z; h0, h1 = Z["pin_head"]; r = R["pin_d"] / 2; ze = Z["plate"][1] - 0.010; f = 0.008
    P = lambda a, z: Vector(a, 0, z); k = 1 - math.sqrt(0.5); L, A = Edge.make_line, Edge.make_three_point_arc
    hr, c = R["pin_head"], 0.012
    g = r - f                                                     # relief under the head: the R188 bore corner is too small to clear a fillet
    e = [L(P(0, h0), P(hr - c, h0)), L(P(hr - c, h0), P(hr, h0 + c)), L(P(hr, h0 + c), P(hr, h1)), L(P(hr, h1), P(g + f, h1)),
         A(P(g + f, h1), P(g + f * k, h1 + f * k), P(g, h1 + f)), L(P(g, h1 + f), P(g, h1 + 0.024)), L(P(g, h1 + 0.024), P(r, h1 + 0.024 + f)),
         L(P(r, h1 + 0.024 + f), P(r, ze - 0.02)), L(P(r, ze - 0.02), P(r - 0.02, ze)), L(P(r - 0.02, ze), P(0, ze)), L(P(0, ze), P(0, h0))]
    return Pos(R["pin"], 0, 0) * revolve(Face(Wire(e)), Axis.Z).solids()[0]


@part_cache
def clip():
    """SH-50 external ring: tapered section, gap and two plier lugs (maker's sizes)."""
    z0, z1 = S.Z["clip"]; ri = S.R["clip_groove"] + 0.0005; ro = S.R["clip_od"]
    b = cyl(0, 0.012, ro, z0, z1)
    b = b - cyl(0, 0, ri, z0 - 0.01, z1 + 0.01)
    for sx in (-1, 1):
        a = math.radians(-90 + sx * 15)
        b = b + (cyl(0.308 * math.cos(a), 0.308 * math.sin(a), 0.055, z0, z1) - cyl(0, 0, ri, z0 - 0.01, z1 + 0.01))
        b = b - cyl(0.310 * math.cos(a), 0.310 * math.sin(a), 0.0235, z0 - 0.01, z1 + 0.01)
    b = b - box(-0.018, 0.018, -0.5, 0, z0 - 0.01, z1 + 0.01)
    return max(b.solids(), key=lambda s: s.volume)


@part_cache
def shim():
    return washer(0, 0, S.R["shim_od"], S.R["shaft"] + 0.001, *S.Z["shim"]).solids()[0]


@part_cache
def key():
    y = S.R["shaft"] - S.KEY["seat"]; w = S.KEY["w"] / 2
    k = box(-w, w, y, y + S.KEY["h"], *S.Z["key"]).solids()[0]
    return k.chamfer(S.KEY["corner"] + 0.003, None, [e for e in k.edges().filter_by(Axis.Z)]).solids()[0]
