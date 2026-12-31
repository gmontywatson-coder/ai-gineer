"""Things the gate once missed, failed for no reason or left out. Each has a good part next to a bad one. python3 qualification/test_faults.py

The answers are worked out here or are plain from the shape: which corner a cutter can make, whether two gears' teeth share space."""
import gc, glob, math, os, sys, tempfile, unittest, weakref
from unittest.mock import patch
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("AIGINEER_LIB", os.path.join(HERE, "..", "skills", "ai-gineer", "lib")))
os.environ.setdefault("AIGINEER_WORKERS", "1")
os.environ.setdefault("MPLBACKEND", "Agg")
from build123d import Axis, Box, Cylinder, Plane, Polyline, Pos, Rot, Vector, extrude, fillet, make_face
from aigineer import Module, Part, cyl, mesh, mesh_phase, spur_gear, track
from aigineer import buildcache, dfm, edit, gearcheck, parts, toolfit
from aigineer.drawing import drawing

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
HT = "4140 HT 28-32 HRC"


def pair(turn=0.0, declared=True, detail=True, names=("Pinion 20T", "Gear 44T"), groups=("in", "out")):
    """Two 20 DP gears at their center distance; turn (deg) puts the second one's teeth out of step."""
    c = 32 / 20 + 0.003; ph = mesh_phase(20, 0.0, (0, 0), (c, 0), 44)
    m = Module("pair")
    for pn, N, x, p, nm, g in (("G-1", 20, 0.0, 0.0, names[0], groups[0]), ("G-2", 44, c, ph + turn, names[1], groups[1])):
        real = (lambda N=N, x=x, p=p: spur_gear(x, 0, N, 20, 0, 0.25, thin=0.002, phase_deg=p))
        disk = cyl(x, 0, (N + 2) / 40, 0, 0.25)
        m.add(Part(pn, nm, "FE", "wire_edm", disk if detail else real(), group=g, detail=real if detail else None, drive="integral",
                   allow=() if declared else ("G-1", "G-2")))
    if declared:
        m.mesh(mesh("pair", 20, 44, 20, ((0, 0, 0), (c, 0, 0)), 10.0, HT, z1=(0, 0.25), z2=(0, 0.25), extra=0.003), ("G-1", "G-2"))
    return m


class GearTeeth(unittest.TestCase):
    def test_teeth_in_step_pass(self):
        m = pair(); m.realize()
        self.assertEqual(m.check(), [])
        m.quality(); self.assertNotIn("ALLOWED PAIRS", m.review)

    def test_teeth_through_each_other_fail_though_the_pair_is_allowed(self):
        for declared in (True, False):
            m = pair(turn=360 / 44 / 2, declared=declared); m.realize()
            got = m.check()
            self.assertEqual([g["kind"] for g in got], ["overlap"], declared); self.assertIn("teeth", got[0]["why"])

    def test_the_working_check_says_it_too_once_the_teeth_are_there(self):
        with tempfile.TemporaryDirectory() as t:
            m = pair(turn=4.0)
            self.assertEqual(m.check_changed(os.path.join(t, "c.json"))[0], [])        # still plain disks: nothing to say yet
            self.assertEqual(len(m.check_changed(os.path.join(t, "c.json"), detail=True)[0]), 1)

    def test_plain_disks_are_named_as_not_measured(self):
        m = pair(detail=False)
        for p, n in zip(m.parts, (20, 44)):
            c = p.shape.bounding_box().center(); p.shape = cyl(c.X, 0, (n + 2) / 40, 0, 0.25)
        self.assertEqual(m.check(), []); m.quality()
        self.assertIn("not measured: G-1 / G-2", m.review["ALLOWED PAIRS"][0])

    def test_a_press_fit_is_listed_with_its_size_and_does_not_fail(self):
        m = Module("press")
        m.add(Part("P-1", "Block", "AL", "cnc_mill", Box(1, 1, 1) - Cylinder(0.2495, 2), allow=("P-2",)))
        m.add(Part("P-2", "Pin", "FE", "cnc_lathe", Cylinder(0.25, 1.0)))
        self.assertEqual(m.check(), []); m.quality()
        self.assertIn("P-1 / P-2 0.00078", m.review["ALLOWED PAIRS"][0])               # pi (0.25^2 - 0.2495^2) x 1


