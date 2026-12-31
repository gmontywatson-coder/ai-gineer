"""One change to an accepted part: it stays where it was agreed, it redraws only what it has to, two people's changes don't hide each other, and
nothing short of a full export looks like a release.   python3 qualification/test_edit.py      Shapes and names are made up."""
import json, os, shutil, subprocess, sys, tempfile, unittest
from unittest.mock import patch
HERE = os.path.dirname(os.path.abspath(__file__)); EX = os.path.join(HERE, "..", "examples", "local_edit")
LIB = os.path.abspath(os.environ.get("AIGINEER_LIB", os.path.join(HERE, "..", "skills", "ai-gineer", "lib"))); sys.path[:0] = [LIB]
import warnings; warnings.simplefilter("ignore", ResourceWarning)
from build123d import Axis, Box, Cylinder, Pos, Rot, Sphere, Unit, export_step
import aigineer as A
from aigineer import edit, handoff, printed, release
from aigineer.geom import box

BLOCK = lambda: box(0, 4, 0, 2, 0, 1)


def run(*a, cwd=None, **env):
    e = dict(os.environ, PYTHONPATH=LIB, AIGINEER_LIB=LIB, AIGINEER_WORKERS="1", **env)
    return subprocess.run([sys.executable, *a], cwd=cwd, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


class Locality(unittest.TestCase):
    ZONE = {"left": (0.4, 1.6, -0.01, 1.2, 0.2, 0.8)}; MOUTH = {"mouth": (0.4, 1.6, -0.01, 0.01, 0.2, 0.8)}
    POCKET = lambda s, x=0.5: box(x, x + 1, -0.1, 1, 0.25, 0.75)

    def test_only_what_was_agreed(self):
        r = edit.compare(BLOCK(), BLOCK() - self.POCKET(), self.ZONE, opens=self.MOUTH, keep={"top": (0, 4, 0, 2, 0.9, 1)})
        self.assertEqual(r["problems"], []); self.assertAlmostEqual(r["removed"], 0.5, 6); self.assertEqual(r["added"], 0); self.assertEqual(len(r["opened"]), 1)

    def test_same_volume_somewhere_else(self):
        r = edit.compare(BLOCK(), BLOCK() - self.POCKET(2.5), self.ZONE, opens=self.MOUTH)
        self.assertAlmostEqual(r["removed"], 0.5, 6); self.assertTrue(any("outside what was agreed" in p for p in r["problems"]))
        self.assertTrue(any("opens" in p for p in r["problems"]))

    def test_one_moved_while_the_volume_stays(self):
        old = BLOCK() - self.POCKET(); new = BLOCK() - self.POCKET(0.55)
        self.assertAlmostEqual(old.volume, new.volume, 9)
        self.assertTrue(edit.compare(old, new)["problems"])

    def test_a_chamfer_nobody_asked_for(self):
        new = BLOCK() - self.POCKET(); new = new.chamfer(0.02, None, new.edges().filter_by(Axis.Z).sort_by(Axis.X)[-2:]).solids()[0]
        self.assertTrue(any("outside" in p for p in edit.compare(BLOCK(), new, self.ZONE, opens=self.MOUTH)["problems"]))

    def test_added_is_not_hidden_by_taken(self):
        r = edit.compare(BLOCK(), BLOCK() - self.POCKET() + box(1, 2, 0, 1, 1, 1.5), self.ZONE, opens=self.MOUTH)
        self.assertAlmostEqual(r["added"], 0.5, 6); self.assertTrue(any("added to the part outside" in p for p in r["problems"]))

    def test_kept_zone_wins_over_an_allowed_one(self):
        r = edit.compare(BLOCK(), BLOCK() - self.POCKET(), self.ZONE, opens=self.MOUTH, keep={"rib": (0.9, 1.0, 0, 2, 0, 1)})
        self.assertTrue(any("rib was to be left alone" in p for p in r["problems"]))

    def test_the_mouth_is_agreed_apart_from_the_pocket(self):
        r = edit.compare(BLOCK(), BLOCK() - self.POCKET(), self.ZONE)
        self.assertEqual(len(r["problems"]), 1); self.assertIn("old skin", r["problems"][0])

    def test_two_bodies(self):
        self.assertTrue(edit.compare(BLOCK(), BLOCK() - box(1, 2, -1, 3, -1, 2), {"x": (0, 4, 0, 2, 0, 1)})["problems"])

    def test_the_real_part_is_left_as_it_was(self):
        from aigineer.parts import _geom_hash
        a, b = BLOCK(), BLOCK() - self.POCKET(); h = _geom_hash(a), _geom_hash(b); edit.compare(a, b, self.ZONE)
        self.assertEqual(h, (_geom_hash(a), _geom_hash(b)))

    def test_a_pocket_closed_by_the_plate(self):
        cup = BLOCK() - box(1, 2, 0.5, 1.5, -0.1, 0.6)
        self.assertEqual(printed.cups(BLOCK(), (0, 0, 1)), []); self.assertIn("starting on the plate", printed.cups(cup, (0, 0, 1))[0])
        self.assertEqual(printed.cups(BLOCK() - self.POCKET(), (0, 0, 1)), [])         # open at the side: no layer closes round it
        r = edit.compare(BLOCK(), cup, {"x": (0.9, 2.1, 0.4, 1.6, -0.1, 0.7)}, opens={"x": (0.9, 2.1, 0.4, 1.6, -0.1, 0.1)}, up=(0, 0, 1))
        self.assertTrue(any(n.startswith("PRINT") for n in r["notes"]))


class Openings(unittest.TestCase):
    """the whole of what was opened against the whole of what was agreed. Every case is allowed to take the material, so only the opening is judged"""
    OLD = staticmethod(lambda: Box(3, 3, 1)); ALL = {"all": (-2, 2, -2, 2, -2, 2)}
    AP = staticmethod(lambda w, h=0.2: Pos(0, 0, 0.5) * Box(w, w, h))

    def over(self, old, new, **opens):
        r = edit.compare(old, new, may_cut=self.ALL, opens=opens); self.assertIsNotNone(r["removed"]); self.assertTrue(r["opened"]); self.assertFalse([p for p in r["problems"] if "INCOMPLETE" in p])
        bad = [p for p in r["problems"] if "of the old skin outside what was agreed" in p]; self.assertEqual(bad, r["problems"]); return [float(p.split()[2]) for p in bad]

    def test_perimeter(self):
        new = self.OLD() - self.AP(1, 0.4)
        for w, want in ((1.02, 0), (1.0, 0), (0.9999, 0), (0.9997, 0.0006), (0.98, 0.0396), (0.94, 0.1164)):       # what is over is 1 - w^2, and nothing under 0.0001 an edge
            got = self.over(self.OLD(), new, a=self.AP(w)); self.assertEqual(len(got), 1 if want else 0, w); self.assertAlmostEqual(sum(got), want, 3, w)

    def test_turned_and_through_a_file(self):
        t = Pos(3, -2, 5) * Rot(20, 35, 50); old, new = t * self.OLD(), t * (self.OLD() - self.AP(1, 0.4)); self.ALL = {"all": t * Box(4, 4, 4)}
        self.assertEqual(self.over(old, new, a=t * self.AP(1.0)), []); self.assertAlmostEqual(self.over(old, new, a=t * self.AP(0.98))[0], 0.0396, 4)
        with tempfile.TemporaryDirectory() as d:
            export_step(new, os.path.join(d, "n.step"), unit=Unit.IN); back = edit.accepted(os.path.join(d, "n.step"))
        self.assertEqual(self.over(old, back, a=t * self.AP(1.0)), []); self.assertAlmostEqual(self.over(old, back, a=t * self.AP(0.98))[0], 0.0396, 4)

    def test_small_things_are_not_averaged_away(self):
        new = self.OLD() - self.AP(1, 0.4)
        self.assertAlmostEqual(self.over(self.OLD(), new - Pos(1.1, 0, 0.5) * Box(0.001, 0.5, 0.4), a=self.AP(1.02))[0], 0.0005, 6)        # a slit thinner than any grid
        self.assertTrue(self.over(self.OLD(), new - Pos(0.505, 0, 0.5) * Box(0.01, 0.01, 0.4), a=self.AP(0.99995)))                       # a bump on the end of a long film
        self.assertTrue(self.over(self.OLD(), new - Pos(1.1, 0, 0.5) * Box(0.001, 0.09, 0.4), a=self.AP(1.02)))                            # its area is under 0.0001

    def test_islands_and_faces_with_no_middle(self):
        ring = lambda i: Pos(0, 0, 0.5) * (Cylinder(0.8, 0.4) - Cylinder(i, 1)); new = self.OLD() - ring(0.5)
        self.assertEqual(self.over(self.OLD(), new, a=ring(0.5)), []); self.assertAlmostEqual(self.over(self.OLD(), new, a=ring(0.52))[0], 0.0641, 4)
        self.assertEqual(len(self.over(self.OLD(), self.OLD() - Pos(-1.5, 0, 0.5) * Box(0.4, 2.9, 0.4) - Pos(0, -1.5, 0.5) * Box(2.9, 0.4, 0.4))), 3)

    def test_zones_add_up(self):
        new = self.OLD() - self.AP(1, 0.4); side = lambda x: Pos(x, 0, 0.5) * Box(0.6, 1.1, 0.2)
        self.assertEqual(self.over(self.OLD(), new, a=side(-0.3), b=side(0.3)), []); self.assertEqual(self.over(self.OLD(), new, a=side(-0.25), b=side(0.25), c=self.AP(0.3)), [])
        self.assertAlmostEqual(self.over(self.OLD(), new, a=side(-0.31), b=side(0.31))[0], 0.02, 5)

    def test_curved_skin(self):
        for old, at in ((Cylinder(1, 2), Pos(1, 0, 0) * Rot(0, 90, 0)), (Sphere(1), Pos(0, 0, 1) * Rot(0, 0, 0))):
            new = old - at * Cylinder(0.3, 0.6); self.assertEqual(self.over(old, new, a=at * Cylinder(0.3, 0.8)), []); self.assertAlmostEqual(self.over(old, new, a=at * Cylinder(0.29, 0.8))[0], 0.019, 3)

    def test_what_cannot_be_checked_is_not_a_pass(self):
        new = self.OLD() - self.AP(1, 0.4)
        with patch.object(edit, "lost_skin", side_effect=RuntimeError("kernel")):
            self.assertTrue(any("INCOMPLETE" in p for p in edit.compare(self.OLD(), new, self.ALL, opens={"a": self.AP(2)})["problems"]))
        whole = edit._faces
        with patch.object(edit, "_faces", side_effect=lambda s: whole(s)[1:]):                    # a Boolean that loses a face says nothing: the areas do
            self.assertTrue(any("doesn't add up" in p for p in edit.compare(self.OLD(), new, self.ALL, opens={"a": self.AP(2)})["problems"]))


class Contract(unittest.TestCase):
    """the comparison is made again when anything it rests on changes, and a release that breaks it never takes the last one's place"""
    def module(self, t, shape=None, **c):
        f = os.path.join(t, "a.step")
        if not os.path.exists(f):
            export_step(BLOCK(), f, unit=Unit.IN)
        m = A.Module("s"); m.add(A.Part("Y-01", "Pad", "RES", "sla", shape or BLOCK() - box(0.5, 1.5, -0.1, 1, 0.25, 0.75), role="structure", build=(0, 0, 1)))
        m.change({"part": "Y-01", "asked": "x", "by": "y", "base": dict(file="a.step", sha256=release.sha(f)), "may_cut": {"p": (0, 4, -0.1, 2, 0, 1)}, "opens": {"m": (0.4, 1.6, -0.1, 0.1, 0.2, 0.8)}, **c}, t); return m

    def test_made_again(self):
        with tempfile.TemporaryDirectory() as t:
            m = self.module(t); r = m.change_result(); self.assertEqual(r["problems"], []); self.assertIs(m.change_result(), r)
            m.change_asked["opens"]["m"] = (0.6, 1.6, -0.1, 0.1, 0.2, 0.8); r = m.change_result(); self.assertEqual(len(r["problems"]), 1)
            p = m.get("Y-01"); p.build = (0, -1, 0); n = m.change_result(); self.assertIsNot(n, r); self.assertTrue(any(x.startswith("PRINT") for x in n["notes"]))       # now the mouth is on the plate
            p.process = "sls"; self.assertFalse(any(x.startswith("PRINT") for x in m.change_result()["notes"]))
            export_step(box(0, 4, 0, 2, 0, 1.1), os.path.join(t, "a.step"), unit=Unit.IN)
            with self.assertRaisesRegex(edit.EditError, "not the file this change was written for"):
                m.change_result()

    def test_release_stands(self):
        with tempfile.TemporaryDirectory() as t:
            out = os.path.join(t, "out"); self.module(t).export(out, previews=False); was = release.listing(out)
            for kw in (dict(opens={}), dict(shape=BLOCK() - box(2.5, 3.5, -0.1, 1, 0.25, 0.75))):
                with self.assertRaisesRegex(release.ReleaseError, "the last release stands"):
                    self.module(t, **kw).export(out, previews=False)
            with patch.object(edit, "lost_skin", side_effect=RuntimeError("kernel")), self.assertRaisesRegex(release.ReleaseError, "INCOMPLETE"):
                self.module(t).export(out, previews=False)
            self.assertEqual(release.listing(out), was)

    def test_another_part_moved(self):
        with tempfile.TemporaryDirectory() as t:
            out = os.path.join(t, "out"); two = lambda s, **c: (lambda m: (m.add(A.Part("Y-02", "Lid", "AL", "cnc_mill", box(10, 11, 0, s, 0, 1), role="structure")), m)[1])(self.module(t, **c))
            two(1).export(out, previews=False)
            with self.assertRaisesRegex(release.ReleaseError, "Y-02 changed since the last release too"):
                two(2).export(out, previews=False)
            two(2, also=["Y-02"]).export(out, previews=False)

    def test_flags_that_were_there(self):
        with tempfile.TemporaryDirectory() as t:
            m = self.module(t); p = m.get("Y-01"); r = m.change_result(); look, wall = "unbroken exterior corners (12, 28 in of edge): x", "thin wall 0.050 in (< 0.06 for sla) near (1, 1, 1)"
            r["had"], r["looks"] = [look, wall], {edit._head(look)}
            a, b, c, d, e = edit.already(m, p, [look, look.replace("12", "10"), wall, wall.replace("0.050", "0.020"), "safety factor 0.80 under 1.0: it fails"])
            self.assertIn(edit.HAD, a); self.assertNotIn(edit.HAD, b); self.assertIn("[the accepted part", b); self.assertEqual(c, wall); self.assertIn("thin wall 0.050", d); self.assertNotIn(edit.HAD, d); self.assertTrue(e.endswith("fails"))


class References(unittest.TestCase):
    def test_exactly_one(self):
        top = lambda f: abs(f.center().Z - 1) < 1e-6
        self.assertAlmostEqual(edit.pick(BLOCK().faces(), top, what="top").area, 8)
        split = BLOCK() - box(1.9, 2.1, -1, 3, 0.5, 2)
        with self.assertRaisesRegex(edit.EditError, "top: found 2, expected 1"):
            edit.pick(split.faces(), top, what="top")
        with self.assertRaisesRegex(edit.EditError, "found 0"):
            edit.pick(BLOCK().faces(), lambda f: abs(f.center().Z - 7) < 1e-6, what="top")


class Patches(unittest.TestCase):
    SRC = 'import math\nREL = {\n    "a": dict(depth=0.90, n=3),   # (calc) keep this\n    "b": dict(depth=0.90, n=3),\n}\nL = [1.0, -0.5]\nW = 2 * REL["a"]["depth"]\n' \
          'EDIT = {"REL.a.depth": dict(unit="in", least=0.1, most=1.2, why="wall"), "REL.a.n": dict(unit="count", least=1, most=6), "L.1": dict(unit="in"), "W": dict(unit="in")}\n'

    def setUp(self):
        self.d = tempfile.mkdtemp(); self.p = os.path.join(self.d, "spec.py"); open(self.p, "w").write(self.SRC); self.addCleanup(shutil.rmtree, self.d)
    spec = lambda s: edit._load(s.p)

    def test_there_and_back(self):
        p = edit.make_patch({"REL.a.depth": "20 mm"}, self.spec()); edit.write(p, self.p, self.spec()); s = self.spec()
        self.assertAlmostEqual(s.REL["a"]["depth"], 0.787402); self.assertEqual(s.REL["b"]["depth"], 0.9); self.assertIn("# (calc) keep this", open(self.p).read())
        open(self.p, "a").write("OTHER = 5\n"); edit.write(edit.flip(p), self.p, self.spec())
        self.assertEqual(open(self.p).read(), self.SRC + "OTHER = 5\n")              # undone to the digit, and what came after is still there

    def test_refused(self):
        s = self.spec()
        for path, v, why in (("REL.b.depth", "1", "EDIT table"), ("REL.a.depth", "2", "is in in"), ("REL.a.depth", "__import__('os')", "not a number"), ("REL.a.depth", "nanin", "not a number"), ("REL.a.depth", "3 deg", "is in in")):
            with self.assertRaisesRegex(edit.EditError, why):
                edit.make_patch({path: v}, s)
        with self.assertRaisesRegex(edit.EditError, "not in the SPEC's EDIT table"):
            edit.write(edit.make_patch({"REL.b.depth": "1in"}, s), self.p, s)
        with self.assertRaisesRegex(edit.EditError, "outside 0.1 to 1.2"):
            edit.write(edit.make_patch({"REL.a.depth": "1.3in"}, s), self.p, s)
        with self.assertRaisesRegex(edit.EditError, "not a plain number"):
            edit.write(edit.make_patch({"W": "2in"}, s), self.p, s)
        bad = edit.make_patch({"REL.a.depth": "1in"}, s); bad["set"][0]["to_text"] = "1.0)); import os; ((1"
        self.assertTrue(edit.refuse(bad, s)); bad["set"][0]["to_text"] = "0.7"; self.assertTrue(edit.refuse(bad, s))
        self.assertEqual(open(self.p).read(), self.SRC)

    def test_negative_and_count(self):
        s = self.spec(); edit.write(edit.make_patch({"L.1": "-0.25in", "REL.a.n": "4"}, s), self.p, s); s = self.spec()
        self.assertEqual((s.L[1], s.REL["a"]["n"], type(s.REL["a"]["n"])), (-0.25, 4, int))

    def test_stale_and_a_datum_that_moved(self):
        s = self.spec(); p = edit.make_patch({"REL.a.depth": "1in"}, s); p["rests_on"] = {"L.0": 1.0}
        self.assertEqual(edit.refuse(p, s), [])
        s.REL["a"]["depth"] = 0.8; self.assertIn("somebody changed it", edit.refuse(p, s)[0])
        s = self.spec(); s.L[0] = 1.1; self.assertIn("placed from", edit.refuse(p, s)[0])


class WholePath(unittest.TestCase):
    """the example, in a clean folder with no cache and no history"""
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.mkdtemp(); cls.d = os.path.join(cls.t, "m"); cls.cache = os.path.join(cls.t, "cache")
        shutil.copytree(EX, cls.d, ignore=shutil.ignore_patterns("out*", ".try", "__pycache__", "*.outside")); cls.sec = os.path.join(cls.d, "sec_saddle.py"); cls.spec = os.path.join(cls.d, "spec.py")
        cls.first = run(cls.sec, cwd=cls.t, AIGINEER_CACHE=cls.cache); cls.src = open(cls.spec).read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.t)

    def tearDown(self):
        open(self.spec, "w").write(self.src)

    def tool(self, *a):
        return run("-m", "aigineer.edit", *a, cwd=self.t, AIGINEER_CACHE=self.cache)

    def result(self, stage="preview"):
        return json.load(open(os.path.join(self.d, ".try", "work", "out", "saddle." + stage, "edit.json")))
    whole = lambda s: release.listing(os.path.join(s.d, "out"))

    def test_release_says_what_changed(self):
        self.assertEqual(self.first.returncode, 0, self.first.stdout); c = open(os.path.join(self.d, "out", "saddle", "CHANGE.md")).read()
        self.assertIn("0.0000 added", c); self.assertNotIn("NOT AGREED", c); self.assertTrue(os.path.getsize(os.path.join(self.d, "out", "saddle", "change.png")) > 10000)

    def test_one_depth(self):
        run(self.sec, cwd=self.t, AIGINEER_CACHE=self.cache); was = self.whole(); o = self.tool("try", self.sec, "--set", "RELIEF.left.depth=20mm"); d = self.result()
        self.assertEqual(o.returncode, 0, o.stdout); self.assertFalse(d["release"]); self.assertIn("not checked", str(d["quality"]))
        new = {x.split(":")[0].split(".")[-1] for x in d["rebuilt"]}; self.assertLessEqual({"relief_left", "saddle"}, new); self.assertNotIn("relief_right", new)      # the other cutter loads. The copy reads the old part's file for itself the first time
        self.assertEqual(self.whole(), was); self.assertEqual(open(self.spec).read(), self.src)
        clean = run("-m", "aigineer.edit", "try", self.sec, "--set", "RELIEF.left.depth=20mm", cwd=self.t, AIGINEER_CACHE=os.path.join(self.t, "none"))
        c = self.result(); self.assertEqual(clean.returncode, 0); self.assertEqual(c["reused"], 0); self.assertEqual(c["removed_in3"], d["removed_in3"]); self.assertEqual(c["mass_lb"], d["mass_lb"])

    def test_checked_is_still_not_a_release(self):
        was = self.whole(); o = self.tool("try", self.sec, "--set", "RELIEF.right.depth=1in", "--check"); d = self.result("check")
        self.assertEqual(o.returncode, 0, o.stdout); self.assertEqual((d["stage"], d["release"], d["clearance"]), ("check", False, [])); self.assertNotIn("PREVIEW", d["quality"]); self.assertEqual(self.whole(), was)

    def test_a_value_that_leaves_its_zone(self):
        open(self.spec, "w").write(self.src.replace("0.60, 0.08, 0.75)", "0.20, 0.08, 0.75)"))
        o = self.tool("try", self.sec, "--set", "RELIEF.left.depth=1.2in"); self.assertEqual(o.returncode, 1); self.assertIn("NOT AGREED", o.stdout)

    def test_two_people(self):
        self.assertEqual(self.tool("try", self.sec, "--set", "RELIEF.left.depth=0.8in", "--by", "one").returncode, 0); a = os.path.join(self.t, "a.json"); shutil.copy(os.path.join(self.d, ".try", "patch.json"), a)
        self.assertEqual(self.tool("try", self.sec, "--set", "RELIEF.right.depth=0.7in", "--by", "two").returncode, 0); b = os.path.join(self.t, "b.json"); shutil.copy(os.path.join(self.d, ".try", "patch.json"), b)
        self.assertIn("BASE.y", json.load(open(b))["rests_on"])
        self.assertEqual(self.tool("accept", self.sec, a).returncode, 0); self.assertEqual(self.tool("accept", self.sec, b).returncode, 0)
        self.assertIn("somebody changed it", self.tool("accept", self.sec, a).stdout)
        self.assertEqual(self.tool("undo", self.sec, a).returncode, 0); s = edit._load(self.spec); self.assertEqual((s.RELIEF["left"]["depth"], s.RELIEF["right"]["depth"]), (0.9, 0.7))
        open(self.spec, "w").write(self.src.replace("BASE = dict(x=3.2, y=1.6", "BASE = dict(x=3.2, y=1.5")); o = self.tool("accept", self.sec, b)
        self.assertEqual(o.returncode, 2); self.assertIn("BASE.y, which this was placed from", o.stdout)

    def test_another_accepted_file(self):
        f = os.path.join(self.d, "accepted", "S-01_rev_B.step"); was = open(f, "rb").read(); self.addCleanup(lambda: open(f, "wb").write(was)); open(f, "ab").write(b"\n")
        o = self.tool("try", self.sec, "--set", "RELIEF.left.depth=1in"); self.assertEqual(o.returncode, 2); self.assertIn("not the file this change was written for", o.stdout)

    def test_cache_damage_is_a_rebuild(self):
        self.tool("try", self.sec, "--set", "RELIEF.left.depth=0.95in"); a = self.result()
        for r, _, fs in os.walk(self.cache):
            for f in fs:
                open(os.path.join(r, f), "wb").write(b"damaged")
        o = self.tool("try", self.sec, "--set", "RELIEF.left.depth=0.95in"); self.assertEqual(o.returncode, 0, o.stdout); b = self.result(); self.assertEqual(b["reused"], 0); self.assertEqual(a["removed_in3"], b["removed_in3"])

    def test_a_build_that_stops(self):
        was = self.whole(); s = open(self.sec).read(); self.addCleanup(lambda: open(self.sec, "w").write(s)); open(self.sec, "w").write(s.replace("    return body\n", "    raise RuntimeError('kernel')\n"))
        self.assertEqual(self.tool("try", self.sec, "--set", "RELIEF.left.depth=1in").returncode, 2); self.assertNotEqual(run(self.sec, cwd=self.t, AIGINEER_CACHE=self.cache).returncode, 0); self.assertEqual(self.whole(), was)

    def test_clean_checkout(self):
        to = os.path.join(self.t, "pk"); m = handoff.pack(self.sec, to, zipped=True)
        self.assertTrue(m["complete"], m["builds_from_here"]); self.assertEqual(m["builds_from_here"][:3], "yes"); self.assertEqual(handoff.verify(to), [])
        self.assertNotIn("solid cheeks", open(os.path.join(to, "spec.py")).read()); self.assertIn("LOADS", open(os.path.join(to, "spec.py")).read()); self.assertFalse(os.path.exists(os.path.join(to, "rev_b.py")))
        other = os.path.join(self.t, "elsewhere"); os.makedirs(other); shutil.unpack_archive(to + ".zip", other); w = os.path.join(other, "pk"); src = open(os.path.join(w, "spec.py")).read()
        go = lambda *a: run("-m", "aigineer.edit", *a, cwd=w, AIGINEER_CACHE=os.path.join(self.t, "c"))
        self.assertEqual(go("try", "sec_saddle.py", "patches/example.json").returncode, 0); self.assertEqual(go("accept", "sec_saddle.py", ".try/patch.json").returncode, 0); self.assertEqual(handoff.verify(w), ["spec.py was changed"])
        self.assertEqual(go("undo", "sec_saddle.py", ".try/patch.json").returncode, 0); self.assertEqual(open(os.path.join(w, "spec.py")).read(), src)


