"""The full check leaves out what can't matter and nothing else. python3 qualification/test_within.py

within.under against the kernel's own distance between whole solids, on made-up shapes in awkward places; sweeps in shares against sweeps in one piece; the bounds
against points on the faces they are about; and the ways it can go wrong."""
import math, os, random, sys, unittest
from unittest.mock import patch
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("AIGINEER_LIB", os.path.join(HERE, "..", "skills", "ai-gineer", "lib")))
os.environ.setdefault("AIGINEER_WORKERS", "1")
from build123d import (Align, Axis, Box, Compound, Cone, Cylinder, GeomType, Polyline, Pos, Rot, Sphere, Torus, Vector, chamfer, extrude, fillet, make_face)
from aigineer import Module, Part, bounds, checkrun, within

TOUCH, NEED = 1e-4 + 1e-9, 0.10
one = lambda s: s.solids()[0]      # noqa: E731


def teeth(n, low, high, h, ring=False, turn=0.0):
    P = [(r * math.cos(t), r * math.sin(t)) for i in range(n) for da, r in ((-.3, low), (-.12, high), (.12, high), (.3, low)) for t in [2 * math.pi * (i + da) / n + turn]]
    s = extrude(make_face(Polyline(*P, close=True)), h)
    return one(Cylinder(high + .2, h, align=(Align.CENTER, Align.CENTER, Align.MIN)) - s if ring else s)


def plate():
    s = Box(3, 3, .25)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            s -= Pos(i, j, 0) * Cylinder(.2 + .05 * (i + j), 1)
    return one(s)


def pocketed():
    return one(fillet((Box(2, 2, 1.5) - Pos(0, 0, .3) * Box(1.4, 1.4, 1.5)).edges().filter_by(Axis.Z), .1))


def pair():
    return Compound(children=[Box(1, 1, 1).solid(), (Pos(4, 0, 0) * Box(1, 1, 1)).solid()])


def slow(a, b, off=(0, 0, 0)):
    """the kernel on whole bodies, one by one"""
    return min(x.distance_to(y) for x in (Pos(*off) * a).solids() for y in b.solids())


