"""Ways to build: rivets, guides, toothed belts, and how a choice is made. python3 qualification/test_ways.py"""
import math, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "ai-gineer", "lib"))
from aigineer import riveting as R, slides as S, syncbelt as B, weigh_up as W


class Rivets(unittest.TestCase):
    def test_range_wider_than_grip_is_refused(self):
        s = R.stack([("a", 0.125, 0.004), ("b", 0.0625, 0.004)])
        self.assertAlmostEqual(s["lo"], 0.1795); self.assertAlmostEqual(s["hi"], 0.1955)
        t = [dict(R.RIVETS[0], id="made up", dia=0.1875, grip_lo=0.180, grip_hi=0.190)]
        self.assertIsNone(R.choose(s, table=t)["rivet"])
        self.assertIsNotNone(R.choose(R.stack([("a", 0.125, 0.002), ("b", 0.0625, 0.0004)]), table=t)["rivet"])

    def test_nominal_diameter_says_nothing_about_grip(self):
        s = R.stack([("gusset", 0.125, 0.004), ("wall", 0.0625, 0.004)])
        got = R.choose(s)["rivet"]
        self.assertEqual(got["id"], "97447A050")                 # the stronger steel-mandrel one starts at 0.188: a thin tube would leave it loose
        self.assertIn("97517A050", [q[0] for q in R.choose(s)["turned_down"]])

    def test_group_carries_the_moment(self):
        g = R.group([(-1, 0), (1, 0)], Fy=100, at=(4, 0))
        self.assertAlmostEqual(g["most"], 250.0)                 # 50 each, and 400 in-lb over 2 in
        self.assertTrue(R.group([(0, 0)], M=10)["turning_unheld"])

    def test_edge_and_tearout(self):
        r = R.choose(R.stack([("p", 0.125, 0.002), ("w", 0.0625, 0.002)]))["rivet"]
        self.assertTrue(all(q["ok"] for q in R.check(r, 60, [("wall", 0.0625, "6061-T6")], 0.40)))
        self.assertFalse(all(q["ok"] for q in R.check(r, 60, [("wall", 0.0625, "6061-T6")], 0.20)))

    def test_order_covers_a_head(self):
        riv = [((0, 0, 0), (0, 0, 1))]; tube = ("next tube", (-1, 1, -1, 1, 0.8, 1.8)); hit = R.nose_hits
        self.assertTrue(R.order([("bracket", [], [tube]), ("gusset", riv, [])], hit))
        self.assertFalse(R.order([("gusset", riv, []), ("bracket", [], [tube])], hit))


class Slides(unittest.TestCase):
    st = lambda s, k=3000.0, p=0.005: S.Station("x", k, p, 200.0, 0.005)
    def test_play_grows_with_reach(self):
        a = S.screen(self.st(), self.st(), 0, 113, 8, 24, 0.5)
        self.assertAlmostEqual(a["play_in"], 0.005 * (3.5 + 2.5))
        self.assertAlmostEqual(a["near_lb"], 14.125)
    def test_no_verdict_of_verified(self):
        self.assertNotIn("verified", S.screen(self.st(), self.st(), 0, 1, 8, 8, 1)["state"])
    def test_unknown_link_is_not_rigid(self):
        with self.assertRaises(ValueError):
            S.series(1000, None)
        self.assertAlmostEqual(S.series(1000, 1000), 500)
    def test_binding(self):
        self.assertAlmostEqual(S.binds(10, 5, 0.25), 1.0)
        self.assertLess(S.binds(10, 5, 0.005), 0.05)


class Belts(unittest.TestCase):
    def test_twenty_teeth(self):
        self.assertAlmostEqual(B.travel_in(20) * 25.4, 100.0); self.assertAlmostEqual(B.pitch_r(20) * 25.4, 15.9155, 3)
    def test_torque_and_shaft(self):
        self.assertAlmostEqual(B.torque(150, 100, 20), 50 * B.pitch_r(20)); self.assertAlmostEqual(B.on_shaft([(150, 90), (100, 90)]), 250.0)
        self.assertAlmostEqual(B.on_shaft([(150, 90), (100, -90)]), 50.0)
    def test_work_by_each_mass(self):
        lb, inch = 1 / 0.45359237, 1 / 0.0254
        j = B.lift_work([2 * lb, 3 * lb], [0.30 * inch, 0.60 * inch]) * 0.112984829
        self.assertAlmostEqual(j, 23.544, 1)
    def test_stage_positions_from_routing(self):
        self.assertEqual(B.cascade(30, [0]), [0.0, 30, 60]); self.assertEqual(B.cascade(20, [0, 1]), [0.0, 20, 40, 60])
    def test_drag_changes_the_order(self):
        self.assertFalse(B.free_order([30, 30], [5, 4], [6, 8])["sure"]); self.assertTrue(B.free_order([30, 30], [1, 1], [6, 20])["sure"])
        self.assertNotEqual(B.free_order([30, 30], [1, 1], [6, 8])["order"], B.free_order([30, 30], [9, 1], [6, 8])["order"])
    def test_a_belt_is_judged_by_its_own_maker(self):
        ok = B.judge("optibelt OMEGA linear 5M 15", 55, 24, 12, 70, 8); no = B.judge("generic 5M 15 (Gates table)", 55, 24, 12, 70, 8)
        self.assertFalse(ok["problems"]); self.assertTrue(no["problems"])
        self.assertTrue(B.judge("optibelt OMEGA linear 5M 15", 55, 24, 12, 70, 5)["problems"])
        self.assertTrue(B.judge("optibelt OMEGA linear 5M 15", 55, 12, 6, 70, 8, turns_back=[0.5])["problems"])


class Choosing(unittest.TestCase):
    def ways(s):
        return [W.Way("a", {}, dict(cost=100, score=9), frozenset({"mill"})), W.Way("b", {}, dict(cost=60, score=8), frozenset({"drill"})), W.Way("c", {}, dict(cost=20, score=3), frozenset({"drill"})), W.Way("d", {}, dict(cost=10, score=float("nan")), frozenset({"drill"}))]
    def test_tools_and_money_change_the_choice(self):
        sc = lambda w: w.figures["score"]; g = dict(cost=("most", 200), score=("least", 5))
        self.assertEqual(W.pick(self.ways(), g, sc, {"mill", "drill"})["chosen"], "a"); r = W.pick(self.ways(), g, sc, {"drill"})
        self.assertEqual(r["chosen"], "b"); self.assertIn("needs mill", r["out"]["a"]); self.assertIn("d", r["asked"])
        self.assertIsNone(W.pick(self.ways(), dict(cost=("most", 30), score=("least", 5)), sc, {"drill"})["chosen"])
    def test_beaten_all_round(self):
        w = self.ways()[:2] + [W.Way("e", {}, dict(cost=70, score=7))]
        self.assertEqual(W.pick(w, {}, lambda q: q.figures["score"], {"mill", "drill"}, sense=dict(cost="low", score="high"))["beaten"], {"e": "b"})
    def test_what_turns_it(self):
        t = W.turns_on(self.ways()[:3], {}, lambda q: q.figures["score"], {"mill", "drill"}, "a", "score"); self.assertEqual(t["then"], "b")


if __name__ == "__main__":
    unittest.main()
