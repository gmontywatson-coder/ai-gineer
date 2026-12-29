"""A shop's standard is chosen, never assumed. Four small designs: three with no profile, which must show nothing of any
shop's grid, prices or product names, and one drilled to a grid, which must be held to it.
python3 qualification/test_profiles.py [--keep <folder>]      The designs are made up."""
import csv, json, os, re, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get("AIGINEER_LIB", os.path.join(HERE, "..", "skills", "ai-gineer", "lib")); sys.path[:0] = [LIB, HERE]
import aigineer as A
from aigineer import profiles, settings, tally
from test_audit import _angle

SHOP = re.compile(r"\bfrc\b|robot|competition|tube_grid|0\.5 grid|kraken|falcon|swerve|\bWCP\b|school|\$", re.I)
AL, HR = "6061-T6 clear anodize", "4140 HT 28-32 HRC, oil"


def solid(s):
    return s.solids()[0]


def fixture():
    """one-off inspection fixture: a ground base, a vee block and two dowels"""
    m = A.Module("fixture")
    base = A.box(0, 6, 0, 4, 0, 0.75)
    for x in (1.2, 4.8):
        base -= A.cyl(x, 0.6, 0.12525, -1, 1); base -= A.cyl(x, 3.4, 0.133, -1, 1)
    m.add(A.Part("F-01", "Base", "FE", "cnc_mill", solid(base), grade="4140 pre-hard, black oxide", role="structure", route="cnc_mill 4140, one off",
                 note="governor: stiffness under the indicator stand", tool_axes=((0, 0, 1),), gdt=("A: bottom face", "2x 0.2505 dowel holes, reamed")))
    vee = A.box(2, 4, 1, 3, 0.75, 2.0) - A.Pos(3, 2, 2.4) * A.Rot(0, 45, 0) * A.Box(1.1, 3, 1.1)
    m.add(A.Part("F-02", "Vee block", "FE", "cnc_mill", solid(vee), grade="4140 pre-hard, black oxide", role="structure", route="cnc_mill 4140, one off",
                 note="governor: wear; sharp edge: the vee locates the work", tool_axes=((0, 1, 0),)))
    for i, x in enumerate((1.2, 4.8)):
        m.add(A.Part(f"F-1{i}", "Dowel 1/4 x 3/4", "FE", "bought", solid(A.cyl(x, 0.6, 0.125, 0, 0.75)), src="catalog example 0.250 dowel", allow=("F-01",)))
    return m


def enclosure():
    """twenty sheet enclosures: a bent bracket and a flat lid"""
    m = A.Module("enclosure")
    m.add(A.Part("E-01", "Bracket", "AL", "sheet_metal", _angle(), grade="5052-H32 powder coat", role="structure", route="laser and brake 5052, twenty off",
                 note="governor: stiffness", volume=20))
    lid = A.box(0, 4, 2, 5, 0, 0.063)
    for x in (0.4, 3.6):
        for y in (2.4, 4.6):
            lid -= A.cyl(x, y, 0.0885, -1, 1)
    m.add(A.Part("E-02", "Lid", "AL", "laser", solid(lid), grade="5052-H32 powder coat", role="closeout", route="laser 5052, twenty off", volume=20))
    return m


def gearbox():
    """one stage of a machined industrial reducer: housing plate, two gears, a motor named but not modeled"""
    m = A.Module("gearbox")
    pl = A.box(-2, 5, -2, 2, 0, 0.5) - A.cyl(0, 0, 0.5628, -1, 1) - A.cyl(3, 0, 0.5628, -1, 1)
    m.add(A.Part("G-01", "Housing plate", "AL", "cnc_mill", solid(pl), grade=AL, role="structure", route="cnc_mill 6061, fifty a year", volume=50,
                 note="governor: bearing seat stiffness", tool_axes=((0, 0, 1),), gdt=("A: bottom face", "2x 1.1256 bore finish bored, bearing slip")))
    for pn, x, n in (("G-11", 0, 24), ("G-12", 3, 36)):
        g = A.cyl(x, 0, n / 20 - 0.004, 0.6, 1.1) - A.cyl(x, 0, 0.25, 0, 2)
        m.add(A.Part(pn, f"Gear {n}T blank", "FE", "cnc_lathe + hob", solid(g), group=pn, grade=HR, role="mechanism", drive="key", sf=2.4,
                     route="cnc_lathe and hob 4140, fifty a year", volume=50))
    m.running_gap(["G-11"], ["G-12"], 0.003, "the two blanks stand in for a mesh")
    m.add(A.Part("G-20", "Motor envelope", "SC", "claim", solid(A.cyl(0, 0, 1.5, -3, -0.2)), group="fixed"))
    return m


def frame(old=False, first=0.25):
    """a box tube drilled to a shop's grid, with one hole off it"""
    m = A.Module("frame"); t = A.box(0, 12, 0, 2, 0, 1) - A.box(-1, 13, 0.125, 1.875, 0.125, 0.875)
    for x in (first, 2.75, 5.4):
        t -= A.cyl(x, 1, 0.098, -1, 2)
    m.add(A.Part("T-01", "Rail, 2 x 1 x 0.125 tube x 12.00", "AL", "tube_frc" if old else "tube_grid", solid(t), grade="6061-T6, raw", role="structure",
                 route="saw and drill 6061", note="governor: stiffness"))
    return m


def texts(root):
    return {f: (Path(root) / f).read_text() for f in ("check.json", "report.md", "BOM.csv", "DRAWINGS.md", "manifest.json")}