class Handoff(unittest.TestCase):
    def test_only_this_sections_numbers(self):
        spec = '"""doc"""\nimport math\nLOADS = dict(a=1)\n# about the pump\nPUMP = dict(x=1)   # inlet side\nBASE = 2.0\nD = BASE * 2\nCHALLENGES = {"x": 1}\nSPEC_REV = "A"\n'
        t, left = handoff.slice_spec(spec, ["import spec as S\nq = S.D\nz = S.CHALLENGES"])
        self.assertEqual(sorted(left), ["CHALLENGES", "PUMP"]); self.assertNotIn("inlet side", t); self.assertNotIn("about the pump", t); ns = {}; exec(t, ns); self.assertEqual((ns["D"], ns["CHALLENGES"]), (4.0, {}))

    def test_a_missing_vendor_file_is_said(self):
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(os.path.join(t, "vendor")); export_step(Box(25.4, 25.4, 25.4), os.path.join(t, "vendor", "motor.step"))
            open(os.path.join(t, "spec.py"), "w").write("V = 'vendor/motor.step'\nSPEC_REV = 'A'\n")
            open(os.path.join(t, "sec_a.py"), "w").write("import os\nfrom aigineer import *\nimport spec as S\nH = os.path.dirname(os.path.abspath(__file__))\nm = Module('a')\n"
                "m.add(Part('C-01', 'Motor', 'FE', 'bought', vendor_step(os.path.join(H, S.V)), src='vendor STEP motor.step'))\nm.export(os.path.join(H, 'out'), previews=False)\n")
            old = os.environ.get("PYTHONPATH"); os.environ["PYTHONPATH"] = LIB
            try:
                m = handoff.pack(os.path.join(t, "sec_a.py"), os.path.join(t, "pk"))
            finally:
                os.environ.pop("PYTHONPATH") if old is None else os.environ.__setitem__("PYTHONPATH", old)
            self.assertFalse(m["complete"]); self.assertEqual(m["needs"][0]["file"], "vendor/motor.step"); self.assertFalse([f for f in m["files"] if f.endswith(".step")]); self.assertIn("still needed", handoff.verify(os.path.join(t, "pk"))[0]); self.assertIn("vendor/motor.step", open(os.path.join(t, "pk", "EDITING.md")).read())


    def test_makers_geometry_in_a_release_and_words_in_the_source(self):
        with tempfile.TemporaryDirectory() as t:
            export_step(Box(25.4, 25.4, 25.4), os.path.join(t, "motor.step"))                  # not even in vendor/
            open(os.path.join(t, "spec.py"), "w").write("V = 'motor.step'   # quoted by Pat at the shop\nSPEC_REV = 'A'\nOPEN = ['ask Pat about the price']\n")
            open(os.path.join(t, "sec_a.py"), "w").write("import os\nfrom aigineer import *\nimport spec as S\nH = os.path.dirname(os.path.abspath(__file__))\nm = Module('a')\n"
                "m.add(Part('C-01', 'Motor', 'FE', 'bought', vendor_step(os.path.join(H, S.V)), src='vendor STEP motor.step'))\nm.add(Part('A-01', 'Plate', 'AL', 'cnc_mill', box(3, 4, 0, 1, 0, 1), role='structure'))\n"
                "m.export(os.path.join(H, 'out'), previews=False)\n")
            self.assertEqual(run(os.path.join(t, "sec_a.py"), cwd=t).returncode, 0); old = os.environ.get("PYTHONPATH"); os.environ["PYTHONPATH"] = LIB; to = os.path.join(t, "pk")
            try:
                m = handoff.pack(os.path.join(t, "sec_a.py"), to)
            finally:
                os.environ.pop("PYTHONPATH") if old is None else os.environ.__setitem__("PYTHONPATH", old)
            self.assertEqual([f for f in m["files"] if f.endswith(".step")], ["step/parts/A-01_Plate_AL.step"]); self.assertIn("a_full.step", m["left_out"]["released_files"])
            w = open(to + ".review.md").read(); self.assertIn("quoted by Pat", w); self.assertNotIn("ask Pat", w); self.assertNotIn("review", " ".join(m["files"]))
            open(os.path.join(to, "extra.txt"), "w").write("x"); self.assertIn("extra.txt wasn't in the package", handoff.verify(to))