class CaseHardened(unittest.TestCase):
    def m(self, *g, **k):
        return mesh("m", 20, 44, 20, ((0, 0, 0), (1.6, 0, 0)), 20.0, *g, z1=(0, 0.25), z2=(0, 0.25), mode="precise", **k)

    def test_every_listed_surface_has_a_strength_to_bend_against(self):
        for g in gearcheck.CONTACT_PSI:
            c = self.m(g)
            self.assertGreater(min(c.values["bend_sf"]), 0, g); self.assertFalse(any("on file" in f for f in c.fails), g)

    def test_the_core_decides_bending_and_the_surface_contact(self):
        a, b = self.m("nitrided", core1=HT), self.m(HT)
        self.assertAlmostEqual(a.values["bend_sf"][0], b.values["bend_sf"][0])
        self.assertAlmostEqual(a.values["contact_sf"] / b.values["contact_sf"], 170 / 120, 1)

    def test_an_unknown_grade_still_fails_and_says_what_is_missing(self):
        self.assertIn("no allowable on file for yield for 'unobtainium'", self.m("unobtainium").fails[0])
        self.assertTrue(self.m("nitrided", core1="unobtainium").fails)
        self.assertTrue(self.m(HT, "unobtainium").fails)


SPEC = track(dict(W={"left": 1.0, "right": 1.5}, T=0.5))


@buildcache.part_cache
def slab(side):
    return Box(SPEC["W"][side], 1, SPEC["T"])


class PartsAndTheirNumbers(unittest.TestCase):
    def test_depends_lists_each_part_with_its_own_entries(self):
        was = buildcache.CACHE_DIR
        with tempfile.TemporaryDirectory() as t:
            buildcache.CACHE_DIR = os.path.join(t, "c")
            try:
                m = Module("d")
                for pn, s in (("B-01", "left"), ("B-02", "right")):
                    m.add(Part(pn, "Slab", "AL", "cnc_mill", slab(s)))
                m._write_depends(t)
            finally:
                buildcache.CACHE_DIR = was
            text = open(os.path.join(t, "DEPENDS.md")).read()
        for line in ("- W.left: B-01\n", "- W.right: B-02\n", "- T: B-01, B-02\n"):
            self.assertIn(line, text)

    def test_a_new_shape_does_not_inherit_from_one_that_is_gone(self):
        """Python gives a dead shape's id to a later object. When it does is chance, so here the later shape is said to have it"""
        was = buildcache.CACHE_DIR
        with tempfile.TemporaryDirectory() as t:
            buildcache.CACHE_DIR = os.path.join(t, "c")
            try:
                m = Module("d"); one, kept = slab("left"), slab("right"); gone = id(one)
                for n in (1, 2):                                     # one cached slab, moved to two places: nothing says what these two rest on
                    m.add(Part(f"B-0{n}", "Slab", "AL", "cnc_mill", Pos(9 * n, 0, 0) * one))
                self.assertIn(gone, buildcache.SHAPE_SRC); ref = weakref.ref(one); del one; gc.collect(); self.assertIsNone(ref())
                late = Pos(40, 0, 0) * Box(1, 1, 1)
                with patch.object(parts, "id", lambda x: gone if x is late else id(x), create=True):
                    p = m.add(Part("C-01", "Stranger", "AL", "cnc_mill", late))
                self.assertEqual((p.built_by, p.rests_on), ("", {})); m._write_depends(t); self.assertFalse(os.path.exists(os.path.join(t, "DEPENDS.md")))
                self.assertEqual(edit.drives(m, "W.left"), [])       # so an edit of W.left goes by what moved, and stops on B-01 and B-02
                for d in (buildcache.SHAPE_SRC, buildcache.SHAPE_DEPS):
                    self.assertNotIn(gone, d); self.assertIn(id(kept), d)
                self.assertEqual(m.add(Part("B-03", "Slab", "AL", "cnc_mill", kept)).rests_on.keys(), {"W.right", "T"})      # one still in use keeps its notes
            finally:
                buildcache.CACHE_DIR = was

    def test_detail_is_handed_the_plain_shape_only_when_it_asks(self):
        seen = {}
        def take(plain): seen["take"] = plain; return plain                             # noqa: E704
        def maybe(plain=None): seen["maybe"] = plain; return plain                      # noqa: E704
        k = 0.7
        m = Module("l")
        for n, d in enumerate((take, maybe, lambda k=k: Box(k, 1, 1), lambda: Box(0.6, 1, 1), lambda plain, k=k: Box(k, 1, 1))):
            m.add(Part(f"L-{n}", "Bit", "AL", "cnc_mill", Pos(3 * n, 0, 0) * Box(1, 1, 1), detail=d))
        self.assertEqual(len(m.realize()), 5)
        self.assertEqual([round(p.shape.volume, 3) for p in m.parts], [1, 1, 0.7, 0.6, 0.7]); self.assertIsNotNone(seen["maybe"])


