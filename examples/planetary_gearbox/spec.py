"""PG23-5 SPEC rev A (2026-12-31): 5:1 planetary gearbox for a NEMA 23 stepper. Single source of truth.
Inches, lbf, in-lbf. Global frame: origin on the gearbox axis at the motor's mounting face, +z toward the output.
Tags: (doc) vendor page or standard, (calc) computed, (est) assumed. Every (est) is listed in OPEN."""
import math

SPEC_REV = "A"
REQUESTER = "the requester (their message, 2026-12-31)"

FUNCTIONS = {
    "F1": "multiply the motor's torque 5:1 and drive the output shaft",
    "F2": "bolt to the face of a NEMA 23 motor and locate its shaft on the gear axis",
    "F3": "carry the turntable's weight, side load and torque on the 1/2 in output shaft",
    "F4": "react the gear and motor torque into whatever the machine is bolted to",
    "F5": "keep grease in and dust out of the gears",
    "F6": "come apart for grease or a worn planet without cutting anything",
}
INHERIT = {}
LOADS = dict(
    motor_peak_inlbf=17.0,          # (doc) their message; a 1.9 N m NEMA 23 is 16.8
    ratio=5.0,
    out_torque_inlbf=85.0,          # (calc) 17 x 5, no loss taken: the high side
    ring_react_inlbf=68.0,          # (calc) 85 - 17
    share=1.25,                     # (est) most loaded planet carries 1.25x its third (sun does not float)
    kv=1.2,                         # (est) dynamic factor, pitch line 79 ft/min at 600 rpm
    table_axial_lbf=25.0,           # (est) turntable plus what sits on it
    side_lbf=25.0,                  # (est) a hand leaning on the shaft tip, any direction
    motor_weight_lbf=2.65,          # (doc) 1.2 kg
    shock_g=5.0,                    # (est) handling bump on the hanging motor
    motor_rpm=600.0, life_h=2000.0, # (est) top speed and running life for the bearings
    sf_target=2.0,
)
QUANTITY = dict(first=4, per_year=0)
PROFILE = ()
VENDOR_STEPS = {}                   # maker's STEP is behind a login (OPEN)

# ---- teeth (calc): Zr = Zs + 2 Zp; (Zs + Zr)/3 = 30, whole; ratio 1 + 72/18 = 5.000 ----
DP, PA = 36.0, 20.0
NS, NP, NR, NPL = 18, 27, 72, 3
THIN = 0.0022                       # (calc) each gear thinned this much at the pitch circle: stack "sun-planet center"
R_ROOT = 0.010                      # (est) root fillet, wire EDM: 0.010 wire cuts R0.006 and up
TIP_CH = 0.008                      # tip chamfer on both faces of sun and planets
FACE = 0.375                        # (calc) contact stress; also exactly two R188 widths
CD = (NS + NP) / (2 * DP)           # 0.6250
RING_OD_R = 1.110                   # (calc) root radius 1.0347 + rim 0.075 = 1.2 tooth depths

# ---- motor: STEPPERONLINE 23HS30-2804S datasheet (doc) ----
MOTOR = dict(pn="23HS30-2804S", vendor="STEPPERONLINE", link="https://files.omc-stepperonline.com/23HS30-2804S_Full_Datasheet.pdf",
             flange=57.3 / 25.4, body=76.5 / 25.4, pitch=47.14 / 25.4, hole=5.2 / 25.4, pilot_d=1.500, pilot_h=1.6 / 25.4,
             shaft_d=0.2500, shaft_len=21 / 25.4, shaft_len_tol=1 / 25.4, d_len=15 / 25.4, d_af=5.85 / 25.4,
             flange_t=0.190, corner_r=0.15, body_notch=0.32)      # flange_t, notch (est): not on the datasheet
BH = MOTOR["pitch"] / 2             # 0.9279: motor holes at (+/-BH, +/-BH), radius 1.3123

