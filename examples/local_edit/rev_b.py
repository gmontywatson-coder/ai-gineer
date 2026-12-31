"""How the accepted part was drawn. Kept to show where accepted/S-01_rev_B.step came from; a build doesn't use it."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "..", "skills", "ai-gineer", "lib"), HERE]
from build123d import Axis, Pos, Rot, Cylinder, Unit, export_step
from aigineer import box, cyl
import spec as S
b, c = S.BASE, S.CHEEK
s = box(-b["x"] / 2, b["x"] / 2, -b["y"] / 2, b["y"] / 2, 0, b["h"])
for q in (-1, 1):
    x = sorted((q * c["inner"], q * (c["inner"] + c["t"]))); s += box(*x, -b["y"] / 2, b["y"] / 2, 0, c["top"])
s = s.clean().solids()[0]
s = s.fillet(0.25, [e for e in s.edges().filter_by(Axis.X) if abs(e.center().Z - c["top"]) < 1e-6]).solids()[0]
s = s.chamfer(S.EDGE, None, [e for e in s.edges() if abs(abs(e.center().Y) - b["y"] / 2) < 1e-6 and e.center().Z > 1e-6]).solids()[0]
s -= Pos(0, 0, S.PIN["z"]) * Rot(0, 90, 0) * Cylinder(S.PIN["d"] / 2, 4)
for x in (-1, 1):
    for y in (-1, 1):
        s -= cyl(x * S.HOLE["x"], y * S.HOLE["y"], S.HOLE["d"] / 2, -0.1, b["h"] + 0.1)
s = s.solids()[0]; s.label = "S-01 Pin saddle rev B"
export_step(s, os.path.join(HERE, "accepted", "S-01_rev_B.step"), unit=Unit.IN, timestamp="2000-01-01T00:00:00")
print(s.is_valid, len(s.solids()), round(s.volume, 4))
