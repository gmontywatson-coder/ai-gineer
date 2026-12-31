"""Independent check on the exported assembly STEP: reads the file back, never touches the build. Teeth: overlap and gap for every
mesh as exported and through one tooth pitch of rotation. Then every pair of bodies: any overlap at all, since the gate does not measure pairs
the build lists as allowed to touch."""
import sys, itertools, math
from build123d import import_step, Rot, Pos, scale
f = sys.argv[1]
a = import_step(f)
bodies = {}
def walk(s):
    k = list(getattr(s, "children", ()))
    if k: [walk(x) for x in k]
    else:
        for so in s.solids(): bodies[s.label] = so
walk(a)
bb = a.bounding_box(); k = 25.4 if bb.size.Z > 30 else 1.0
print(f"{len(bodies)} named bodies; file size {bb.size.X:.3f} x {bb.size.Y:.3f} x {bb.size.Z:.3f} = {bb.size.X/k:.4f} x {bb.size.Y/k:.4f} x {bb.size.Z/k:.4f} in; all valid: {all(s.is_valid for s in bodies.values())}")
get = lambda p: next(s for n, s in bodies.items() if n.startswith(p + " "))
vol = lambda x, y: sum(s.volume for s in ((x & y).solids() if (x & y) else [])) / k ** 3
S, R, P = get("S-01"), get("R-01"), [get("P-01" + c) for c in "abc"]
from build123d import GeomType
for n, g in (("sun", S), ("planet a", P[0]), ("ring", R)):
    fl = [q for q in g.faces() if q.geom_type not in (GeomType.PLANE, GeomType.CYLINDER, GeomType.CONE)]
    print(f"{n}: {len(fl)} spline flank faces")
bad = 0
for step in range(0, 6):
    ds = step * 20 / 6; dc = ds / 5; dp = -(ds - dc) * 18 / 27
    s = Rot(0, 0, ds) * S; row = []
    for i, p in enumerate(P):
        t = math.radians(120 * i); x, y = .625 * k * math.cos(t), .625 * k * math.sin(t)
        q = Rot(0, 0, dc) * Pos(x, y, 0) * Rot(0, 0, dp) * Pos(-x, -y, 0) * p
        vs, vr = vol(s, q), vol(q, R); bad += (vs > 1e-9) + (vr > 1e-9)
        row.append(f"{vs:.1e}/{vr:.1e} gap {s.distance_to(q)/k:.5f}/{q.distance_to(R)/k:.5f}")
    print(f"sun turned {ds:5.2f} deg, planets a b c, sun/ring overlap in^3: " + " | ".join(row), flush=True)
print("TEETH", "CLEAR" if not bad else f"{bad} OVERLAPS")
if "teeth" not in sys.argv:
    box = {n: s.bounding_box() for n, s in bodies.items()}
    out = []
    for (n1, s1), (n2, s2) in itertools.combinations(bodies.items(), 2):
        b1, b2 = box[n1], box[n2]
        if any(getattr(b1.min, c) > getattr(b2.max, c) or getattr(b2.min, c) > getattr(b1.max, c) for c in "XYZ"): continue
        v = vol(s1, s2)
        if v > 1e-7: out.append((v, n1, n2))
    print("pairs that overlap at all (in^3):"); [print(f"  {v:.2e}  {x}  /  {y}") for v, x, y in sorted(out, reverse=True)]
