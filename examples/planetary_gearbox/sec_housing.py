"""Housing H-01, pilot ring H-02 and the ring gear R-01. Every number from spec.py."""
import math
from aigineer import *            # noqa
from build123d import (Align, Axis, Cylinder, Edge, Face, Plane, Pos, Rot, Vector, Wire, extrude, revolve, chamfer, fillet)
import spec as _spec
import gearteeth as G
S = track(_spec)


def core(wall=None):
    """What must stay solid between the ribs: the ring gear's barrel, then one arc tangent to it that domes in over the carrier
    to the square neck around the bearings. The dome clears the cup's corner by at least one wall."""
    w = S.H["wall"] if wall is None else wall
    r0 = S.RING_OD_R + w; zb = S.Z["ring"][1] - 0.010; rt, zt = S.H["neck"] - 0.0225, S.H["dome_top"]
    cx = (r0 ** 2 - rt ** 2 - (zt - zb) ** 2) / (2 * (r0 - rt)); q = r0 - cx          # center on the barrel's end plane: tangent there
    cup = q - math.hypot(S.R["cup"] - cx, S.Z["ceiling"] - zb)
    if cup < w - 0.001:
        raise ValueError(f"dome leaves {cup:.3f} over the cup corner, under the {w:.3f} wall")
    P = lambda r, z: Vector(r, 0, z)
    a1 = math.atan2(zt - zb, rt - cx)
    e = [Edge.make_line(P(0, -0.01), P(r0, -0.01)), Edge.make_line(P(r0, -0.01), P(r0, zb)),
         Edge.make_three_point_arc(P(r0, zb), P(cx + q * math.cos(a1 / 2), zb + q * math.sin(a1 / 2)), P(rt, zt)),
         Edge.make_line(P(rt, zt), P(0, zt)), Edge.make_line(P(0, zt), P(0, -0.01))]
    return revolve(Face(Wire(e)), Axis.Z).solids()[0]


def _soften(tool, a, r, sides=()):
    """Radius every inside corner the cutter leaves at the floor: all edges except those on the open sides and the
    straight walls that run out to the mouth."""
    def deep(e):
        b = e.bounding_box()
        if b.max.X > a - 0.002 and b.min.X > a - 0.004: return False
        if sides and b.min.Y > sides[0] - 0.004: return False
        if e.geom_type.name == "LINE" and abs(b.size.X - e.length) < 1e-6: return False
        return True
    ed = [e for e in tool.edges() if deep(e)]
    for rr in (r,):
        try:
            t2 = tool.fillet(rr, ed)
            if t2.is_valid and len(t2.solids()) == 1:
                return t2.solids()[0]
        except Exception:
            continue
    FLOOR_LOG.setdefault("left square", []).append(str(tool.center()))
    return tool


FLOOR_LOG = build_log("floor")


def _side(x): return Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


def bay(y0, y1, z0, z1, cor):
    """The cut between two ribs, from the +x side: round ends, floor on the core or the neck flat, rib edges broken 0.012.
    The dome is steep to this cutter, so where it meets a rib the corner is a wall meeting a wall: the ball's own radius makes it,
    and floor_r / dome_r are that radius, not the small corner of a bull nose."""
    from build123d import loft
    H = S.H; a, ch, r = H["half"], H["rib_ch"], H["bay_r"]
    pts = lambda g: [(y0 - g, z0 - g), (y1 + g, z0 - g), (y1 + g, z1 + g), (y0 - g, z1 + g)]
    body = extrude(rounded_face(pts(0), r, _side(H["neck"])), a + 0.1 - H["neck"]).solids()[0]
    tool = max((body - cor).solids(), key=lambda s: s.volume)
    if y0 * y1 < 0:                                              # round the valley between dome and neck first, so the wall radius runs through it in one sweep
        valley = [e for e in tool.edges() if e.bounding_box().size.Y > 0.8 * (y1 - y0) and e.bounding_box().max.X < a and e.bounding_box().size.Z < 0.02
                  and z0 + 0.1 < e.center().Z < z1 - 0.1]
        tool = tool.fillet(H["bay_r"], valley).solids()[0]
    tool = _soften(tool, a + 0.1, H["dome_r"] if y0 * y1 < 0 else H["floor_r"])       # the middle bay is the deepest: it gets the bigger one
    mouth = loft([rounded_face(pts(0), r, _side(a - ch)), rounded_face(pts(ch + 0.01), r + ch + 0.01, _side(a + 0.01))])
    return tool, mouth


