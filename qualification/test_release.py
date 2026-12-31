"""What a release may not get past: bodies that differ, names that collide, a blank that isn't there, a job that wrote nothing.
python3 qualification/test_release.py      Shapes and names are made up."""
import json, math, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.environ.get("AIGINEER_LIB", os.path.join(HERE, "..", "skills", "ai-gineer", "lib")), HERE]
os.environ["PYTHONPATH"] = os.pathsep.join(sys.path[:2] + [os.environ.get("PYTHONPATH", "")])
from build123d import (Box, BuildLine, BuildPart, BuildSketch, Compound, Face, Line, Plane, Pos, Rot, Side, TangentArc, ThreePointArc, Unit, Wire,
                       export_step, extrude, import_step, make_face, offset)
import aigineer as A
import aigineer.parts as P
from aigineer import job, release, sheetflat, specview
from aigineer.weigh_up import Way, better_all_round, pick
from test_audit import _angle

EXPORT = """import aigineer as A, json, os
from build123d import Box
m = A.Module('sample'); m.add(A.Part('Y-01', 'Pad', 'FE', 'bought', Box(1, 1, 1), src='catalog example')); m.export('out', previews=False)
"""
RESULT = "dict(mass=dict(mass_lb=1, parts=[{}]), problems=[], quality={}, review={})"


def bought(pn, name, shape, **kw):
    return A.Part(pn, name, "FE", "bought", shape, src="catalog example", **kw)


def pair():
    return Compound(children=[Box(1, 1, 1), Pos(4, 0, 0) * Box(1, 1, 1)])


def joggle():
    """two bends that run into each other: bendable, but not a shape that unfolds"""
    with BuildPart() as b:
        with BuildSketch(Plane.XZ):
            with BuildLine() as l:
                a = Line((0, 0), (1, 0)); c = TangentArc(a @ 1, (1.2, .2), tangent=a % 1); d = TangentArc(c @ 1, (1.4, .4), tangent=c % 1)
                Line(d @ 1, (2.4, .4))
            make_face(offset(l.line, amount=.06, side=Side.LEFT, closed=True).edges())
        extrude(amount=1)
    return b.part.solids()[0]


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.addCleanup(os.chdir, os.getcwd()); os.chdir(d.name)
        env = patch.dict(os.environ, AIGINEER_CACHE=str(Path.cwd() / "cache"), AIGINEER_WORKERS="1"); env.start(); self.addCleanup(env.stop)


class Releases(Base):
    def test_package_sees_every_body(self):
        m = A.Module("m"); p = m.add(bought("U-01", "Pair", pair(), group="moves")); p.simple = p.shape
        m.add(bought("U-02", "Block", Pos(4.2, 0, 0) * Box(1, 1, 1), group="fixed"))
        self.assertTrue(m.check(mode="full")); self.assertTrue(m.package_check().get("CLEARANCE"))

    def test_simple_keeps_every_body(self):
        m = A.Module("m"); m.add(bought("U-01", "Pair", pair()))
        root = Path(m.export("out", simple=True, previews=False)[0])
        self.assertEqual(release.verify(root), [])
        for k in ("full", "simple"):
            self.assertEqual(len(import_step(root / f"m_{k}.step").solids()), 2)

    def _broken(self, tail, write):
        orig = P.export_step

        def f(s, path, **kw):
            return write(path) if str(path).endswith(tail) else orig(s, path, **kw)
        return patch.object(P, "export_step", f)

    def test_simple_is_read_back(self):
        for write in (lambda p: Path(p).write_bytes(b"bad"), lambda p: export_step(Box(1, 1, 1), p, unit=Unit.IN)):
            m = A.Module("m"); m.add(bought("U-01", "Pair", pair()))
            with self._broken("_simple.step", write), self.assertRaises(release.ReleaseError):
                m.export("out", simple=True, previews=False)
            self.assertFalse(Path("out/m").exists())

    def test_same_corners_other_curve(self):
        w = Wire([Line((0, 0), (2, 0)), Line((2, 0), (2, 1)), ThreePointArc((2, 1), (1, 1.3), (0, 1)), Line((0, 1), (0, 0))])
        a = extrude(Face(w), amount=.2); b = Pos(2, 1, 0) * Rot(0, 0, 180) * a
        export_step(b, "swap.step", unit=Unit.IN)
        self.assertFalse(release.read_back("swap.step", [b])); self.assertTrue(release.read_back("swap.step", [a]))

    def test_blank_that_fails_to_write(self):
        m = A.Module("m"); m.add(A.Part("U-03", "Angle", "AL", "sheet_metal", _angle(), grade="5052-H32", role="structure", note="governor: stiffness"))
        with patch.object(sheetflat, "flat_dxf", side_effect=OSError("disk")), self.assertRaises(release.ReleaseError):
            m.export("out", previews=False)

    def test_blank_that_cannot_exist(self):
        """a finding about the design, not a reason to leave the person with no release"""
        m = A.Module("m"); m.add(A.Part("U-04", "Joggle", "AL", "sheet_metal", joggle(), grade="5052-H32", role="closeout"))
        root = Path(m.export("out", previews=False)[0])
        self.assertTrue([x for x in json.loads((root / "check.json").read_text())["quality"]["U-04"] if "FLAT" in x])
        self.assertEqual(release.verify(root), [])

    def test_names_that_collide(self):
        for a, b in ((("A", "B C"), ("A B", "C")), (("A#1", "piece"), ("Ano1", "piece"))):
            m = A.Module("m")
            for i, (pn, name) in enumerate((a, b)):
                m.add(bought(pn, name, Pos(6 * i, 0, 0) * Box(1, 1, 1)))
            with self.assertRaisesRegex(release.ReleaseError, "identity collision"):
                m.export("out", previews=False)
            self.assertFalse(Path("out/m").exists())