class LongDrawing(unittest.TestCase):
    def sheets(self, n):
        import matplotlib.pyplot as plt
        gdt = tuple(f"bore {i} 0.5000 +/-0.0005 (bearing press, runs true to the face so the shaft doesn't bind when it is hot)" for i in range(n))
        p = Part("D-1", "Plate", "AL", "cnc_mill", Box(2, 1, 0.5), gdt=gdt)
        kept, close = [], plt.close
        plt.close = lambda f=None: kept.append(f)
        try:
            with tempfile.TemporaryDirectory() as t:
                drawing(p, os.path.join(t, "d.pdf"), notes=[f"note {i}: keep this" for i in range(6)])
                self.assertEqual(len(glob.glob(os.path.join(t, "*"))), 1)
        finally:
            plt.close = close
        out = []
        for f in kept:
            r = f.canvas.get_renderer()
            out.append([(x.get_text(), x.get_window_extent(r).transformed(f.transFigure.inverted())) for a in f.axes for x in a.texts])
            close(f)
        return out

    def test_nothing_runs_into_the_title_block_and_nothing_is_lost(self):
        for n in (3, 14, 60):
            s = self.sheets(n); words = " ".join(t for sh in s for t, _ in sh)
            for i in range(n):
                self.assertIn(f"{i + 1}. bore {i} ", words)
            for i in range(6):
                self.assertIn(f"note {i}: keep this", words)
            title = 0.37                                                                # its top edge on the sheet
            table = [b for t, b in s[0] if t and b.x0 > 0.62 and b.y1 > title + 0.005]
            self.assertGreater(min(b.y0 for b in table), title)
            for sh in s[1:]:
                self.assertGreater(min(b.y0 for t, b in sh if t), 0.03)
            self.assertEqual(len(s) > 1, n > 3)


def block(s, axes, note=""):
    return dfm.dfm_issues(Part("X-1", "Block", "AL", "cnc_mill_3p2", s.solids()[0], tool_axes=axes, grade="6061 raw", gdt=("A: face",), note=note))


def fails(s, axes):
    return [x for x in block(s, axes) if not x.startswith("REVIEW")]


def side_pocket(floor=0.0):
    """0.5 deep from +x, corners R0.18"""
    b = Pos(0.8, 0, 0) * Box(0.6, 1.0, 0.8); b = fillet(b.edges().filter_by(Axis.X), 0.18)
    if floor:
        b = fillet(b.faces().sort_by(Axis.X)[0].edges(), floor)
    return Box(2, 2, 2) - b


def ramp(slant, r):
    """A slot from +x whose floor climbs away at slant degrees off the tool, 0.5 wide, its foot rounded r."""
    dz = 0.8 * math.tan(math.radians(slant))
    f = make_face(Polyline((1.2, 0), (0.9, 0), (0.1, dz), (0.1, dz + 0.3), (1.2, dz + 0.3), close=True))
    s = Pos(0, 0, -0.8 if slant < 50 else -1.1) * extrude(Plane.XZ * f, 0.25, both=True)
    if r:
        s = fillet([e for e in s.edges() if abs(abs(e.center().Y) - 0.25) < 1e-6 and abs(e.tangent_at(0.5).X) > 0.05 and abs(e.tangent_at(0.5).Z) > 0.05], r)
    return Box(2, 2, 4) - s


class FromSeveralSides(unittest.TestCase):
    def test_a_side_pocket_with_a_flat_floor_is_what_an_end_mill_leaves(self):
        self.assertEqual(fails(side_pocket(), (Z, X)), []); self.assertEqual(fails(side_pocket(0.03), (Z, X)), [])

    def test_the_same_corners_fail_when_no_tool_comes_from_that_side(self):
        s = Box(2, 2, 2) - Pos(0, 0, 0.8) * Box(0.8, 0.8, 0.5)                          # a blind pocket from the top, square corners
        self.assertTrue(any("4 sharp inside corner" in x for x in fails(s, (Z, X))))
        shut = Box(2, 2, 2) - Pos(0.1, 0, 0.8) * Box(1.6, 0.8, 0.5)                     # a thin wall stands between the corner and the side tool
        self.assertTrue(any("sharp inside corner" in x for x in fails(shut, (Z, X))))

    def test_small_corners_down_a_deep_pocket_still_fail(self):
        s = Box(2, 2, 2) - Pos(0, 0, 0.8) * fillet(Box(0.8, 0.8, 0.5).edges().filter_by(Axis.Z), 0.02)
        self.assertTrue(any("radius under depth/5" in x for x in fails(s, (Z, X))))

    def test_a_drilled_hole_that_a_slot_breaks_into_is_no_corner(self):
        s = Box(2, 2, 2) - Pos(0.5, 0.5, 0.6) * Cylinder(0.08, 0.9) - Pos(0.9, 0.9, 0.4) * Box(0.8, 0.8, 0.3)
        self.assertEqual([x for x in block(s, (Z, X, Y)) if "radius under depth" in x], [])
        from aigineer.quality import form_issues
        r = Pos(0.9, 0.9, 0.4) * fillet(Box(0.8, 0.8, 0.3).edges().filter_by(Axis.Z), 0.085)      # a pocket corner almost the hole's size
        p = Part("X-1", "Block", "AL", "cnc_mill_3p2", (Box(2, 2, 2) - Pos(0.5, 0.5, 0.6) * Cylinder(0.08, 0.9) - r).solids()[0])
        self.assertEqual([x for x in form_issues(p) if "within 30%" in x], [])


