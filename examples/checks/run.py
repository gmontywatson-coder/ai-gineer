"""Worked cases for the engineering checks: stress (FEA), tolerance stacks, bolted joints and bearings, drawings.
Run from this folder: python3 run.py   (FEA needs: python3 -m pip install gmsh scikit-fem)
Every load and requirement here is made up for the example. In a real build they come from the SPEC, with owners."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "skills", "ai-gineer", "lib"))
from build123d import Box, Location, Axis, fillet, Part as BPart
from aigineer import Part, stack, Dim, bolt_joint, bearing_life, drawing, fea, on_plane, cantilever_stress
from aigineer.stress import available

OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)


def bracket(r_inside):
    """L bracket: 1.0 wide, 0.25 thick, 3.0 arm, 2.0 upright bolted on its back face (x=0)."""
    up = Box(0.25, 1.0, 2.0).moved(Location((0.125, 0, 1.0)))
    arm = Box(3.0, 1.0, 0.25).moved(Location((1.5, 0, 0.125)))
    b = up + arm
    if r_inside:
        inner = [e for e in b.edges().filter_by(Axis.Y)
                 if abs(e.center().X - 0.25) < 1e-6 and abs(e.center().Z - 0.25) < 1e-6]   # the inside corner
        b = fillet(inner, r_inside)
    return b


print("=== 1. Stress: L bracket, 40 lbf at the tip, sharp inside corner vs R0.25")
hand = cantilever_stress(40, 3.0 - 0.25, 1.0, 0.25)
if available():
    for r in (0.0, 0.25):
        res = fea(bracket(r), "6061-T6", fixed=[on_plane("x", 0.0)], loads=[(on_plane("x", 3.0), (0, 0, -40))],
                  hand=hand)
        print(f"inside radius {r}: {res.summary()}")
        for f in res.flags:
            print("   ", f)
else:
    print("gmsh / scikit-fem not installed: stress run skipped, hand calc only:", round(hand), "psi")

print("\n=== 2. Stack: 32 DP gear center distance, need 1.2500 to 1.2540")
two = stack("two plates joined by a dowel", need=(1.2500, 1.2540), why="backlash band for the mesh", dims=[
    Dim("plate A bore to dowel", 0.8000, 0.002, process="cnc_mill", part="EX-1"),
    Dim("plate B dowel to bore", 0.4520, 0.002, process="cnc_mill", part="EX-2"),
    Dim("dowel slip clearance", 0.0, 0.0005, fixed=True, src="reamed slip fit"),
    Dim("bearing 1 radial play", 0.0, 0.0003, fixed=True, src="catalog normal clearance"),
    Dim("bearing 2 radial play", 0.0, 0.0003, fixed=True, src="catalog normal clearance")])
one = stack("both bores in one plate, one setup", need=(1.2500, 1.2540), why="backlash band for the mesh", dims=[
    Dim("bore to bore", 1.2520, 0.001, process="cnc_mill", part="EX-1"),
    Dim("bearing 1 radial play", 0.0, 0.0003, fixed=True, src="catalog normal clearance"),
    Dim("bearing 2 radial play", 0.0, 0.0003, fixed=True, src="catalog normal clearance")])
for s in (two, one):
    print(s.report()); print("  fails:", s.fails or "none"); print("  reviews:", s.reviews or "none")

print("\n=== 3. Bolted joints and a bearing")
for j in (bolt_joint("plate to frame", "10-32", "alloy SHCS", n=4, into="6061-T6", engage=0.19, shear=600, tension=100),
          bolt_joint("printed bracket", "#6-32", "alloy SHCS", n=2, into="PA12 SLS", engage=0.25, shear=40),
          bearing_life("output bearing", C=1910, C0=1440, Fr=180, Fa=20, rpm=600, need_h=200,
                       src="example ratings; use the maker's page")):
    print(j.report()); print("  fails:", j.fails or "none"); print("  reviews:", j.reviews or "none")

print("\n=== 4. Drawing for the gear plate, with the one-setup stack's tolerance on it")
from build123d import Cylinder, Pos
plate = Box(2.5, 1.5, 0.25).moved(Location((0.626, 0, 0)))
for x in (0.0, 1.252):
    plate -= Pos(x, 0, 0) * Cylinder(0.4375, 0.5)                       # two bearing bores, one setup
for x, y in ((-0.45, 0.55), (-0.45, -0.55), (1.70, 0.55), (1.70, -0.55)):
    plate -= Pos(x, y, 0) * Cylinder(0.1015, 0.5)                       # #10 clearance (floating screws)
p = Part("EX-1", "Gear plate", "AL", "cnc_mill", plate, grade="6061-T6", role="structure",
         gdt=("A: back face", "B: bore 1 (datum)", "2x bearing bores 0.8750 +0.0000/-0.0005 (press, outer ring stationary)",
              "4x #10-32 position 0.014 |A|B| (floating screws)", "edge to bore 0.300 +/-0.002"))
rev = drawing(p, os.path.join(OUT, "EX-1_gear_plate.pdf"), stacks=[one], finish="clear anodize type II",
              qty="4 prototypes", inspect="table features only, hand tools and pins")
print("wrote out/EX-1_gear_plate.pdf")
for r in rev:
    print("  ", r)

print("\n=== 5. The same checks on a Module: they reach the gate and the report")
from aigineer import Module
m = Module("checks example")
m.add(p)
m.stack(one); m.stack(two)
m.joint(bolt_joint("plate to frame", "10-32", "alloy SHCS", n=4, into="6061-T6", engage=0.19, shear=600))
q = m.quality()
print("fails:", {k: v for k, v in q.items() if k in ("STACKS", "JOINTS", "EX-1")})
print("reviews:", {k: v for k, v in m.review.items() if k in ("STACKS", "JOINTS", "EX-1")})

print("\n=== 6. Sheet metal: unfold the part and check the blank (5052-H32, 0.090 thick, R0.090 bends)")
from build123d import Rot
from aigineer.sheetflat import flat_issues, flat_png
T, RI = 0.090, 0.090


def plate(x0, x1, y0, y1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, T / 2) * Box(x1 - x0, y1 - y0, T)


def flange_x(x, y0, y1, H, d=1):
    """A bend up along the edge at x (flange toward +x for d=1), y0..y1, flange top H above the plate."""
    L, cy = y1 - y0, (y0 + y1) / 2
    ring = Pos(x, cy, T + RI) * Rot(90, 0, 0) * (Cylinder(RI + T, L) - Cylinder(RI, L))
    bend = ring & (Pos(x + d * (RI + T) / 2, cy, (T + RI) / 2) * Box(RI + T, L, T + RI))
    return bend + Pos(x + d * (RI + T / 2), cy, T + RI + (H - RI) / 2) * Box(T, L, H - RI)


def flange_y(y, x0, x1, H, d=1):
    L, cx = x1 - x0, (x0 + x1) / 2
    ring = Pos(cx, y, T + RI) * Rot(0, 90, 0) * (Cylinder(RI + T, L) - Cylinder(RI, L))
    bend = ring & (Pos(cx, y + d * (RI + T) / 2, (T + RI) / 2) * Box(L, RI + T, T + RI))
    return bend + Pos(cx, y + d * (RI + T / 2), T + RI + (H - RI) / 2) * Box(L, T, H - RI)


cases = {
    "flanges on both edges of an inside corner": (plate(0, 4, 0, 4) - Pos(3, 3, 0) * Box(2, 2, 1))
        + flange_x(2, 2.0, 4.0, 1.0) + flange_y(2, 2.0, 4.0, 1.0),
    "same part, one flange shortened to clear the other": (plate(0, 4, 0, 4) - Pos(3, 3, 0) * Box(2, 2, 1))
        + flange_x(2, 2.0, 4.0, 1.0) + flange_y(2, 3.3, 4.0, 1.0),
    "flange too short for a brake": plate(0, 3, 0, 2) + flange_x(3, 0, 2, 0.2),
    "folded corner with no bend radius": plate(0, 3, 0, 2) + Pos(3 - T / 2, 1, 0.5) * Box(T, 2, 1.0),
    "hole 0.05 from the bend": (plate(0, 3, 0, 2) + flange_x(3, 0, 2, 1.0)) - Pos(2.85, 1, 0) * Cylinder(0.1, 1),
}
for name, shp in cases.items():
    sp = Part("EX-S", name[:30], "AL", "sheet_metal", shp, grade="5052-H32 0.090")
    iss = flat_issues(sp)
    print(f"{name}:")
    for x in iss or ["clean"]:
        print("   ", x)
sp = Part("EX-S", "inside corner", "AL", "sheet_metal", cases["flanges on both edges of an inside corner"])
flat_png(sp, os.path.join(OUT, "EX-S_inside_corner_flat.png"))
print("wrote out/EX-S_inside_corner_flat.png (overlap shaded red)")

print("\n=== 7. Package stage: the hard checks on plain envelopes, before any detail")
from aigineer import Module, mesh
pk = Module("package example")
motor = Pos(0, 0, -1.0) * Cylinder(1.0, 2.0)                       # motor envelope (catalog size, est)
pinion = Pos(0, 0, 0.125) * Cylinder(0.50, 0.25)                    # 24T 24 DP tip disk
gear = Pos(1.75, 0, 0.125) * Cylinder(1.30, 0.25)                   # 60T 24 DP tip disk
cover = Pos(0.9, 0, 0.62) * Box(3.8, 2.8, 0.12)                     # cover plate over both
pk.add(Part("PK-1", "Motor envelope", "SC", "bought", motor, group="frame"))
pk.add(Part("PK-2", "Pinion 24T envelope", "SC", "bought", pinion, group="pinion", allow=("PK-1",)))   # on the motor shaft
pk.add(Part("PK-3", "Gear 60T envelope", "SC", "bought", gear, group="gear"))
pk.add(Part("PK-4", "Cover plate", "AL", "router", cover, group="frame"))
pk.removal("motor out the bottom", ["PK-1", "PK-2"], [(0, 0, -3.0)])
pk.removal("gear out the top", ["PK-3"], [(0, 0, 1.5)], remove=[])
pk.mesh(mesh("motor pair", 24, 60, 24, center=((0, 0, 0), (1.75, 0, 0)), torque1=40, face=(0.25, 0.25),
             grade1="4140 HT 28-32 HRC", src="example load: 40 in-lbf at the current limit"), pns=("PK-2", "PK-3"))
res = pk.package_check()
for k, v in res.items():
    for x in v:
        print(f"  {k}: {x}")
print("  (the cover blocks the gear coming out the top; the mesh is checked before any tooth is drawn)")

print("\n=== 8. Part cache, stages and the fillet fallback")
import tempfile, time, types
from build123d import Axis
from aigineer import track, part_cache, safe_fillet, depends_on, box, cyl
from aigineer import buildcache
buildcache.CACHE_DIR = tempfile.mkdtemp()
spec8 = types.SimpleNamespace(Z={"plate": (0.0, 0.25)}, PLATE={"w": 3.0, "r": 0.3})
S8 = track(spec8)


@part_cache(spec=S8)
def bracket_plain():
    z0, z1 = S8.Z["plate"]
    w = S8.PLATE["w"]
    return box(0, w, 0, 2, z0, z1) + box(0, 0.5, 0, 2, z0, 1.5)


@part_cache(spec=S8)
def bracket(plain):
    b = safe_fillet(plain, plain.edges(), S8.PLATE["r"], tag="BR-1")       # blends first ...
    return b - cyl(2.4, 1.0, 0.2, -0.1, 1.0)                                # ... then the exact bore


for run in ("first build", "nothing changed"):
    h0, b0 = buildcache.STATS["hits"], buildcache.STATS["built"]
    t = time.time(); b = bracket(bracket_plain())
    print(f"  {run}: {time.time() - t:.2f} s, {buildcache.STATS['built'] - b0} built, "
          f"{buildcache.STATS['hits'] - h0} loaded from cache")
print("  what PLATE.w drives:", depends_on("PLATE.w"), "| fillet notes:", buildcache.FILLET_LOG.get("BR-1"))

print("\n=== 9. Smooth shapes: rounded sketch, a swoop around a keep-out, the fillet planner, the smoothness check")
import os
from build123d import Rot, Solid
from aigineer import rounded_prism, swoop, arc_path, finish, smoothness, zebra_png, Module, Part, cyl
keep_r, clr, w, h = 1.5, 0.10, 0.50, 0.30                       # keep-out radius, rule, section
path = arc_path((0, 2.0), keep_r + clr + w / 2, -20, 200, z=0.0, axis="y", n=11)   # in the x-z plane, around y
arm = swoop(path, w, h, up=(0, 1, 0), taper=(0.40, 0.26))       # thicker where the bending is, at the root
tab_pts = [(-0.3, -0.6), (0.3, -0.6), (0.3, 0.6), (-0.3, 0.6)]
tabs = []
for x0, _, z0 in (path[0], path[-1]):                           # two mounting tabs below the ends, outside the keep-out
    xc = x0 + (0.1 if x0 > 0 else -0.1)
    tabs.append((xc, z0 - 0.6))
    arm = arm + Pos(xc, 0, z0 - 0.6) * Rot(90, 0, 0) * rounded_prism(tab_pts, [0.25, 0.25, 0.1, 0.1], -0.15, 0.15)
arm = finish(arm, inside=0.12, outside=0.03, cuts=[Pos(x, 0, z - 0.25) * Rot(90, 0, 0) * cyl(0, 0, 0.1, -0.3, 0.3)
                                                    for x, z in tabs], tag="ARM-1")   # bolt holes cut last, exact
keep = Pos(0, 1.0, 2.0) * Rot(90, 0, 0) * Solid.make_cylinder(keep_r, 2.0)
print(f"  arm valid {arm.is_valid}, {arm.volume:.3f} in^3, clears the keep-out by {arm.distance_to(keep):.3f} (rule {clr})")
notes = smoothness(arm)
print("  creases:", notes[:3] or "none")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(out, exist_ok=True)
print("  stripes:", zebra_png([arm], os.path.join(out, "arm_stripes.png")))

print("\n=== 10. Package stage on 3D Builds: write the layout, read the dragged sizes back, check them")
import shutil
from aigineer import package_partdown, read_package, apply_package
pk2 = Module("package round trip")
pk2.add(Part("PK-1", "Motor envelope", "FE", "bought", Pos(0, 0, -2.0) * cyl(0, 0, 1.0, 0, 2.0), group="frame"))
pk2.add(Part("PK-3", "Gear 60T envelope", "FE", "bought", cyl(1.75, 0, 1.3, 0.0, 0.25), group="gear"))
pk2.add(Part("PK-4", "Cover plate", "AL", "router", box(-1.0, 2.8, -1.4, 1.4, 0.56, 0.68), group="frame"))
proj = os.path.join(out, "package_project")
shutil.rmtree(proj, ignore_errors=True)
print("  wrote", package_partdown(pk2, proj))
p3 = os.path.join(proj, "pk_3.part.txt")                         # as the page saves a dragged size: in mm
txt3 = open(p3).read().replace("param x: length = 1.7500 inch", "param x: length = 50.8")
open(p3, "w").write(txt3)
vals = read_package(proj)
print("  moved:", apply_package(pk2, vals))
for k, v in pk2.package_check().items():
    for x in v:
        print(f"  {k}: {x}")

print("\n=== 11. Fine detail drawn only when it is needed")
import time as _time
from aigineer import spur_gear, gear_dims, mesh_phase
gm = Module("detail later")
for pn, N, x, ph in (("DG-1", 60, 0.0, 0.0), ("DG-2", 24, 2.1, mesh_phase(60, 0.0, (0, 0), (2.1, 0), 24))):
    ro = gear_dims(N, 20)["ro"]
    blank = cyl(x, 0, ro, 0, 0.375) - cyl(x, 0, 0.25, -0.1, 0.5)               # the plain body: the tip disk
    gm.add(Part(pn, f"Gear {N}T 20DP", "FE", "machine", blank, group=pn, drive="1/2 bore keyed",
                allow=("DG-2",) if pn == "DG-1" else (),                    # a mesh: the drawn teeth are measured, the gap rule is not for them
                detail=lambda plain, N=N, x=x, ph=ph: spur_gear(x, 0, N, 20, 0, 0.375, phase_deg=ph) - cyl(x, 0, 0.25, -0.1, 0.5)))
gm.add(Part("DG-3", "Side plate", "AL", "router", box(-1.8, 3.4, -1.8, 1.8, 0.5, 0.625), group="frame"))
t = _time.time(); chk, q, st = gm.check_changed(os.path.join(out, "detail_cache.json"))
print(f"  iterating: {_time.time() - t:.2f} s, {len(chk)} clearance problems, teeth not drawn on {st['detail_pending']}")
t = _time.time(); gm.realize(); chk2 = gm.check(); q2 = gm.quality()
print(f"  with every tooth drawn (what the export does): {_time.time() - t:.2f} s, {len(chk2)} clearance problems")