class Kept(Base):
    """what a project keeps in its release folder itself: a note, or a link to one"""
    def setUp(self):
        super().setUp(); self.root = Path("out/m"); self.go(1); (self.root / "note.txt").write_text("ours")

    def go(self, w):
        m = A.Module("m"); m.add(bought("U-01", "Block", Box(w, 1, 1))); m.export("out", previews=False)

    def width(self):
        return import_step(str(next((self.root / "parts").glob("*.step")))).bounding_box().size.X / 25.4

    def test_link_goes_along_as_a_link(self):
        """also when what it points at is gone: that used to stop the export after the new files were in place, and every export after it"""
        os.mkdir("shop"); os.symlink("/nowhere/shop.pdf", self.root / "gone.pdf"); os.symlink(os.path.abspath("shop"), self.root / "shop")
        for w in (2, 3):
            self.go(w); self.assertAlmostEqual(self.width(), w, 4); self.assertEqual(os.readlink(self.root / "gone.pdf"), "/nowhere/shop.pdf"); self.assertTrue((self.root / "shop").is_symlink())
        self.assertEqual(release.verify(self.root), []); self.assertEqual((self.root / "note.txt").read_text(), "ours"); self.assertFalse(Path("out/.m.prior").exists())

    def test_project_stuck_by_an_older_version(self):
        os.symlink("/nowhere/shop.pdf", self.root / "gone.pdf"); os.rename(self.root, "out/.m.prior"); os.mkdir(self.root)
        self.go(2); self.assertFalse(Path("out/.m.prior").exists()); self.assertAlmostEqual(self.width(), 2, 4); self.assertTrue((self.root / "gone.pdf").is_symlink())

    def test_file_that_cannot_be_carried_over(self):
        """nothing has moved yet: the last release is still the one in place"""
        copy = release.shutil.copy2
        def no(a, b, **k):
            if str(a).endswith("note.txt"):
                raise PermissionError(13, "Permission denied", str(a))
            return copy(a, b, **k)
        with patch.object(release.shutil, "copy2", no), self.assertRaises(PermissionError):
            self.go(2)
        self.assertAlmostEqual(self.width(), 1, 4); self.assertEqual(release.verify(self.root), []); self.assertFalse(Path("out/.m.prior").exists()); self.go(2); self.assertAlmostEqual(self.width(), 2, 4)


class Mass(Base):
    def _m(self, cap):
        m = A.Module("m"); m.add(bought("U-01", "Pair", pair())); w = m.mass_report()["mass_lb"]
        m.mass_budget(cap(sum(p.shape.volume for p in m.parts) * A.MATERIALS["FE"][1]), "test"); return m, w

    def test_over_is_over(self):
        for f in (1.01, 1.001):
            m, _ = self._m(lambda w: w / f)
            self.assertIn("MASS", m.package_check()); self.assertIn("MASS", m.quality())

    def test_on_the_cap_passes(self):
        for f in (1.0, 1 - 1e-12):
            m, _ = self._m(lambda w: w * f)
            self.assertNotIn("MASS", m.package_check()); self.assertNotIn("MASS", m.quality())