# ---- z planes ----
Z = dict(
    pilot_web=(0.0, 0.100), pilot_rim=(0.0, 0.195),
    ring=(0.200, 0.665),
    pin_head=(0.190, 0.250),
    gear=(0.250, 0.625),
    boss=(0.625, 0.665),
    plate=(0.665, 0.915),
    shoulder=(0.915, 0.985),
    brg_lo=(0.985, 1.2975),
    rib=(1.2975, 1.6975),
    brg_hi=(1.6975, 2.0100),
    shim=(2.0100, 2.0220),
    clip=(2.0220, 2.0570), groove=(2.0220, 2.0625),
    ceiling=0.975, front=1.970, boss_top=2.030, shaft_end=3.220,
    keyseat=(2.220, 3.130), key=(2.300, 3.050),
)
R = dict(
    pin=0.625, pin_d=0.2500, pin_head=0.160, cup=0.970, shaft=0.2500, shoulder=0.325, pocket=0.180, pocket_top=0.930,
    rib_bore=0.470, clip_groove=0.234, clip_od=0.300, shim_od=0.375, pilot_id=0.75035, pilot_rim_id=0.980,
    lobe=0.235, hub=0.490, blend=0.340,
)
# ---- housing ----
H = dict(half=1.275, corner=0.360, wall=0.100, neck=0.7225, dome_top=1.240, flange=0.320, front_pilot_r=0.750,
         rib_t=0.080, bay_w=0.375, bay_r=0.180, corner_r=0.120, corner_v=0.180, floor_r=0.085, dome_r=0.120, mid_z=0.920, ch=0.020, rib_ch=0.012)
SCREW = "#10-32"                    # one thread for the whole gearbox: the size that fits a NEMA 23 hole
SCREW_L = 0.500
BRG_OUT, BRG_PLANET = "R8-2RS", "R188-2RS"
KEY = dict(w=0.125, h=0.125, seat=0.070, corner=0.015)      # (doc) ANSI B17.1: 1/8 square key for a 1/2 in shaft

LIMITS = dict(top=None, footprint=None, mass_lb=None)     # none given; reported, not capped
GAPS = {}
KEEP_OPEN = {}
LOCKS = {
    "ratio": (5.0, 1e-9, "their message"),
    "output_shaft_dia": (0.500, 1e-6, "their message"),
}
INTERFACES = {
    "NEMA 23 motor face": dict(body="H-01", holes=[(sx * BH, sy * BH, 0.16, 0.159, (0, 0, 1)) for sx in (-1, 1) for sy in (-1, 1)],
                               min_edge=0.08, ref="STEPPERONLINE 23HS30-2804S datasheet: 47.14 mm square"),
    "output face (same pattern as the motor's)": dict(body="H-01", holes=[(sx * BH, sy * BH, 1.80, 0.159, (0, 0, 1)) for sx in (-1, 1) for sy in (-1, 1)],
                               min_edge=0.08, ref="NEMA 23 pattern carried through"),
}
SCREWS_REAR = ["B-01a", "B-01b", "B-01c", "B-01d"]
_CARR = ["C-01", "C-02a", "C-02b", "C-02c", "P-01a", "P-01b", "P-01c", "C-04a", "C-04a-in", "C-04a-ring"] + \
        [f"P-02{p}{k}{s}" for p in "abc" for k in "12" for s in ("", "-in", "-ring")]
