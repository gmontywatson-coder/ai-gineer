"""Rounded sketches: every corner, inside or outside, becomes a tangent fillet. python3 qualification/test_shapes.py

The expected areas are worked out here from the corner angles alone, not with the library: rounding a corner that turns by
2h with radius r moves r^2 (tan h - h) of area, out of an outside corner and into an inside one."""
import math, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("AIGINEER_LIB", os.path.join(HERE, "..", "skills", "ai-gineer", "lib")))
from build123d import Plane
from aigineer import rounded_face, rounded_outline, rounded_prism

ELL = [(0, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2)]
TEE = [(0, 0), (3, 0), (3, 1), (2, 1), (2, 3), (1, 3), (1, 1), (0, 1)]
SLOT = [(0, 0), (4, 0), (4, 2), (2.5, 2), (2.5, 0.8), (1.5, 0.8), (1.5, 2), (0, 2)]
SKEW = [(0, 0), (4, -0.5), (5, 2), (3, 1.4), (2.2, 3.5), (1.4, 1.2), (-0.5, 2.5)]      # sharp and shallow corners, both ways
SHAPES = dict(ell=ELL, tee=TEE, slot=SLOT, skew=SKEW)


def shoelace(p):
    return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2


def corner(p, i):
    """Signed turn at corner i of a counter-clockwise outline: + outside corner, - inside corner."""
    (ax, ay), (bx, by), (cx, cy) = p[i - 1], p[i], p[(i + 1) % len(p)]
    return math.atan2((bx - ax) * (cy - by) - (by - ay) * (cx - bx), (bx - ax) * (cx - bx) + (by - ay) * (cy - by))


def area(p, rr):
    out = shoelace(p)
    for i, r in enumerate(rr):
        t = corner(p, i); h = abs(t) / 2
        out -= math.copysign(r * r * (math.tan(h) - h), t)
    return out


def inside(p, q):
    x, y = q; hit = False
    for i in range(len(p)):
        (x0, y0), (x1, y1) = p[i - 1], p[i]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def ends(arc):
    """Directions of travel at the two ends of an arc given by three points."""
    _, a, m, b = arc
    d = 2 * (a[0] * (m[1] - b[1]) + m[0] * (b[1] - a[1]) + b[0] * (a[1] - m[1]))
    s = [q[0] ** 2 + q[1] ** 2 for q in (a, m, b)]
    c = ((s[0] * (m[1] - b[1]) + s[1] * (b[1] - a[1]) + s[2] * (a[1] - m[1])) / d,
         (s[0] * (b[0] - m[0]) + s[1] * (a[0] - b[0]) + s[2] * (m[0] - a[0])) / d)
    ccw = (m[0] - a[0]) * (b[1] - m[1]) - (m[1] - a[1]) * (b[0] - m[0]) > 0
    out = []
    for q in (a, b):
        u = (q[0] - c[0], q[1] - c[1]); n = math.hypot(*u)
        out.append((-u[1] / n, u[0] / n) if ccw else (u[1] / n, -u[0] / n))
    return out, math.dist(a, c)


class RoundedOutline(unittest.TestCase):
    def test_one_inside_corner(self):
        self.assertAlmostEqual(rounded_face(ELL, [0, 0, 0, 0.2, 0, 0]).area, 3 + 0.04 * (1 - math.pi / 4), places=6)

    def test_each_corner_alone_and_all_together(self):
        for name, p in SHAPES.items():
            cases = [[0.15 if k == i else 0 for k in range(len(p))] for i in range(len(p))] + [[0.15] * len(p)]
            cases.append([0.04 + 0.015 * k for k in range(len(p))])                    # a radius of its own per corner
            for rr in cases:
                for way in (1, -1):                                                    # drawn either way round
                    with self.subTest(shape=name, radii=rr, way=way):
                        f = rounded_face(p[::way], rr[::way])
                        self.assertTrue(f.is_valid)
                        self.assertAlmostEqual(f.area, area(p, rr), places=6)

    def test_arcs_are_tangent_and_on_the_right_side(self):
        for name, p in SHAPES.items():
            segs = rounded_outline(p, 0.15); arcs = [k for k, s in enumerate(segs) if s[0] == "arc"]
            self.assertEqual(len(arcs), len(p), name)
            for k in arcs:
                with self.subTest(shape=name, arc=segs[k]):
                    before, after = segs[k - 1], segs[(k + 1) % len(segs)]
                    self.assertEqual((before[0], after[0]), ("line", "line"))
                    dirs, r = ends(segs[k]); self.assertAlmostEqual(r, 0.15, places=9)
                    for line, d in ((before, dirs[0]), (after, dirs[1])):
                        L = math.dist(line[1], line[2])
                        self.assertAlmostEqual(((line[2][0] - line[1][0]) * d[0] + (line[2][1] - line[1][1]) * d[1]) / L, 1.0, places=9)
                    i = min(range(len(p)), key=lambda j: math.dist(p[j], segs[k][2]))
                    self.assertEqual(inside(p, segs[k][2]), corner(p, i) > 0)          # an inside fillet adds material

    def test_a_radius_too_big_is_shrunk_on_inside_corners_too(self):
        log = "test_shapes shrink"
        segs = rounded_outline(SLOT, 0.9, tag=log)
        self.assertTrue(rounded_face(SLOT, 0.9).is_valid)
        self.assertTrue(all(ends(s)[1] <= 0.9 + 1e-9 for s in segs if s[0] == "arc"))
        self.assertTrue(all(0 - 1e-9 <= q[0] <= 4 + 1e-9 and 0 - 1e-9 <= q[1] <= 2 + 1e-9 for s in segs for q in s[1:]))

    def test_solid_and_other_planes(self):
        b = rounded_prism(TEE, 0.2, 0.5, 0.75)
        self.assertTrue(b.is_valid); self.assertAlmostEqual(b.volume, 0.25 * area(TEE, [0.2] * 8), places=6)
        self.assertAlmostEqual(rounded_face(TEE, 0.2, Plane.XZ).area, area(TEE, [0.2] * 8), places=6)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])