class Case(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.addCleanup(os.chdir, os.getcwd()); os.chdir(d.name)
        env = patch.dict(os.environ, AIGINEER_CACHE=str(Path.cwd() / "cache"), AIGINEER_WORKERS="2", AIGINEER_SPREAD="1"); env.start(); self.addCleanup(env.stop)
        A.use_profile(); self.addCleanup(A.use_profile)

    def test_no_shop_in_a_general_design(self):
        for make in (fixture, enclosure, gearbox):
            with self.subTest(make.__name__):
                m = make(); m.workers = 2; root = m.export("out", previews=False)[0]
                for f, t in texts(root).items():
                    self.assertIsNone(SHOP.search(t), f"{f}: {SHOP.search(t)}")
                self.assertEqual(json.loads(texts(root)["manifest.json"])["profile"], "none")
                q = json.loads(texts(root)["check.json"])
                self.assertFalse([x for v in q["review"].values() for x in v if "route" in x], "a stated route was asked for again")
                with self.assertRaisesRegex(ValueError, "no shop's prices"):
                    tally.tally(tally.read(Path(root) / "BOM.csv"))
        m = gearbox(); self.assertTrue([x for x in m.quality().get("G-20", []) if "vendor STEP" in x], "a guessed motor went by")

    def test_missing_route_is_still_asked_for(self):
        m = fixture(); m.get("F-01").route = ""; m.quality()
        self.assertTrue([x for x in m.review["F-01"] if "no process route" in x])

    def test_the_grid_holds_who_chose_it(self):
        A.use_profile("grid_tube"); m = frame(); root = m.export("out", previews=False)[0]; t = texts(root)
        self.assertEqual(len([x for x in json.loads(t["check.json"])["review"]["T-01"] if "1 hole station(s) off the 0.5 grid (e.g. 5.400" in x]), 1)
        self.assertIn("grid_tube rev 1", t["manifest.json"]); self.assertIn("grid_tube rev 1", t["report.md"])
        got = tally.tally(tally.read(Path(root) / "BOM.csv"))
        self.assertEqual((got["usd"], got["hours"], got["needs"]), (14, 0.8, ["saw and drill"]))

    def test_old_name(self):
        with self.assertRaisesRegex(ValueError, r"use_profile\('grid_tube'\)"):
            frame(old=True)
        A.use_profile("grid_tube"); m = frame(old=True)
        self.assertEqual(m.parts[0].process, "tube_grid"); m.quality(); self.assertTrue([x for x in m.review["T-01"] if "off the 0.5 grid" in x])

    def test_changed_in_the_middle(self):
        """fresh and reused answers agree after every change of profile, and a part never goes by unchecked"""
        A.use_profile("grid_tube"); m = frame(); m.workers = 2; own = json.load(open(Path(LIB) / "aigineer/profile_data/grid_tube.json"))
        own.update(name="ours", revision=1); own["process"]["tube_grid"]["grid"].update(first=0.4, pitch=1.0); Path("ours.json").write_text(json.dumps(own))
        seen = []
        for names in (("grid_tube",), (), ("ours.json",), ("grid_tube",), ("grid_tube", "robot_motors")):
            A.use_profile(*names); m.check_changed(); again = m.quality(), dict(m.review); key = settings.key(False)
            fresh = A.Module("frame"); fresh.parts = list(m.parts); os.environ["AIGINEER_CACHE"] = str(Path.cwd() / f"c{len(seen)}")
            fresh.check(mode="full"); self.assertEqual(again, (fresh.quality(), dict(fresh.review)), names); seen.append((key, json.dumps(again, sort_keys=True)))
        self.assertIn("checks did not run", seen[1][1]); self.assertIn("off the 1 grid", seen[2][1])
        self.assertEqual(seen[0], seen[3]); self.assertEqual(len({k for k, _ in seen}), 4)

    def test_prices_are_part_of_the_key(self):
        A.use_profile("grid_tube"); a = settings.key(False); profiles.ACTIVE["grid_tube"]["rates"]["cut"]["laser"][0] += 1
        self.assertNotEqual(a, settings.key(False)); self.assertIn("grid_tube rev 1", profiles.stamp())

    def test_looking_at_the_shelf_changes_no_key(self):
        a = settings.key(True); profiles.shelf(); A.use_profile("grid_tube"); A.use_profile(); self.assertEqual(a, settings.key(True))

    def test_unknown_process_is_said(self):
        p = A.Part("X-1", "Lump", "AL", "sonic_forming", solid(A.box(0, 1, 0, 1, 0, 1)), grade=AL, role="structure", route="x", note="governor: fit")
        self.assertTrue([x for x in A.part_issues(p) if "no rules for 'sonic_forming'" in x])

    def test_names(self):
        with self.assertRaisesRegex(ValueError, "There are: grid_tube, robot_motors"):
            A.use_profile("nothing")
        Path("bad.json").write_text(json.dumps(dict(name="bad", revision=1, process=dict(laser=dict(tol=1)))))
        with self.assertRaisesRegex(ValueError, "library's own process laser"):
            A.use_profile("bad.json")
        p = A.Part("X-2", "Kraken envelope", "SC", "claim", solid(A.box(0, 1, 0, 1, 0, 1)))
        self.assertTrue([x for x in A.part_issues(p) if "say what it stands for" in x])
        A.use_profile("robot_motors"); self.assertTrue([x for x in A.part_issues(p) if x.startswith("estimated envelope stands in")])


if __name__ == "__main__":
    unittest.main(verbosity=2, warnings="ignore")