SERVICE = {
    "motor and sun off": dict(moving=["M-01", "M-01s", "S-01"], path=[(0, 0, -1.2)], remove=SCREWS_REAR,
                              why="four screws, then the motor pulls straight back with the sun on its shaft"),
    "pilot ring out": dict(moving=["H-02"], path=[(0, 0, -1.2)], remove=SCREWS_REAR + ["M-01", "M-01s", "S-01"],
                           why="slip fit, comes out the motor side"),
    "carrier and planets out": dict(moving=_CARR, path=[(0, 0, -3.4)],
                                    remove=SCREWS_REAR + ["M-01", "M-01s", "S-01", "H-02", "C-05", "C-06", "C-07"],
                                    why="key, clip and shim off the shaft, then the carrier drops out the motor side with its lower bearing"),
    "upper bearing out": dict(moving=["C-04b", "C-04b-in", "C-04b-ring"], path=[(0, 0, 1.2)], remove=["C-05", "C-06", "C-07"],
                              why="slides off the shaft to the output side"),
}
OPEN = [
    "The motor is not named. Built around a STEPPERONLINE 23HS30-2804S (1.9 N m = 16.8 in-lb, 1/4 in D shaft). Another shaft needs only a new sun bore.",
    "Motor flange thickness 0.19 and body corner notches are (est): they are not on the datasheet and the maker's STEP needs a login. They set the 1/2 in screw length.",
    "Turntable load 25 lbf down and 25 lbf sideways at the shaft tip (est): no weight or size was given.",
    "600 rpm motor top speed and 2,000 h life (est): used for bearing life only.",
    "Backlash about 0.40 deg at the output (calc), a little over one full motor step (0.36). Fine for turning a table, too much for fine indexing under a reversing load: say which.",
    "Allowable contact stress for nitrided 4140 is taken at AGMA grade 1, 150,000 psi (est for this heat treat lot).",
    "Turntable hub: keyed and end-screwed (1/8 x 3/4 key, #10-32 x 1/2 deep in the shaft end). No hub was described.",
    "Static rating of the R188-2RS (84 lbf) and R8 (500 lbf) are from distributor pages: confirm for the brand bought.",
]
_WAIT = "waiting: they could not be asked; built to the given on 2026-12-31"
CHALLENGES = {
    "make_it_at_all": dict(given="make a 5:1 gearbox rather than buy one", who=REQUESTER, owner="assumed",
        cost="7 different made parts; 4 sets of wire-cut gears, 4 five-axis housings: thousands of dollars for 4 (est)",
        alternative="STEPPERONLINE EG23-G5-D8: 5:1, 15 arcmin, 248 lbf-in, $34.09 each (their page, 2026-12-30). Differs: 14 mm output, 8 mm input, 1.89 lb",
        verdict="challenge", answer=_WAIT + ". Worth asking first: it does the job unless the 1/2 in shaft, the size or making it is the point"),
    "quarter_inch_walls": dict(given="1/4 in thick housing walls so it lasts", who=REQUESTER, owner="assumed",
        cost="0.76 lb and 2.85 in square with 0.25 walls round the same insides, against 0.51 lb and 2.55 in",
        alternative="0.100 wall with sixteen 0.080 ribs: 0.51 lb, 2.55 in square, stress SF 59 by FEA. What wears is the teeth (contact SF 1.52) and bearings, not the wall",
        verdict="drop", answer="dropped: they said they 'were going to', and asked for judgment. The want (it lasts) is met where wear happens. " + _WAIT),
    "all_steel_inside": dict(given="everything inside made of steel", who=REQUESTER, owner="assumed",
        cost="steel pilot ring +0.06 lb for a part that carries 0 lbf; steel alone does not give life: plain 4140 teeth reach contact SF 1.21",
        alternative="steel where it is loaded, nitrided where it wears (SF 1.21 to 1.52); aluminum for the pilot ring. Tried 7075 planets: contact SF 0.63, fails",
        verdict="keep", answer="kept for gears, pins, carrier and shaft; not for the motor pilot ring, which only locates"),
    "steel_carrier": dict(given="carrier in steel (part of the all-steel request)", who=REQUESTER, owner="assumed",
        cost="0.047 lb more than a 7075 plate",
        alternative="7075 plate on a steel shaft: -0.047 lb, but adds a joint that must carry 85 in-lb both ways for life",
        verdict="keep", answer="kept: one piece deletes the joint"),
    "motor_17_inlb": dict(given="17 in-lb peak", who=REQUESTER, owner="assumed",
        cost="sets every torque here: 85 in-lb at the output",
        alternative="it is the holding torque of a 1.9 N m (16.8 in-lb) motor; past it the motor slips, so the motor is its own fuse and 1.0x is the real peak. Running torque at 600 rpm is lower",
        verdict="keep", answer="kept as the design load, with 1.25 load share and 1.2 dynamic on top"),
    "half_inch_shaft": dict(given="1/2 in output shaft", who=REQUESTER, owner="lock",
        cost="0.20 lb carrier and shaft, 1.125 bearings, so a 1.44 square neck",
        alternative="3/8 shaft on R6 bearings (0.875 OD) would carry 85 in-lb at 8,200 psi shear, SF 6, and save about 0.1 lb",
        verdict="keep", answer="kept: the turntable hub is presumably made for it"),
    "ratio_5": dict(given="5:1", who=REQUESTER, owner="lock", cost="1.8 deg motor step becomes 0.36 deg at the table",
        alternative="4:1 gives a 24T sun and lower tooth stress; 6:1 a finer step. Neither was asked for, 0 gain shown", verdict="keep", answer="18/27/72 gives exactly 5.000"),
    "nema23_face": dict(given="bolts to the motor's face", who=REQUESTER, owner="lock",
        cost="4 screws at a 1.312 radius fence the ring gear in to 1.11, so 32 DP does not fit and the pitch is 36",
        alternative="an adapter plate frees the size but adds 1 part, 6 screws and about 0.8 in of width", verdict="keep",
        answer="kept. It uses up the motor's only mounting holes, so the output face repeats the NEMA 23 pattern and pilot: whatever held the motor holds the gearbox"),
    "cnc_four": dict(given="CNC machined, about 4 made", who=REQUESTER, owner="lock", cost="2 holdings on an indexed 5-axis per housing",
        alternative="a casting needs a pattern: not before about 50 pieces", verdict="keep", answer="gears follow the same number: wire EDM, no cutter to buy for 4 sets"),
    "pitch_36": dict(given="36 DP teeth", who="Claude, this build", owner="assumed", cost="0 catalog gears at this pitch: a spare is made, not bought",
        alternative="32 DP is stocked but the ring root lands at 1.164, 0.054 past the largest bore the screw holes leave room for (1.110); 40 DP leaves a 0.056 planet rim, under 1.2 tooth depths", verdict="keep",
        answer="teeth are wire cut, so pitch costs nothing"),
    "three_planets": dict(given="3 planets", who="Claude, this build", owner="assumed", cost="28 lbf per mesh at the worst planet",
        alternative="4 planets at 16/24/64: 21 lbf if shared evenly, but 1 more gear, 2 more bearings, 1 more pin and worse sharing with a sun that does not float", verdict="keep", answer="fewest parts that still balance the sun"),
    "turntable_load": dict(given="25 lbf down and 25 lbf sideways at the shaft tip", who="Claude, this build", owner="assumed", cost="sets the bearing spacing, 0.713",
        alternative="the real table weight and diameter; at 2x the side load the upper output bearing still has a static margin of 3.4; the teeth do not see it", verdict="open", answer=_WAIT),
    "tooth_contact": dict(given="sun tooth surface stress", owner="physics", calc="Hertz at the pitch line, 28.3 lbf on 0.375 face, kv 1.2: 98,800 psi against 150,000 (AGMA grade 1 nitrided) = SF 1.52", verdict="keep"),
    "load_share": dict(given="uneven load between planets", owner="physics", calc="sun fixed on the motor shaft, so 1.25x on the worst planet of 3 (est from 0.0010 pin position error)", verdict="keep"),
    "rim_thickness": dict(given="ring gear rim", owner="physics", calc="rim 0.0753 under the root = 1.2 x tooth depth 0.0625; bonded to the housing behind it as well", verdict="keep"),
}
DELETED = {
    "motor adapter plate and its 6 screws": dict(why="1 part, 6 screws, 0.8 in of width: the motor bolts straight to the housing", added_back=False),
    "solid corner columns of the housing": dict(why="0.09 lb: through-tapped 0.32 flanges give 0.31 of thread, so the columns held nothing", added_back=False),
    "second carrier plate": dict(why="1 part and 3 spacers: a 1/4 pin held at one end sees 57 lbf at 0.19 in, SF 14 by FEA", added_back=False),
    "output bearing cover": dict(why="1 part, 4 screws: the bearing's own rubber seal closes the end", added_back=False),
    "ring gear dowels": dict(why="3 pins and 3 match-drilled holes: 3.2 sq in of bond carries 68 in-lb about 75 times over", added_back=False),
    "sun set screw and hub": dict(why="1 screw and 0.2 in of height: the motor's D carries the torque, compound stops it walking", added_back=False),
    "planet pin screws, washers or clips": dict(why="6 parts: a headed pin holds the bearings itself", added_back=False),
    "internal snap rings for the output bearings": dict(why="2 rings, 2 grooves: one rib between the seats stops both bearings", added_back=False),
    "motor pilot register": dict(why="tried 1 fewer part by letting the sun center itself", added_back=True,
                                 broke="screw holes let the motor sit 0.0075 off center; the teeth have only 0.0060 before they bind, so the turned pilot ring came back"),
    "ring gear as its own part": dict(why="tried cutting the teeth in the 6061 housing, saving 0.1 lb and a bond", added_back=True,
                                      broke="tooth contact SF 0.86 in 6061, under 1"),
}