def corner_mouths(z0, z1):
    """Edge break all the way round an open corner: along the +x face, round the flange's own corner, along the +y face."""
    from build123d import loft
    H = S.H; a, ch, r, c, q = H["half"], H["rib_ch"], H["corner_r"], H["neck"], H["half"] - H["corner"]
    f = lambda g, x: rounded_face([(c - g, z0 - g), (q, z0 - g), (q, z1 + g), (c - g, z1 + g)], [r + g, 0, 0, r + g], _side(x))
    m = loft([f(0, a - ch), f(ch + 0.01, a + 0.01)])
    mir = m.mirror(Plane(origin=(0, 0, 0), x_dir=(0, 0, 1), z_dir=(math.sqrt(.5), -math.sqrt(.5), 0)))
    R_ = H["corner"]; quad = box(q, q + 1, q, q + 1, z0 - 0.2, z1 + 0.2)
    cone = rev_profile(q, q, [(R_ - ch, z0), (R_ - ch, z1), (R_ + 0.01, z1 + ch + 0.01), (R_ + 0.01, z0 - ch - 0.01)], smooth=False) & quad
    return [m, cone.solids()[0], mir]


def corner(z0, z1, cor):
    """The open corner beside the outer ribs. Cut from the +x side and again from the +y side by the same tool."""
    H = S.H; c, r, far = H["neck"], H["corner_r"], 1.6
    b = box(c, far, c, far, z0, z1).solids()[0]
    v = [e for e in b.edges() if e.bounding_box().size.Z > 0.5 and abs(e.center().X - c) < 1e-6 and abs(e.center().Y - c) < 1e-6]
    b = b.fillet(H["corner_v"], v).solids()[0]
    E = [e for f in (b.faces().sort_by(Axis.Z)[0], b.faces().sort_by(Axis.Z)[-1]) for e in f.edges()
         if e.bounding_box().min.X < far - 0.05 and e.bounding_box().min.Y < far - 0.05]
    b = b.fillet(r, E).solids()[0]
    tool = max((b - cor).solids(), key=lambda s: s.volume)
    ed = [e for e in tool.edges() if all(cor.distance_to(e.position_at(k)) < 1e-4 for k in (0.1, 0.5, 0.9))]
    try:
        return tool.fillet(H["floor_r"], ed).solids()[0]
    except Exception:
        FLOOR_LOG.setdefault("left square", []).append("corner")
        return tool


@part_cache
def housing_plain():
    """Two flanges, a turned core that domes in over the carrier, and sixteen ribs tying flange to flange."""
    H, Z = S.H, S.Z
    a, ch, t = H["half"], H["ch"], H["flange"]
    z0, z1 = t, Z["front"] - t
    b = rounded_prism(rounded_rect_pts(2 * a, 2 * a), H["corner"], 0.0, Z["front"]).solids()[0]
    b = b.chamfer(ch, None, [e for f in (b.faces().sort_by(Axis.Z)[0], b.faces().sort_by(Axis.Z)[-1]) for e in f.edges()]).solids()[0]
    b = b + cyl(0, 0, H["front_pilot_r"], Z["front"] - 0.05, Z["boss_top"])
    cor = core()
    w, p = H["bay_w"], H["bay_w"] + H["rib_t"]
    tools = [x for y in (-p, 0.0, p) for x in bay(y - w / 2, y + w / 2, z0 if y else H["mid_z"], z1, cor)] + [corner(z0, z1, cor)] + corner_mouths(z0, z1)
    for q in range(4):
        for x in tools:
            b = b - Rot(0, 0, 90 * q) * x
    return max(b.solids(), key=lambda s: s.volume)