class Shared(unittest.TestCase):
    """one number that shapes two parts, and one that shapes one of them"""
    def test_which_ones(self):
        with tempfile.TemporaryDirectory() as t:
            open(os.path.join(t, "spec.py"), "w").write("T = 0.5\nBORE = {'left': 0.3, 'right': 0.3}\nEDIT = {'T': dict(unit='in', least=0.2, most=1), 'BORE.left': dict(unit='in', least=0.1, most=0.5)}\n")
            open(os.path.join(t, "sec_a.py"), "w").write("import os\nfrom aigineer import *\nfrom aigineer.edit import feature\nimport spec\nS = track(spec)\n@feature('arm', does='body')\ndef arm(k):\n    x = {'left': -2, 'right': 2}[k]\n"
                "    return box(x - 1, x + 1, -1, 1, 0, S.T) - cyl(x, 0, S.BORE[k] / 2, -1, 2)\nm = Module('a')\nfor pn, k in (('B-01', 'left'), ('B-02', 'right')):\n    m.add(Part(pn, 'Arm ' + k, 'AL', 'cnc_mill', arm(k), role='structure'))\nm.export(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'), previews=False)\n")
            go = lambda *a: run("-m", "aigineer.edit", "try", os.path.join(t, "sec_a.py"), *a, cwd=t); moved = lambda: json.load(open(os.path.join(t, ".try", "work", "out", "a.preview", "edit.json")))["moved_parts"]
            self.assertEqual(run(os.path.join(t, "sec_a.py"), cwd=t).returncode, 0)
            o = go("--set", "T=0.6in"); self.assertEqual(o.returncode, 2, o.stdout); self.assertIn("B-01, B-02", o.stdout)
            self.assertEqual(go("--set", "T=0.6in", "--all").returncode, 0); self.assertEqual(moved(), ["B-01", "B-02"])
            o = go("--set", "BORE.left=0.35in"); self.assertEqual((o.returncode, moved()), (0, ["B-01"]), o.stdout)
            dep = open(os.path.join(t, "out", "a", "DEPENDS.md")).read(); self.assertIn("BORE.left: B-01\n", dep); self.assertIn("BORE.right: B-02\n", dep); self.assertIn("T: B-01, B-02", dep)

    def test_a_part_the_notes_miss(self):
        """T: B-01 from the cache, B-02 drawn outside it. U: B-01, and B-03 by way of a value worked out in the section. A and C: one part each"""
        with tempfile.TemporaryDirectory() as t:
            spec, sec, out = (os.path.join(t, x) for x in ("spec.py", "sec_a.py", "out")); src = "T = 0.5\nU = 2.0\nA = 0.3\nC = 0.3\nEDIT = {k: dict(unit='in', least=0.1, most=3) for k in 'TUAC'}\n"; open(spec, "w").write(src)
            open(sec, "w").write("import os\nfrom aigineer import *\nfrom aigineer.edit import feature\nimport spec\nS = track(spec)\nW = S.U / 2\n@feature('one')\ndef one():\n    return box(0, S.U, 0, 2, 0, S.T) - cyl(1, 1, S.A / 2, -1, 4)\n"
                "@feature('three')\ndef three():\n    return box(20, 22, 0, 2, 0, W) - cyl(21, 1, S.C / 2, -1, 4)\nm = Module('a')\nfor pn, x in (('B-01', one()), ('B-02', box(10, 12, 0, 2, 0, S.T)), ('B-03', three())):\n"
                "    m.add(Part(pn, 'Plate', 'AL', 'cnc_mill', x, role='structure'))\nm.export(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'), previews=False)\n")
            go = lambda do, *a: run("-m", "aigineer.edit", do, sec, *a, cwd=t); self.assertEqual(run(sec, cwd=t).returncode, 0); was = release.listing(out)
            for do in ("try", "release"):
                for k, v, other in (("T", "0.6in", "B-02"), ("U", "2.2in", "B-03")):
                    o = go(do, "--set", f"{k}={v}"); self.assertEqual(o.returncode, 2, o.stdout); self.assertIn(f"{k} shapes B-01, and {other} moved as well: say --all", o.stdout)
                    self.assertEqual((open(spec).read(), release.listing(out)), (src, was))
            self.assertEqual(go("try", "--set", "T=0.6in", "--all").returncode, 0)
            open(spec, "w").write(src.replace("C = 0.3", "C = 0.4"))                   # somebody else's change to B-03, accepted and not released: it isn't this edit's doing
            o = go("try", "--set", "A=0.35in"); self.assertEqual(o.returncode, 0, o.stdout); o = go("try", "--set", "T=0.6in"); self.assertEqual(o.returncode, 2); self.assertIn("B-02 moved as well", o.stdout)
            open(spec, "w").write(src); o = go("release", "--set", "A=0.35in"); self.assertEqual(o.returncode, 0, o.stdout); self.assertIn("A = 0.35", open(spec).read())
            o = go("release", "--set", "T=0.6in", "--all"); self.assertEqual(o.returncode, 0, o.stdout); self.assertIn("B-02: ", o.stdout)

    def test_reach(self):
        r = edit.reach; self.assertEqual(r([["A"]], ["A", "B", "C"], ["B"], True), (["A"], ["B", "C"])); self.assertEqual(r([["A"]], ["A", "B", "C"], ["B"], False), (["A"], ["B"]))
        self.assertEqual(r([["A"]], None, ["B"], False), (["A"], [])); self.assertEqual(r([[]], ["B", "C"], [], False), ([], ["B", "C"])); self.assertEqual(r([["A"], None], ["A", "C"], [], False), (["A"], ["C"]))