RING = one(chamfer((Cylinder(1, .5) - Cylinder(.6, 2)).edges().group_by(Axis.Z)[-1], .06))
CUBE = one(Box(.2, .2, .2))
CASES = dict(
    touching=(one(Box(1, 1, 1)), one(Pos(1, 0, 0) * Box(1, 1, 1)), (0, 0, 0)),
    tangent_cylinders=(one(Cylinder(.5, 1)), one(Pos(1.25, 0, 0) * Cylinder(.75, 1)), (0, 0, 0)),
    tangent_ball_in_a_bore=(one(Pos(.2, 0, 0) * Sphere(.4)), RING, (0, 0, 0)),
    just_over_the_limit=(one(Box(1, 1, 1)), one(Pos(1 + NEED + 1e-6, 0, 0) * Box(1, 1, 1)), (0, 0, 0)),
    just_under_the_limit=(one(Box(1, 1, 1)), one(Pos(1 + NEED - 1e-6, 0, 0) * Box(1, 1, 1)), (0, 0, 0)),
    overlap_of_a_hair=(one(Box(1, 1, 1)), one(Pos(1 - 1e-5, 0, 0) * Box(1, 1, 1)), (0, 0, 0)),
    crossed_with_no_corner_inside=(one(Box(3, .2, .2)), one(Box(.2, .2, 3)), (0, .05, 0)),
    pin_loose_in_a_hole=(one(Cylinder(.59, 2)), RING, (0, 0, 0)),
    pin_through_a_plate=(one(Pos(1, 1, 0) * Cylinder(.25, 2)), plate(), (0, 0, 0)),
    pin_too_big_for_its_hole=(one(Pos(1, 1, 0) * Cylinder(.35, 2)), plate(), (0, 0, 0)),
    teeth_in_step=(teeth(12, .7, .9, .3), teeth(12, .72, .93, .3, ring=True), (0, 0, 0)),
    teeth_out_of_step=(teeth(12, .7, .9, .3), teeth(12, .72, .93, .3, ring=True, turn=.2), (0, 0, 0)),
    teeth_half_slid_out=(teeth(12, .7, .9, .3), teeth(12, .72, .93, .3, ring=True), (0, 0, -.17)),
    deep_in_a_pocket=(one(Pos(.3, .2, .4) * Box(.7, .8, 1)), pocketed(), (0, 0, 0)),
    against_a_pocket_wall=(one(Pos(.34, 0, .4) * Box(.7, .8, 1)), pocketed(), (0, 0, 0)),
    turned_every_way=(one(Pos(.9, .2, .1) * Rot(20, 35, 50) * Box(1, .4, .3)), one(Rot(10, 70, 5) * RING), (.05, 0, 0)),
    buried=(CUBE, one(Box(1, 1, 1)), (0, 0, 0)),
    buried_in_one_of_two_bodies=(one(Pos(4, 0, 0) * CUBE), pair(), (0, 0, 0)),
    loose_in_a_closed_hollow=(CUBE, one(Box(2, 2, 2) - Box(1.6, 1.6, 1.6)), (0, 0, 0)),
    in_the_skin_of_a_closed_hollow=(one(Box(.05, .05, .05)), one(Box(2, 2, 2) - Box(1.6, 1.6, 1.6)), (0, 0, .9)),
    ring_round_nothing=(one(Torus(.8, .1)), one(Cylinder(.3, 1)), (0, 0, 0)),
    tip_of_a_cone=(one(Pos(0, 0, .3) * Rot(180, 0, 0) * Cone(.3, 0, .5)), one(Pos(0, 0, -.5) * Box(1, 1, 1)), (0, 0, 0)),
)


class SameAsWhole(unittest.TestCase):
    def one_case(self, name, a, b, off):
        want = slow(a, b, off)
        for x, y, o in ((a, b, off), (b, a, [-c for c in off])):
            for limit in (TOUCH, .03, NEED, NEED + .012, .5):
                d, sure = within.under(x, y, limit, o)
                if want < limit:
                    self.assertIsNotNone(d, (name, limit, want)); self.assertAlmostEqual(d, want, 9, (name, limit))
                else:
                    self.assertIsNone(d, (name, limit, want)); self.assertLessEqual(sure, want + 1e-9, (name, limit)); self.assertGreaterEqual(sure, limit)

    def test_awkward_places(self):
        for name, (a, b, off) in CASES.items():
            with self.subTest(name):
                self.one_case(name, a, b, off)

    def test_anywhere(self):
        R, S = random.Random(7), [c[0] for c in CASES.values()] + [c[1] for c in CASES.values()]
        for n in range(60):
            a, b = R.choice(S), Rot(*(R.choice([0, 90, R.uniform(0, 360)]) for _ in range(3))) * R.choice(S)
            with self.subTest(n):
                self.one_case(n, a, b, tuple(R.choice([0, R.uniform(-1, 1)]) for _ in range(3)))