@part_cache
def housing():
    """Bores, seats and taps, cut last so they stay exact."""
    R, Z, H = S.R, S.Z, S.H
    b = housing_plain()
    od_lo = BEARINGS[S.BRG_OUT][1] / 2 + 0.0002                  # mid-limit of the +0.0000/+0.0005 seat on radius
    seat = S.RING_OD_R + 0.00065                                 # 2.2210 to 2.2216: slip for the ring's compound, close on the pilot ring
    P = lambda r, z: Vector(r, 0, z)
    f = 0.045                                                    # cup corner radius (boring bar)
    zc, zs = Z["ceiling"], Z["ring"][1]
    k = f * (1 - math.sqrt(0.5))
    c1 = 0.015                                                   # lead chamfers
    fr = H["front_pilot_r"]
    pts = [("l", P(0, -0.02), P(seat + c1 + 0.02, -0.02)), ("l", P(seat + c1 + 0.02, -0.02), P(seat, c1)),
           ("l", P(seat, c1), P(seat, zs)), ("l", P(seat, zs), P(R["cup"], zs)), ("l", P(R["cup"], zs), P(R["cup"], zc - f)),
           ("a", P(R["cup"], zc - f), P(R["cup"] - k, zc - k), P(R["cup"] - f, zc)),
           ("l", P(R["cup"] - f, zc), P(od_lo + c1, zc)), ("l", P(od_lo + c1, zc), P(od_lo, zc + c1)),
           ("l", P(od_lo, zc + c1), P(od_lo, Z["rib"][0])), ("l", P(od_lo, Z["rib"][0]), P(R["rib_bore"], Z["rib"][0])),
           ("l", P(R["rib_bore"], Z["rib"][0]), P(R["rib_bore"], Z["rib"][1])), ("l", P(R["rib_bore"], Z["rib"][1]), P(od_lo, Z["rib"][1])),
           ("l", P(od_lo, Z["rib"][1]), P(od_lo, Z["boss_top"] - c1)), ("l", P(od_lo, Z["boss_top"] - c1), P(od_lo + c1 + 0.02, Z["boss_top"] + 0.02)),
           ("l", P(od_lo + c1 + 0.02, Z["boss_top"] + 0.02), P(0, Z["boss_top"] + 0.02)), ("l", P(0, Z["boss_top"] + 0.02), P(0, -0.02))]
    E = [Edge.make_line(p[1], p[2]) if p[0] == "l" else Edge.make_three_point_arc(*p[1:]) for p in pts]
    b = b - revolve(Face(Wire(E)), Axis.Z)
    # front pilot: a register the size of the motor's own, with a lead chamfer
    b = b - rev_profile(0, 0, [(fr - 0.015, Z["boss_top"] + 0.001), (fr + 0.02, Z["boss_top"] + 0.001), (fr + 0.02, Z["boss_top"] - 0.034)], smooth=False)
    tap = SCREWS[S.SCREW]["tap"] / 2; maj = SCREWS[S.SCREW]["d"] / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * S.BH, sy * S.BH
            for z0, z1 in ((-0.01, H["flange"] + 0.12), (Z["front"] - H["flange"] - 0.12, Z["front"] + 0.01)):
                b = b - cyl(x, y, tap, z0, z1)
            b = b - rev_profile(x, y, [(0, -0.001), (maj + 0.006, -0.001), (0, maj + 0.005)], smooth=False)
            b = b - rev_profile(x, y, [(0, Z["front"] + 0.001), (maj + 0.006, Z["front"] + 0.001), (0, Z["front"] - maj - 0.005)], smooth=False)
    return b.solids()[0]


@part_cache
def pilot_ring():
    R, Z = S.R, S.Z
    o = S.RING_OD_R + 0.0004
    pts = [(R["pilot_id"] + 0.012, Z["pilot_web"][0]), (o - 0.015, Z["pilot_web"][0]), (o, 0.015), (o, Z["pilot_rim"][1]),
           (R["pilot_rim_id"], Z["pilot_rim"][1]), (R["pilot_rim_id"], Z["pilot_web"][1] + 0.030)]
    P = lambda p: Vector(p[0], 0, p[1])
    E = [Edge.make_line(P(a), P(b)) for a, b in zip(pts, pts[1:])]
    r, zw = R["pilot_rim_id"], Z["pilot_web"][1]
    k = 0.030 * (1 - math.sqrt(0.5))
    E.append(Edge.make_three_point_arc(Vector(r, 0, zw + 0.030), Vector(r - k, 0, zw + k), Vector(r - 0.030, 0, zw)))
    q = [(r - 0.030, zw), (R["pilot_id"] + 0.012, zw), (R["pilot_id"], zw - 0.012), (R["pilot_id"], 0.012), (R["pilot_id"] + 0.012, 0.0)]
    E += [Edge.make_line(P(a), P(b)) for a, b in zip(q, q[1:])]
    return revolve(Face(Wire(E)), Axis.Z).solids()[0]


@part_cache
def ring_blank():
    z0, z1 = S.Z["ring"]; o, c = S.RING_OD_R, 0.012
    i = S.NR / (2 * S.DP) - 1 / S.DP
    return rev_profile(0, 0, [(i, z0), (o - c, z0), (o, z0 + c), (o, z1 - c), (o - c, z1), (i, z1)], smooth=False)


@part_cache
def ring_gear():
    z0, z1 = S.Z["ring"]
    t = G.prism(G.outline(S.NR, S.DP, S.PA, thin=S.THIN, rho=S.R_ROOT, internal=True), z0 - 0.01, z1 + 0.01)
    return (ring_blank() - t).solids()[0]