class SinceTheLastRelease(unittest.TestCase):
    """every export says what differs from the one before it, with nothing asked for and nothing written down first"""
    def test_said_and_only_when_it_differs(self):
        import contextlib, io
        def go(t, *shapes):
            m = A.Module("s"); [m.add(A.Part(f"Y-0{i}", "Pad", "AL", "cnc_mill", x, role="structure")) for i, x in enumerate(shapes)]; o = io.StringIO()
            with contextlib.redirect_stdout(o):
                m.export(t, previews=False)
            return o.getvalue()
        far = lambda: box(10, 11, 0, 1, 0, 1)
        with tempfile.TemporaryDirectory() as t:
            self.assertIn("there is none here", go(t, BLOCK(), far())); self.assertIn("no part differs", go(t, BLOCK(), far()))
            o = go(t, BLOCK() - box(1, 2, 0, 1, 0.5, 1.1), far()); self.assertIn("Y-00: 0.5 in^3 taken, 0 added", o); self.assertIn("x 1.000 to 2.000", o); self.assertNotIn("Y-01", o)
            c = open(os.path.join(t, "s", "CHANGE.md")).read(); self.assertIn("0.5 in^3 taken", c); self.assertTrue(os.path.isfile(os.path.join(t, "s", "change.png")))
            o = go(t, BLOCK() - box(1, 2, 0, 1, 0.5, 1.1)); self.assertIn("Y-01: gone since", o); self.assertNotIn("Y-00", o); self.assertEqual(release.verify(os.path.join(t, "s")), [])