class WallMeetsSlope(unittest.TestCase):
    """A bull nose leaves its corner radius on a floor and nearly its full radius on a steep slope."""
    def test_a_floor_corner_passes_and_the_same_corner_on_a_steep_slope_fails(self):
        self.assertEqual(fails(side_pocket(0.03), (Z, X)), [])
        self.assertTrue(any("wall meets a slope" in x for x in fails(ramp(20, 0.03), (Z, X))))
        self.assertTrue(any("wall meets a slope" in x for x in fails(ramp(20, 0.0), (Z, X))))

    def test_a_corner_the_size_of_the_cutter_passes(self):
        self.assertFalse(any("wall meets a slope" in x for x in block(ramp(20, 0.17), (Z, X))))

    def test_a_direction_that_sees_it_square_clears_it(self):
        a = math.radians(20); dz = 0.8 * math.tan(a)                                    # the same slope, with the slot open above it
        f = make_face(Polyline((1.2, -0.3), (0.9, -0.3), (0.1, dz - 0.3), (0.1, 1.2), (1.2, 1.2), close=True))
        cut = extrude(Plane.XZ * f, 0.25, both=True)
        cut = fillet([e for e in cut.edges() if abs(abs(e.center().Y) - 0.25) < 1e-6 and abs(e.tangent_at(0.5).X) > 0.05 and abs(e.tangent_at(0.5).Z) > 0.05], 0.03)
        s, square = (Box(2, 2, 2) - cut).solids()[0], (math.sin(a), 0, math.cos(a))
        self.assertEqual(len(toolfit.corners(s, (X,), 3.0)), 2); self.assertEqual(toolfit.corners(s, (X, square), 3.0), [])

    def test_what_is_left_against_plain_geometry(self):
        n1, n2, z = Vector(1, 0, 0), Vector(0, 1, 0), Vector(0, 0, 1)
        self.assertAlmostEqual(toolfit.left_in_corner(n1, n2, z, z, 0, 0.156), 0.156 * (math.sqrt(2) - 1))    # a round tool in a square corner
        self.assertAlmostEqual(toolfit.left_in_corner(z, n2, n1, z, 0, 0.156), 0)                              # a flat end mill at a wall's foot
        self.assertAlmostEqual(toolfit.left_in_corner(z, n2, n1, z, 0.03, 0.156, 0.03), 0)                     # a bull nose there leaves its corner
        self.assertAlmostEqual(toolfit.left_in_corner(z, n2, n1, z, 0, 0.1, 0.1), 0.1 * (math.sqrt(2) - 1))    # a ball there
        # swept numbers: a 5/16 bull nose with an R0.030 corner, moved along a corner 30 degrees off the tool, checked point by point
        a = math.radians(30); e = Vector(math.sin(a), 0, math.cos(a)); f = Vector(-math.cos(a), 0, math.sin(a)); R, c = 0.156, 0.03
        pts = [((R - c) * math.cos(t), (R - c) * math.sin(t)) for t in [i * math.pi / 1800 for i in range(3600)]]
        flat = [(Vector(x, y, 0).dot(n2), Vector(x, y, 0).dot(f)) for x, y in pts]       # the disk seen along the corner
        py, pf = c - min(q[0] for q in flat), c - min(q[1] for q in flat)
        gap = min(math.hypot(q[0] + py, q[1] + pf) - c for q in flat)                    # nearest the tool gets to the corner's own line
        got = toolfit.left_in_corner(n2, f, e, z, 0, R, c)
        self.assertGreater(got, 0.03); self.assertLess(abs(gap - got), 0.004)


if __name__ == "__main__":
    unittest.main()
