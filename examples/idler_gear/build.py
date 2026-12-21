"""Example and plugin test: a 58T/32DP idler gear on 2x 6800-2RS between a motor gear and an output gear, with its
stud, spacer, washer, screw, and the two mating gears as simplified space claims.
Numbers come from this folder's spec.py at build time, never retyped; numbers the spec does not give are marked
(est) here and listed in OPEN.
Run:  python3 build.py  (writes ./out/idler_gear/)"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "skills", "ai-gineer", "lib"))
sys.path.insert(1, HERE)                                       # this example's spec.py
from aigineer import *            # noqa
import spec as S                 # the module SPEC: single source of truth

assert S.SPEC_REV == "A", f"built against rev A, spec is {S.SPEC_REV}: re-check the numbers below"
G = S.GEAR["idler_58T"]; GX = S.GEAR["motor_68T"]; GR = S.GEAR["output_64T"]
XX, XY = S.AX["motor"]["xy"]
ZB0, ZB1 = S.Z["band"]                             # gear face band (spec)
F_H, F_S = S.FITS["6800_hous"], S.FITS["6800_stud"]
# Mesh modes: both idler meshes are a power path where slop is fine -> "running" (est: confirm).
# The spec has no mode field; these are applied on top of its centre distances and reported as a proposal.
MODE = {"M1": "running", "M2": "running"}
_EX = {k: mesh_extra(G["DP"], v, S.MESH[k].get("extra")) for k, v in MODE.items()}
EXTRA = {k: v[0] for k, v in _EX.items()}                                # 32 DP: no confirmed value yet
EXTRA_SRC = {k: v[1] for k, v in _EX.items()}                            # "est" until the user confirms
# One idler, two meshes, one tooth thickness: thin it for the tighter mesh (M2), and M1's missing thinning
# is more than covered by its extra centre distance (2 x extra x tan 20 = 0.0014 added backlash).
THIN = min(S.MESH["M1"]["thin_each"], S.MESH["M2"]["thin_each"])
M1_SHORT = (S.MESH["M1"]["thin_each"] - THIN)                                # backlash M1 loses on the idler side
assert backlash_from_extra(EXTRA["M1"]) >= M1_SHORT, "running extra does not cover M1"
# idler moves so both centre distances grow by their extra (motor and output fixed): circle intersection
_C1, _C2 = S.MESH["M1"]["C"] + EXTRA["M1"], S.MESH["M2"]["C"] + EXTRA["M2"]
_ax, _ay = S.AX["motor"]["xy"]; _d = math.hypot(_ax, _ay)
_a = (_C2 ** 2 - _C1 ** 2 + _d ** 2) / (2 * _d); _h = math.sqrt(_C2 ** 2 - _a ** 2)
_cands = [(_a * _ax / _d + s_ * _h * -_ay / _d, _a * _ay / _d + s_ * _h * _ax / _d) for s_ in (1, -1)]
_ix0, _iy0 = S.AX["idler"]["xy"]
IX, IY = min(_cands, key=lambda p: math.hypot(p[0] - _ix0, p[1] - _iy0))   # same side as the spec idler
IDLER_MOVE = (round(IX - _ix0, 5), round(IY - _iy0, 5))

OPEN = [
    f"Mesh modes M1/M2 set to running (est for these meshes). Running extra at {G['DP']} DP: +{EXTRA['M1']:.4f} "
    f"({EXTRA_SRC['M1']}; only 20 DP +0.003 is confirmed, so confirm the {G['DP']} DP value). "
    f"idler moved {IDLER_MOVE} from the spec; teeth thinned {THIN} (M2's value). Add the mode and the new idler xy to the spec.",
    "Hub z and rib r 0.325 are estimates (6800 shoulder dia ~16.5 mm).",
    "C-12 stud here is a stand-in (10 mm g6 seat, shoulder, #4-40 top): the real stud belongs to the housing.",
]

m = Module("idler_gear")
# Givens treated as hypotheses before any part (references/challenge.md). This example's own rows; a module's live in its SPEC.
m.require(challenges={
    "idler_exists": dict(given="a free idler between the motor gear and the output gear", who="the example's author",
                         owner="assumed", cost="one gear, two 6800 bearings, a stud and spacer (~0.1 lb), a third mesh's losses",
                         alternative="a direct mesh saves the ~0.1 lb and 1 mesh, only if the motor can sit at the output centre distance",
                         verdict="open", answer="depends on the surrounding package, which this example does not have"),
    "bearings": dict(given="two 6800-2RS in the idler", who="the example's author", owner="assumed",
                     cost="2 bought parts, 0.040 in of rib between them", alternative="1 wider bearing, or a bushing that adds drag at this rpm",
                     verdict="keep", answer="two narrow bearings resist tilt on a narrow face; a bushing loses efficiency at speed"),
    "pitch": dict(given="32 DP on the idler row", who="the example's author", owner="assumed",
                  cost="finer than 20 DP, so a tighter centre tolerance",
                  alternative="24 DP for a stronger tooth; bending SF is already inside the band at 32 DP", verdict="keep",
                  answer="tooth SF is inside the band at 32 DP"),
    "bearing_speed": dict(given="6800-2RS limiting speed above the idler's top speed", owner="physics",
                          calc="vendor rating (2RS seals) against motor free speed x 68/58; inputs: motor speed from its data sheet",
                          verdict="keep"),
}, deleted={
    "idler hub boss on the housing": dict(why="the stud already locates both inner races; the boss was 1 extra part", added_back=False),
    "separate rib spacer ring": dict(why="the 0.040 in rib is cut into the gear blank, so the ring was a second part", added_back=False),
})
DPI = G["DP"]
# ---------------- C-06 58T idler (7075-T6, wire EDM teeth + CNC hub) ----------------
B = BEARINGS["6800-2RS"]; bore, od, w = B[0], B[1], B[2]
RO6 = (F_H["seat"][0] + F_H["seat"][1]) / 4         # seat radius at mid-limit (doc fit)
ZH0 = ZB0 - 0.112                                    # (est) hub starts below the face band
ZA0, ZA1 = ZH0, ZH0 + w                              # lower 6800
ZR1 = ZA1 + 0.040                                    # rib 0.040 (est)
ZB0b, ZB1b = ZR1, ZR1 + w                            # upper 6800
ZH1 = ZB1b
RRIB, RHUB, RRIM = 0.325, 0.480, G["rr"] - 0.090     # rim 0.090 under the root (est, ~2.9 m)
blank = spur_gear(IX, IY, G["N"], DPI, ZB0, ZB1, thin=THIN, chamfer=0.008,
                  phase_deg=mesh_phase(GX["N"], 0.0, (XX, XY), (IX, IY), G["N"]))
blank = blank - cyl(IX, IY, RRIM, ZB0 - 0.01, ZB1 + 0.01)
web_t = 0.060                                        # (est) web mid-band
zw0 = (ZB0 + ZB1) / 2 - web_t / 2
web = ann(IX, IY, RRIM + 0.005, RHUB - 0.005, zw0, zw0 + web_t)
for i in range(5):                                   # 5 lightening windows, 0.04 corner allowance (EDM/CNC)
    a0 = math.radians(72 * i + 12); a1 = math.radians(72 * i + 60)
    pts = [(IX + r * math.cos(a), IY + r * math.sin(a)) for r in (RHUB + 0.05,) for a in [a0 + (a1 - a0) * k / 8 for k in range(9)]]
    pts += [(IX + (RRIM - 0.05) * math.cos(a), IY + (RRIM - 0.05) * math.sin(a)) for a in [a1 - (a1 - a0) * k / 8 for k in range(9)]]
    web = web - poly_prism(pts, zw0 - 0.01, zw0 + web_t + 0.01)
hub = rev_profile(IX, IY, [(RRIB, ZH0), (RHUB - 0.01, ZH0), (RHUB, ZH0 + 0.01), (RHUB, ZH1 - 0.01), (RHUB - 0.01, ZH1),
                           (RRIB, ZH1)])
hub = hub - cyl(IX, IY, RO6, ZA0 - 0.01, ZA1) - cyl(IX, IY, RO6, ZB0b, ZB1b + 0.01)
idler = blank + web + hub
m.add(Part("C-06", "Idler 58T 32DP", "AL", "wire_edm + cnc_lathe", idler, group="idler", role="mechanism",
           route="industry: hobbed 7075 blank from bar | frc: wire_edm + cnc_lathe AL (vendor)", grade="7075-T6 hard anodise",
           note=(f"Teeth thinned {THIN} at the pitch circle. 6800 seats {F_H['seat'][0]:.5f}-{F_H['seat'][1]:.5f} ({F_H['basis']}), "
                 f"both from one setup, coaxial 0.0005; rib faces 0.040 +/-0.001. Hard anodise after sizing: mask the seats."),
           allow=("C-11a", "C-11b", "C-11a-ring", "C-11b-ring"), drive="idler (free on 2x 6800-2RS)",
           gdt=("A: rib face between the 6800 seats (flat 0.0005)",
                f"B: 6800 seat bores {F_H['seat'][0]:.5f}-{F_H['seat'][1]:.5f} ({F_H['basis']}), coaxial 0.0005 to each other",
                "rib faces 0.040 +/-0.001 why: sets the bearing spacing and axial running gap",
                "teeth: wire EDM profile 0.0005 to B; pitch circle runout 0.001 TIR to B"),
           simple=simple_gear(IX, IY, G["N"], DPI, ZB0, ZB1) + hub))
# ---------------- C-11a/b 6800-2RS (outer race turns with the idler, inner fixed) ----------------
for tag, z0 in (("a", ZA0), ("b", ZB0b)):
    br = bearing(IX, IY, "6800-2RS", z0)
    m.add(Part(f"C-11{tag}", f"6800-2RS {'lower' if tag == 'a' else 'upper'} outer race", "FE", "bought", br["outer"],
               group="idler", vendor=br["vendor"], vpn=br["vpn"], allow=("C-06",), kit=f"6800{tag}", src=br["src"]))
    m.add(Part(f"C-11{tag}-in", f"6800-2RS {'lower' if tag == 'a' else 'upper'} inner race", "FE", "bought", br["inner"],
               group="fixed", vendor=br["vendor"], vpn=br["vpn"], allow=("C-12", "C-12a", "C-12b", "C-11a-in", "C-11b-in"),
               kit=f"6800{tag}", src=br["src"],
               note=f"on the stud {F_S['seat'][0]:.5f}-{F_S['seat'][1]:.5f} ({F_S['basis']})"))
    m.add(Part(f"C-11{tag}-ring", f"6800-2RS {'lower' if tag == 'a' else 'upper'} ball band", "FE", "bought", br["band"],
               group=f"band{tag}", vendor=br["vendor"], vpn=br["vpn"], kit=f"6800{tag}", internal=True, src=br["src"]))
# ---------------- C-12 stud stand-in (4140 HT, lathe + grind), spacer, washer, screw ----------------
RS = (F_S["seat"][0] + F_S["seat"][1]) / 4
stud = rev_profile(IX, IY, [(0, ZH0 - 0.25), (0.27, ZH0 - 0.25), (0.27, ZH0 - 0.10), (0.235, ZH0 - 0.10), (0.235, ZH0 - 0.0),
                            (RS, ZH0), (RS, ZH1 - 0.004), (RS - 0.01, ZH1 + 0.006 - 0.01), (0, ZH1 - 0.004)])
stud = stud - cyl(IX, IY, SCREWS["#4-40"]["tap"] / 2, ZH1 - 0.30, ZH1 + 0.01)
m.add(Part("C-12", "Idler stud 10 mm (stand-in)", "FE", "cnc_lathe", stud, group="fixed", role="structure",
           route="industry: cnc_lathe 4140 | frc: cnc_lathe 4140 (same)", grade="4140 HT",
           gdt=("A: shoulder face", "B: 10 mm seat g6 (0.3931-0.3935), runout 0.0005 to A"),
           note="governor: fit (10 mm g6 bearing seat, catalog bore). Stand-in only: the real stud belongs to the housing. Shoulder 0.235 r under the lower inner race; #4-40 tapped 0.30 (#43 drill).",
           allow=("C-11a-in", "C-11b-in", "C-12a", "C-12b", "C-12c")))
m.add(Part("C-12a", "Inner race spacer 0.040", "FE", "cnc_lathe", washer(IX, IY, 0.235, RS + 0.001, ZA1, ZB0b), group="fixed", role="structure",
           route="industry: stamped shim | frc: cnc_lathe or COTS shim",
           grade="4140 HT ground faces", note="governor: fit (length = rib width). length 0.0400 +0/-0.0005 = rib width: the clamp loads the inner races only",
           allow=("C-11a-in", "C-11b-in", "C-12")))
m.add(Part("C-12b", "Clamp washer 0.47 OD x 0.03", "FE", "cnc_lathe",
           washer(IX, IY, 0.235, SCREWS["#4-40"]["close"] / 2, ZH1, ZH1 + 0.03), group="fixed", grade="alloy steel",
           role="structure", note="governor: catalog size (#4-40 clamp washer)",
           route="industry: stamped | frc: COTS washer or lathe",
           allow=("C-11b-in", "C-12", "C-12c")))
L, eng = stock_length(0.03, "#4-40", into="fe")
m.add(Part("C-12c", f"Screw #4-40 x {L} BHCS", "FE", "bought", screw(IX, IY, ZH1 + 0.03, "#4-40", L), group="fixed",
           vendor="McMaster-Carr", vpn=f"#4-40 x {L} button head ASME B18.3 (pick PN)", src="catalog McMaster-Carr ASME B18.3 BHCS", note=f"engagement {eng:.3f}; Loctite 243",
           allow=("C-12", "C-12b")))
# ---------------- designed running gaps (bearing-located, bearing-located gaps of 0.03 and up) ----------------
m.running_gap(["C-06", "C-11a", "C-11b"], ["C-11a-in", "C-11b-in", "C-12", "C-12a", "C-12b"], 0.03,
              "idler and its outer races turn on the 6800s; radial gap set by the bearing, axial by the ground spacer")
# ---------------- mating gears as simplified space claims  ----------------
RX, RY = 0.0, 0.0                                   # output gear on the origin (spec)
m.add(Part("SC-IN", "Input gear 68T 32DP space claim", "SC", "bought", simple_gear(XX, XY, GX["N"], GX["DP"], ZB0, ZB1), group="motor",
           allow=("C-06",), note="simplified disk: mesh partner M1"))
m.add(Part("SC-OUT", "Output gear 64T 32DP space claim", "SC", "bought", simple_gear(RX, RY, GR["N"], GR["DP"], ZB0, ZB1), group="output",
           allow=("C-06",), note="simplified disk: mesh partner M2"))

if __name__ == "__main__":
    root, mr, chk, changed = m.export(os.path.join(HERE, "out"), simple=True)
    cd1 = math.hypot(IX - XX, IY - XY); cd2 = math.hypot(IX - RX, IY - RY)
    from aigineer.render import render
    render(m, os.path.join(root, "C-06_closeup.png"), only=["C-06", "C-11a", "C-11b", "C-12", "C-12a", "C-12b", "C-12c"], elev=35)
    write_spec_variables({"idler_x": IX, "idler_y": IY, "band_z0": ZB0, "band_z1": ZB1, "idler_N": (G["N"], None),
                          "idler_DP": (G["DP"], None), "cd_M1": S.MESH["M1"]["C"], "cd_M2": S.MESH["M2"]["C"]},
                         os.path.join(root, "spec_variables.fs"), "Idler spec variables")
    print("written", root)
    print("C-06 mass lb", next(r["mass_lb"] for r in mr["parts"] if r["pn"] == "C-06"), "| group", mr["mass_lb"], "CG", mr["cg"])
    print(f"CD M1 {cd1:.5f} (spec {S.MESH['M1']['C']} + {EXTRA['M1']:.5f} running), M2 {cd2:.5f} (spec {S.MESH['M2']['C']} + {EXTRA['M2']:.5f})")
    print("idler move", IDLER_MOVE, "thin", THIN, "M1 short", M1_SHORT, "added by CD", round(backlash_from_extra(EXTRA['M1']), 5))
    print("problems", len(chk)); [print(" ", c) for c in chk]
    q = m.quality() if hasattr(m, "quality") else {}
    fails = {pn: [x for x in v if not x.startswith("REVIEW")] for pn, v in (q or {}).items()}
    fails = {pn: v for pn, v in fails.items() if v}
    print("quality fails", sum(len(v) for v in fails.values())); [print(" ", pn, x) for pn, v in fails.items() for x in v]
    print("changed", changed)
    with open(os.path.join(root, "report.md"), "a") as f:
        f.write(f"\nCentre distances (running mode): M1 {cd1:.5f} (spec {S.MESH['M1']['C']}), M2 {cd2:.5f} (spec {S.MESH['M2']['C']})\n\nOpen:\n")
        f.writelines(f"- {o}\n" for o in OPEN)