class OneCommand(unittest.TestCase):
    """a changed number and its release in one step, and the operations that aren't one"""
    SEC = """import os
from aigineer import *
from aigineer.edit import feature
import spec
S = track(spec)
@feature('plate', does='body')
def plate():
    s = box(0, S.L, 0, 2, 0, S.T)
    return s.fillet(S.R, s.edges().filter_by(Axis.Z)).solids()[0] if S.R else s
@feature('hole', does='cut', datum='left end')
def hole():
    return cyl(S.HOLE['x'], 1, S.HOLE['d'] / 2, -1, 5)
@feature('slot', does='cut')
def slot():
    return box(2.5, 3, 0.5, 1.5, -1, 5) if S.SLOT['on'] else box(90, 91, 0, 1, 0, 1)
@feature('lid', does='body')
def lid():
    return box(0, S.L, 0, 2, 5, 5 + S.LID)
m = Module('a')
m.add(Part('B-01', 'Plate', S.MAT, S.HOW, (plate() - hole() - slot()).solids()[0] if S.RAW else done(plate(), hole(), slot()), role='structure', sf=3.0))
m.add(Part('B-02', 'Lid', 'AL', 'cnc_mill', lid(), role='structure'))
m.export(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'), previews=False)
"""
    SPEC = "L = 4.0\nT = 0.50\nLID = 0.25\nR = 0.25\nHOLE = dict(x=1.0, d=0.25)\nSLOT = dict(on=1)\nMAT = 'AL'\nHOW = 'cnc_mill'\nRAW = False\n"

    def setUp(self):
        self.t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.t); self.sec, self.sp = os.path.join(self.t, "sec_a.py"), os.path.join(self.t, "spec.py")
        open(self.sec, "w").write(self.SEC.replace("m = Module('a')", "@feature('done', does='finish')\ndef done(b, *c):\n    for x in c:\n        b = b - x\n    return b.solids()[0]\nm = Module('a')").replace("import os\n", "import os\nfrom build123d import Axis\n", 1)); open(self.sp, "w").write(self.SPEC)
        o = run(self.sec, cwd=self.t); self.assertEqual(o.returncode, 0, o.stdout)
    go = lambda s, *a: run("-m", "aigineer.edit", *a, cwd=s.t)
    man = lambda s: json.load(open(os.path.join(s.t, "out", "a", "manifest.json")))

    def test_move_a_hole_and_put_it_back(self):
        was = self.man(); o = self.go("release", self.sec, "--set", "HOLE.x+=10mm"); self.assertEqual(o.returncode, 0, o.stdout); self.assertIn("read by hole", o.stdout); self.assertIn("still written as 3.0", o.stdout); self.assertIn("no limits", o.stdout)
        now = self.man(); a, b = (next(v["sha1"] for k, v in x["parts"].items() if k.startswith("B-01")) for x in (was, now)); self.assertNotEqual(a, b); self.assertEqual(edit._load(self.sp).HOLE["x"], 1.393701)
        self.assertEqual(self.go("undo", self.sec, os.path.join(self.t, ".try", "patch.json")).returncode, 0); self.assertEqual(open(self.sp).read(), self.SPEC)
        self.assertEqual(run(self.sec, cwd=self.t).returncode, 0); self.assertEqual({k: v["sha1"] for k, v in self.man()["parts"].items()}, {k: v["sha1"] for k, v in was["parts"].items()})

    def test_words_after_the_change_keep_its_record(self):
        self.assertEqual(self.go("release", self.sec, "--set", "HOLE.x=1.5in").returncode, 0); c = os.path.join(self.t, "out", "a", "CHANGE.md"); was = open(c).read(); self.assertIn("in^3 taken", was)
        open(self.sec, "a").write("# the hole still clears the edge by 2 d\n"); o = run(self.sec, cwd=self.t); self.assertIn("no part differs", o.stdout); self.assertEqual(open(c).read(), was)

    def test_a_note_with_the_change_is_the_reason(self):
        s = open(self.sec).read(); open(self.sec, "w").write(s.replace("role='structure', sf=3.0", "role='structure', sf=3.0, note='hand calc at x = 1.5: still 3.0'", 1))
        o = self.go("release", self.sec, "--set", "HOLE.x=1.5in"); self.assertEqual(o.returncode, 0, o.stdout); self.assertNotIn("EVIDENCE", o.stdout)

    def test_a_fillet_that_fails_and_one_that_works(self):
        was = release.listing(os.path.join(self.t, "out")); o = self.go("release", self.sec, "--set", "R=3in"); self.assertEqual(o.returncode, 2, o.stdout); self.assertIn("the build stopped", o.stdout); self.assertEqual(open(self.sp).read(), self.SPEC); self.assertEqual(release.listing(os.path.join(self.t, "out")), was)
        self.assertEqual(self.go("release", self.sec, "--set", "R=0.3in").returncode, 0); self.assertEqual(edit._load(self.sp).R, 0.3)

    def test_a_shared_number_and_a_switch(self):
        was = self.man(); o = self.go("release", self.sec, "--set", "L=4.5in"); self.assertEqual(o.returncode, 2); self.assertIn("B-01, B-02", o.stdout); self.assertEqual(open(self.sp).read(), self.SPEC); self.assertEqual(self.man(), was)
        self.assertEqual(self.go("release", self.sec, "--set", "L=4.5in", "--all").returncode, 0); self.assertEqual(self.go("undo", self.sec, os.path.join(self.t, ".try", "patch.json")).returncode, 0)
        self.assertEqual(self.go("release", self.sec, "--set", "SLOT.on=0count").returncode, 0); self.assertEqual(self.go("release", self.sec, "--set", "SLOT.on=1count").returncode, 0)
        self.assertEqual(next(v["sha1"] for k, v in self.man()["parts"].items() if k.startswith("B-01")), next(v["sha1"] for k, v in was["parts"].items() if k.startswith("B-01")))

    def test_the_copy_is_what_is_built(self):
        """started from the project's own folder, where Python would find the old spec.py first"""
        o = self.go("try", self.sec, "--set", "T=0.75in"); self.assertEqual(o.returncode, 0, o.stdout); d = json.load(open(os.path.join(self.t, ".try", "work", "out", "a.preview", "edit.json")))
        self.assertEqual(d["features"]["plate"]["reads"]["T"], 0.75); self.assertEqual(d["moved_parts"], ["B-01"])

    def test_a_material_is_not_a_number(self):
        for p, v in (("MAT", "1in"), ("HOW", "2count")):
            o = self.go("release", self.sec, "--set", f"{p}={v}"); self.assertEqual(o.returncode, 2); self.assertIn("not a number", o.stdout)
        self.assertIn("say its unit", self.go("release", self.sec, "--set", "T=1").stdout); self.assertEqual(open(self.sp).read(), self.SPEC)
        open(self.sp, "w").write(self.SPEC.replace("MAT = 'AL'", "MAT = 'FE'")); o = run(self.sec, cwd=self.t); self.assertIn("made differently (mat AL -> FE)", o.stdout); self.assertNotIn("in^3 taken", o.stdout)

    def test_the_map_is_the_release_s_until_a_file_changes(self):
        a = self.go("map", self.sec); self.assertIn("HOLE.x = 1.0", a.stdout); self.assertFalse(os.path.exists(os.path.join(self.t, ".try", "work")))
        open(self.sp, "a").write("# later\n"); b = self.go("map", self.sec); self.assertEqual(a.stdout, b.stdout); self.assertTrue(os.path.exists(os.path.join(self.t, ".try", "work")))

    def test_somebody_else_s_patch_still_needs_the_table(self):
        p = os.path.join(self.t, "theirs.json"); json.dump(dict(set=[dict(at="HOLE.x", was=1.0, to=2.0, unit="in")], rests_on={}), open(p, "w"))
        o = self.go("release", self.sec, p); self.assertEqual(o.returncode, 2); self.assertIn("EDIT table", o.stdout); self.assertEqual(open(self.sp).read(), self.SPEC)