class Bounds(unittest.TestCase):
    def test_no_face_is_nearer_than_it_says(self):
        """points on every face of one, against every face of the other: none closer than apart() allows"""
        shapes = [RING, plate(), teeth(9, .7, .9, .3, ring=True), one(Rot(30, 20, 10) * RING), one(Pos(.1, .2, .3) * Sphere(.3)), one(Rot(50, 0, 20) * plate())]
        for a in shapes:
            for b in shapes:
                A, B = bounds.faces(a).shifted((.03, -.02, .4)), bounds.faces(b)
                far = bounds.apart(A, B)
                for i, f in enumerate(A.of):
                    for uv in ((.5, .5), (.1, .9), (.8, .3)):
                        p = Vector(*(Vector(f.position_at(*uv)) + Vector(.03, -.02, .4)))
                        if a is not b and f.distance_to(f.position_at(*uv)) < 1e-7:
                            for j, g in enumerate(B.of):
                                self.assertLessEqual(far[i, j], g.distance_to(p) + 1e-9, (f.geom_type, g.geom_type))

    def test_a_hole_with_something_in_it_is_no_free_space(self):
        """a ring face with an island of its own part in the hole: the free disk stops short of the island's edges"""
        s = one((Cylinder(1, .5) - Pos(0, 0, .1) * (Cylinder(.8, .5) - Cylinder(.2, .5))))
        top = [f for f in s.faces() if f.geom_type == GeomType.PLANE and f.center().Z > .2 and f.area > .5][0]
        for c, r in bounds._holes(top, (0, 0, 1), tuple(top.center())):
            self.assertLessEqual(r, .8 + 1e-6); self.assertGreater(min(top.distance_to(Vector(*c)), 1), r - 1e-6)

    def test_an_unknown_face_is_near_everything(self):
        with patch.object(bounds, "_face", lambda f: None):
            self.assertTrue((bounds.apart(bounds.Faces(RING), bounds.Faces(one(Pos(50, 0, 0) * CUBE))) == 0).all())
            self.assertAlmostEqual(within.under(one(Pos(1.5, 0, 0) * Box(.2, .2, .2)), one(Rot(0, 0, 1) * RING), .5)[0], .4, 6)


def module(moving, still, path):
    m = Module("s"); m.add(Part("A-01", "Slider", "FE", "bought", moving, group="moves", src="catalog a")); m.add(Part("B-01", "Block", "FE", "bought", still, src="catalog b"))
    m.removal("out", ["A-01"], path)
    return m


class Sweeps(unittest.TestCase):
    PATHS = dict(
        meets_something_on_the_way=(one(Pos(0, 0, 2) * Box(.4, .4, .4)), plate(), [(0, 0, -4)]),                       # clear at both ends
        around_a_corner=(one(Pos(-3, 0, 1) * Box(.2, .2, .2)), one(Box(1, 1, 1)), [(2.2, 0, 0), (0, 0, -.6), (2, 0, 0)]),
        teeth_slide_out=(teeth(12, .7, .9, .3), teeth(12, .72, .93, .3, ring=True), [(0, 0, -.8)]),
        teeth_out_of_step=(one(Pos(0, 0, .5) * teeth(12, .7, .9, .3)), teeth(12, .72, .93, .3, ring=True, turn=.2), [(0, 0, -1.2)]),
        slides_on_a_face=(one(Pos(-1, 0, .75) * Box(.5, .5, .5)), one(Box(3, 1, 1)), [(2, 0, 0)]),
        digs_in_at_the_last_step=(one(Pos(0, 0, 1.2) * Box(.5, .5, .5)), one(Box(1, 1, 1)), [(0, 0, -.46)]),
    )

    def test_like_whole_solids_and_in_any_number_of_shares(self):
        for name, (a, b, path) in self.PATHS.items():
            with self.subTest(name):
                with patch.dict(os.environ, AIGINEER_FULL_DISTANCE="1"):
                    want = checkrun.sweep_unit([a], b, path)
                self.assertEqual(checkrun.sweep_unit([a], b, path), want)
                for n in (2, 3, 7):
                    got = [checkrun.sweep_unit([a], b, path, steps=(i + 1, n)) for i in range(n)]
                    self.assertEqual(min((g for g in got if g), default=None), want)
        self.assertIsNone(checkrun.sweep_unit([self.PATHS["teeth_slide_out"][0]], self.PATHS["teeth_slide_out"][1], [(0, 0, -.8)]))
        self.assertIsNotNone(checkrun.sweep_unit([self.PATHS["digs_in_at_the_last_step"][0]], one(Box(1, 1, 1)), [(0, 0, -.46)]))

    def test_a_thin_web_met_at_one_step_only(self):
        """Both are thinner than a step and the boxes overlap all the way, so one jump too far, or one step in nobody's share, goes through it."""
        a = one(Pos(0, 0, .9) * Box(.5, .5, .01))
        for k in (1, 3, 8, 20, 31):
            b = one(Box(2, 2, 2) - Box(1.6, 1.6, 3) + Pos(0, 0, .9 - .05 * k) * Box(1.7, 1.7, .01))
            self.assertEqual(checkrun.sweep_unit([a], b, [(0, 0, -1.8)])[0], k)
            for n in (2, 3, 7):
                got = [checkrun.sweep_unit([a], b, [(0, 0, -1.8)], steps=(i + 1, n)) for i in range(n)]
                self.assertEqual([g[0] for g in got if g], [k], (k, n))

    def test_every_step_is_in_one_share(self):
        u = dict(kind="sweep", label="s", path=[(0, 0, -1.02), (.33, 0, 0)])
        for seconds in (20, 100, 1e5):
            bits = checkrun._split(u, seconds); n = checkrun._count_steps(u["path"])
            self.assertEqual(sorted(k for b in bits for k in range(1, n + 1) if k >= b["steps"][0] and (k - b["steps"][0]) % b["steps"][1] == 0), list(range(1, n + 1)))
            self.assertEqual(len({b["label"] for b in bits}), len(bits))