class Jobs(Base):
    def run_(self, code, name="export", **kw):
        return job.run([sys.executable, "-c", code], name=name, **kw)

    def test_nothing_written(self):
        for n in ("export", "export-left", "export_all"):
            self.assertEqual(self.run_("pass", n)[0], 2)
        self.assertEqual(self.run_("pass", expect=["out/wrong/check.json"])[0], 2)

    def test_old_or_empty_result(self):
        Path("check.json").write_text(json.dumps(eval(RESULT))); self.assertEqual(self.run_("pass")[0], 2)
        self.assertEqual(self.run_("open('check.json', 'w').write('{}')")[0], 2)

    def test_own_result(self):
        rc, msg = self.run_(EXPORT, expect=["out/sample/check.json"])
        self.assertIn(rc, (0, 1), msg); self.assertIn("full results:", msg)

    def test_neighbour_writes_too(self):
        """another build's result under the same folder is named and not counted, and doesn't spoil this one"""
        rc, msg = self.run_(EXPORT + f"os.makedirs('other/out/z'); json.dump({RESULT}, open('other/out/z/check.json', 'w'))\n")
        self.assertIn(rc, (0, 1), msg); self.assertIn("not counted", msg)

    def test_other_jobs_need_no_result(self):
        self.assertEqual(self.run_("print('hi')", "round")[0], 0)

    def test_summary_is_short(self):
        rc, msg = self.run_("import os, json\nd = dict(mass=dict(mass_lb=1, parts=[{}]), problems=[], quality={str(i): ['bad'] for i in range(500)}, "
                            "review={}, job_id=os.getenv('AIGINEER_RESULT_ID'))\njson.dump(d, open('check.json', 'w'))", "bench")
        self.assertEqual(rc, 1, msg); self.assertLessEqual(len(msg.splitlines()), 40)


class Views(Base):
    def test_same_length_same_time(self):
        import py_compile
        os.mkdir("parts"); Path("parts/x.json").write_text(json.dumps(dict(fn="fork.make", deps={})))

        def save(v):
            Path("spec.py").write_text("LIMITS = {'max_mass': %d}\n" % v); os.utime("spec.py", (1.7e9, 1.7e9))
        save(7); py_compile.compile("spec.py", doraise=True, invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP); save(6)
        self.assertIn("'max_mass': 6", specview.view("spec.py", ["fork"], cache=".")[0])


class Choosing(unittest.TestCase):
    SENSE = {"mass": "low", "service": "low"}

    def ways(self, **kw):
        return [Way("block", {}, dict(mass=9, service=kw.get("service", 2))), Way("web", {}, dict(mass=6, service=2))]

    def test_beaten_way_is_not_chosen(self):
        out = pick(self.ways(), {}, lambda w: 0, set(), sense=self.SENSE)
        self.assertEqual(out["beaten"], {"block": "web"}); self.assertEqual(out["chosen"], "web")

    def test_trade_stays_open(self):
        self.assertEqual(pick(self.ways(service=1), {}, lambda w: -w.figures["service"], set(), sense=self.SENSE)["chosen"], "block")

    def test_score_must_be_a_number(self):
        for bad in (math.nan, math.inf):
            with self.assertRaises(ValueError):
                pick(self.ways(), {}, lambda w: bad, set())

    def test_rounding_is_no_difference(self):
        a, b = Way("a", {}, dict(mass=0.1 + 0.2)), Way("b", {}, dict(mass=0.3))
        self.assertFalse(better_all_round(b, a, {"mass": "low"})); self.assertFalse(better_all_round(a, b, {"mass": "low"}))


class VendorPlacement(unittest.TestCase):
    """a body in a vendor file sits where the file says, in inches, whether its position is in its geometry or in its placement"""
    def test_where_the_file_has_it(self):
        with tempfile.TemporaryDirectory() as t:
            mm = 25.4; turned = Pos(3 * mm, 1 * mm, 0) * Rot(0, 0, 90) * Box(2 * mm, 1 * mm, 1 * mm); f = os.path.join(t, "v.step")
            export_step(turned, f); b = A.vendor_step(f).bounding_box()
            for got, want in zip((b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z), (2.5, 3.5, 0, 2, -.5, .5)):
                self.assertAlmostEqual(got, want, 5)
            g = os.path.join(t, "two.step"); export_step(Compound(children=[Box(mm, mm, mm), Pos(5 * mm, 0, 0) * Rot(0, 90, 0) * Box(mm, mm, 2 * mm)]), g); s = A.vendor_step(g, x=1)
            self.assertEqual([round(x.center().X, 4) for x in s.solids()], [1, 6]); self.assertAlmostEqual(s.volume, 3, 5)


if __name__ == "__main__":
    unittest.main(verbosity=2, warnings="ignore")