class NotAllCompared(unittest.TestCase):
    """the look at the last release has limits, says what it left out, and never stands in for a contract"""
    def test_nine_parts(self):
        with tempfile.TemporaryDirectory() as t:
            def mod(n, h):
                m = A.Module("s"); [m.add(A.Part(f"Y-{i:02d}", "Pad", "AL", "cnc_mill", box(3 * i, 3 * i + 1, 0, 1, 0, h), role="structure")) for i in range(n)]; return m
            self.assertIsNone(edit.since(mod(1, 1), os.path.join(t, "s"))); mod(9, 1).export(t, previews=False); f = os.path.join(t, "s")
            for n, left in ((8, 0), (9, 1)):
                d = edit.since(mod(n, 2), f); self.assertEqual(sum(isinstance(v, str) and "NOT COMPARED" in v for v in d.values()), left); self.assertEqual("NOT ALL COMPARED" in edit.since_text(d), bool(left))
            open(os.path.join(f, "manifest.json"), "w").write("{"); self.assertIn("can't be read", edit.since_text(edit.since(mod(1, 1), f)))

    def test_five_hundred_and_one_faces(self):
        with tempfile.TemporaryDirectory() as t:
            m = A.Module("s"); m.add(A.Part("Y-01", "Pad", "AL", "cnc_mill", BLOCK(), role="structure")); m.export(t, previews=False); f = os.path.join(t, "s"); m = A.Module("s")
            m.add(A.Part("Y-01", "Pad", "AL", "cnc_mill", BLOCK() - box(1, 2, 1, 3, 0.5, 2), role="structure")); n = len(m.parts[0].shape.faces())
            self.assertNotIsInstance(edit.since(m, f, faces=n)["Y-01"], str); self.assertIn("NOT COMPARED", edit.since(m, f, faces=n - 1)["Y-01"])
            old = open(os.path.join(f, "parts", "Y-01_Pad_AL.step"), "rb").read(); d = edit.since(m, f, faces=n - 1, keep=f + ".before")["Y-01"]; self.assertIn(f + ".before", d); self.assertEqual(open(os.path.join(f + ".before", "Y-01_Pad_AL.step"), "rb").read(), old)
            m.change(dict(part="Y-01", asked="x", by="y", base=dict(file="a.step", sha256=""), opens={}), t); m.change_asked["base"] = BLOCK()
            with patch.object(edit.since, "__defaults__", (0, 0, None)):                              # no size limit reaches the contract
                self.assertTrue(m.change_result()["problems"])

    def test_what_was_not_compared_is_never_called_the_same(self):
        with tempfile.TemporaryDirectory() as t:
            m = lambda s: (lambda x: (x.add(A.Part("Y-01", "Pad", "AL", "cnc_mill", s, role="structure")), x)[1])(A.Module("s")); m(BLOCK()).export(t, previews=False); f = os.path.join(t, "s"); new = BLOCK() - box(1, 2, 1, 3, 0.5, 2)
            said = lambda **k: edit.since_text(edit.since(m(new), f, **k)); self.assertIn("the rest is the same solid", said()); self.assertNotIn("NOT ALL COMPARED", said())
            whole = edit.compare
            def poor(why, none=False):
                def go(*a, **k):
                    r = whole(*a, **k); return dict(r, problems=r["problems"] + [why], **(dict(removed=None, added=None, cut=[], add=[]) if none else {}))
                return go
            for name, how in (("too big", dict(faces=1)), ("too many", dict(most=0))):
                x = said(**how); self.assertIn("CHANGED, NOT COMPARED", x, name)
                self.assertIn("NOT ALL COMPARED", x); self.assertIn("Nothing here shows that the rest", x); self.assertNotIn("same solid", x)
            for why, none in (("the two solids can't be compared: what was taken and what was added don't make up the difference", False), ("INCOMPLETE: which of the old skin is gone couldn't be worked out", False), ("the two solids can't be compared (RuntimeError)", True)):
                with patch.object(edit, "compare", side_effect=poor(why, none)):
                    x = said(); self.assertIn("INCOMPLETE", x); self.assertIn("NOT ALL COMPARED", x); self.assertNotIn("same solid", x)
            step = os.path.join(f, "parts", "Y-01_Pad_AL.step"); os.rename(step, step + ".gone"); x = said(); self.assertIn("NOT COMPARED: the released STEP isn't there", x); self.assertIn("NOT ALL COMPARED", x)
            with patch.object(edit, "compare", side_effect=lambda a, b, *k: dict(whole(a, a), problems=["the two solids can't be compared: x"])):      # nothing found is not nothing there
                os.rename(step + ".gone", step); x = said(); self.assertIn("INCOMPLETE", x); self.assertNotIn("no part differs", x)

    def test_two_files(self):
        with tempfile.TemporaryDirectory() as t:
            a, b = os.path.join(t, "a.step"), os.path.join(t, "b.step"); export_step(BLOCK(), a, unit=Unit.IN); export_step(BLOCK() - box(1, 2, 1, 3, 0.5, 2), b, unit=Unit.IN)
            o = run("-m", "aigineer.edit", "compare", a, b); self.assertEqual(o.returncode, 0, o.stdout); self.assertIn("0.5000 in^3 taken", o.stdout); self.assertIn("the same solid", run("-m", "aigineer.edit", "compare", a, a).stdout)


class OutsideEdit(unittest.TestCase):
    def test_kept_and_said(self):
        with tempfile.TemporaryDirectory() as t:
            m = A.Module("s"); m.add(A.Part("Y-01", "Pad", "FE", "bought", Box(1, 1, 1), src="catalog example")); m.export(t, previews=False); self.assertEqual(release.outside_edits(os.path.join(t, "s")), [])
            f = next(os.path.join(t, "s", "parts", x) for x in os.listdir(os.path.join(t, "s", "parts"))); export_step(Box(1, 1, 1.1), f, unit=Unit.IN); theirs = open(f, "rb").read()
            m.export(t, previews=False); kept = os.listdir(os.path.join(t, "s.outside")); self.assertEqual(len(kept), 1); self.assertEqual(open(os.path.join(t, "s.outside", kept[0]), "rb").read(), theirs); self.assertIn("OUTSIDE EDITS", m.review); self.assertNotEqual(open(f, "rb").read(), theirs)


if __name__ == "__main__":
    unittest.main(verbosity=1, warnings="ignore")
