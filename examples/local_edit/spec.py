"""Pin saddle, rev B: one printed part that holds a 3/8 pin between two cheeks. Made up, to show a local edit. Inches, origin at the
middle of the mounting face, z up. (doc) given, (calc) worked out, (est) assumed."""
FUNCTIONS = {"F1": "holds a 3/8 pin square to the mounting face"}
LOADS = dict(pin_lbf=40)                                 # (est) pull on the pin, straight up
BASE = dict(x=3.2, y=1.6, h=0.35)                        # (doc)
CHEEK = dict(inner=0.50, t=0.60, top=1.55)               # (doc) inside faces at x = +/-0.50
PIN = dict(d=0.380, z=1.05)                              # (doc) 3/8 pin, 0.005 clearance
HOLE = dict(d=0.201, x=1.38, y=0.55)                     # (doc) 1/4-20 tap drill, four
EDGE = 0.03                                              # (doc)
# rev B to C: less resin in the cheeks. A pocket in each, open at the back (y = -0.80), nothing on the outside or the pin bore
RELIEF = {
    "left": dict(depth=0.90, w=0.30, r=0.06, z0=0.12, z1=0.70),      # (calc) depth from the back face
    "right": dict(depth=0.90, w=0.30, r=0.06, z0=0.12, z1=0.70),
}
EDIT = {
    "RELIEF.left.depth": dict(unit="in", least=0.20, most=1.30, why="leaves 0.30 of wall at the front face"),
    "RELIEF.right.depth": dict(unit="in", least=0.20, most=1.30, why="leaves 0.30 of wall at the front face"),
}
CHANGE = dict(
    part="S-01", asked="less resin in the two thick cheeks", by="example",
    base=dict(file="accepted/S-01_rev_B.step", sha256="bd27f81cb635e5acc4669df8bbf186ed3e88d1b7977193062c276843e14bcddf"),
    may_cut={"left cheek": (-1.02, -0.58, -0.81, 0.60, 0.08, 0.75), "right cheek": (0.58, 1.02, -0.81, 0.60, 0.08, 0.75)},
    opens={"back of the left cheek": (-1.02, -0.58, -0.81, -0.79, 0.08, 0.75), "back of the right cheek": (0.58, 1.02, -0.81, -0.79, 0.08, 0.75)},
    keep={"around the pin": (-1.2, 1.2, -0.40, 0.40, 0.80, 1.56)},
)
CHALLENGES = {
    "solid cheeks": dict(given="cheeks solid, 0.60 thick", who="example", owner="inherited", cost="1.9 in^3 of 4.7", alternative="a pocket in each, 0.3 in^3 less", verdict="keep", answer="example"),
}
DELETED = {"pocket through the outside faces": dict(why="opens 0.5 sq in of the face people see")}
SPEC_REV = "C"