class Buried(unittest.TestCase):
    def test_in_the_one_that_moved_and_in_the_one_that_did_not(self):
        big, bit, off = one(Box(1, 1, 1)), one(Pos(3.1, .1, .1) * Box(.1, .1, .1)), (3.0, 0.0, 0.0)
        self.assertEqual(within.under(big, bit, TOUCH, off), (0.0, 0.0))
        self.assertEqual(within.under(bit, big, TOUCH, tuple(-x for x in off)), (0.0, 0.0))
        for x, y in ((big, bit), (bit, big)):
            self.assertIsNone(within.under(x, y, TOUCH)[0])


class WhatWasMissed(unittest.TestCase):
    """The full check of 0.4.0 passed these: a part buried whole inside one body of a bought part that has several."""

    def test_buried_in_a_part_of_two_bodies(self):
        for group in ("fixed", "moves"):
            for env in ("", "1"):
                with patch.dict(os.environ, AIGINEER_FULL_DISTANCE=env):
                    m = Module("m"); m.add(Part("U-01", "Pair", "FE", "bought", pair(), src="catalog x")); m.add(Part("U-02", "Cube", "FE", "bought", CUBE, group=group, src="catalog y"))
                    got = m.check()
                self.assertEqual([(c["kind"], c.get("vol_in3")) for c in got], [("overlap", .008)], (group, env))


class WhenItGoesWrong(unittest.TestCase):
    def test_no_answer_means_whole_solids(self):
        a, b = CASES["teeth_in_step"][:2]
        with patch.object(within, "under", side_effect=within.Unfinished) as f:
            self.assertAlmostEqual(checkrun._distance(a, b, .5)[0], slow(a, b), 9); self.assertTrue(f.called)

    def test_an_error_is_not_a_pass(self):
        with patch.object(within, "under", side_effect=RuntimeError("broken")), self.assertRaises(RuntimeError):
            checkrun.pair_unit(CUBE, one(Pos(.25, 0, 0) * CUBE), "a", "b", 0, 0, .1, True, 1e-4)

    def test_the_audit_setting_asks_about_whole_solids(self):
        with patch.dict(os.environ, AIGINEER_FULL_DISTANCE="1"), patch.object(within, "under") as f:
            checkrun._distance(CUBE, one(Pos(1, 0, 0) * CUBE), .1); self.assertFalse(f.called)


if __name__ == "__main__":
    unittest.main()
