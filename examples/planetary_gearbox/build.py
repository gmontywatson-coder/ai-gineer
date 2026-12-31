"""PG23-5: 5:1 planetary gearbox for a NEMA 23 stepper.
  python build.py package    plain stand-ins: layout, sweeps, gaps, meshes, mass
  python build.py check      detailed parts, working check
  python build.py export     full export, the one that counts"""
import functools, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("AIGINEER_LIB", os.path.join(HERE, "..", "..", "skills", "ai-gineer", "lib")))
sys.path.insert(1, HERE)
os.chdir(HERE)
from aigineer import *            # noqa
from aigineer import strength, gearcheck, stress
from aigineer.joints import Check
from build123d import Rot
import spec as S
import sec_gears as G, sec_output as O, sec_housing as H, sec_motor as M
assert S.SPEC_REV == "A"

# The core and the case of the nitrided gears given as one grade, with the lower of the published contact limits (the library's own "nitrided"
# row is a typical value and higher).
NIT = "4140 HT, gas nitrided 0.010 case"
strength.YIELD_PSI[NIT] = 95e3; strength.E_PSI[NIT] = 29.7e6; stress.POISSON[NIT] = 0.29
gearcheck.CONTACT_PSI[NIT] = 150e3       # AGMA grade 1, nitrided through-hardened steel (doc, OPEN)
HT = "4140 HT 28-32 HRC"
L, Z, R = S.LOADS, S.Z, S.R
F_SEAT = "+0.0005/-0.0000"


def loads():
    """Everything the checks need, worked from the SPEC once."""
    T = L["motor_peak_inlbf"]; rp = S.NS / (2 * S.DP)
    d = dict(Wt=T / rp / S.NPL, Wt_max=T / rp / S.NPL * L["share"])
    d["pin"] = 2 * d["Wt_max"]                                             # planet pushes its pin with both meshes
    zu, zl = sum(Z["brg_hi"]) / 2, sum(Z["brg_lo"]) / 2
    a, b = Z["shaft_end"] - zu, zu - zl
    d.update(R_hi=L["side_lbf"] * (1 + a / b), R_lo=L["side_lbf"] * a / b, over=a, span=b)
    d["shock"] = L["motor_weight_lbf"] * L["shock_g"]
    d["shock_arm"] = S.MOTOR["body"] / 2
    return d


D = loads()


def meshes(m, pns=True):
    zg, zr = Z["gear"], Z["ring"]; T = L["motor_peak_inlbf"] / S.NPL * L["share"]
    for k, p in enumerate("abc"):
        a = math.radians(120 * k); c = (R["pin"] * math.cos(a), R["pin"] * math.sin(a), 0)
        m.mesh(mesh(f"sun to planet {p}", S.NS, S.NP, S.DP, ((0, 0, 0), c), T, NIT, NIT, z1=zg, z2=zg, mode="precise", kv=L["kv"],
                    src="SPEC LOADS: 17 in-lb over 3 planets x 1.25 share"), pns=("S-01", f"P-01{p}"))
        m.mesh(mesh(f"planet {p} to ring", S.NP, S.NR, S.DP, (c, (0, 0, 0)), T * S.NP / S.NS, NIT, HT, z1=zg, z2=zr, mode="precise", kv=L["kv"],
                    internal=True), pns=(f"P-01{p}", "R-01"))


def stacks(m):
    f = 1 / (2 * math.tan(math.radians(S.PA)))
    j = 2 * S.THIN
    pil_hi = (R["pilot_id"] * 2 + 0.0004 - (S.MOTOR["pilot_d"] - 0.05 / 25.4)) / 2
    m.stack(stack("sun-planet center distance", [
        Dim("carrier pin hole to journal axis", S.CD, 0.0010, process="cnc_lathe", part="C-01", src="journal and holes finished in one mill-turn setup"),
        Dim("output bearing play and fit", 0.0, 0.0004, fixed=True, src="R8 normal clearance, half (est)"),
        Dim("bearing seat to ring seat, one boring setup", 0.0, 0.0005, process="cnc_mill_3p2", part="H-01"),
        Dim("pilot ring slip in the ring seat", 0.0, 0.0005, process="cnc_lathe", part="H-02"),
        Dim("motor pilot in the pilot ring", 0.0, pil_hi, fixed=True, src="pilot 38.10 +0/-0.05 mm (datasheet) in 1.5007 +/-0.0004"),
        Dim("motor shaft runout to its pilot", 0.0, 0.0010, fixed=True, src="(est) not on the datasheet"),
        Dim("sun bore on the motor shaft", 0.0, 0.0005, fixed=True, src="bore 0.2501 to 0.2505 on 0.2495 to 0.2500"),
        Dim("planet bearing play and pin fit", 0.0, 0.0004, fixed=True, src="R188 normal clearance, half (est)")],
        need=(S.CD - j * f, S.CD + (0.0090 - j) * f), why=f"low side: teeth bind when {j:.4f} of backlash is used up; high side: backlash stays under 0.0090"))
    m.stack(stack("planet-ring center distance", [
        Dim("carrier pin hole to journal axis (ring mesh)", S.CD, 0.0010, process="cnc_lathe", part="C-01"),
        Dim("output bearing play and fit", 0.0, 0.0004, fixed=True, src="R8 normal clearance, half (est)"),
        Dim("bearing seat to ring seat, one boring setup (ring mesh)", 0.0, 0.0005, process="cnc_mill_3p2", part="H-01"),
        Dim("ring gear in its bond gap", 0.0, 0.0010, process="wire_edm", part="R-01", src="0.0010 to 0.0020 diametral gap for the compound"),
        Dim("planet bearing play and pin fit", 0.0, 0.0004, fixed=True, src="R188 normal clearance, half (est)")],
        need=(S.CD - j * f, S.CD + (0.0090 - j) * f), why="same band, the other way round"))
    m.stack(stack("gap left for the end-play shim", [
        Dim("shaft shoulder to far wall of clip groove", Z["groove"][1] - Z["shoulder"][1], 0.0030, process="cnc_lathe", part="C-01"),
        Dim("lower R8 width", 0.3125, lo=-0.005, hi=0.0, sign=-1, fixed=True, src="ABMA ring width tolerance"),
        Dim("upper R8 width", 0.3125, lo=-0.005, hi=0.0, sign=-1, fixed=True, src="ABMA ring width tolerance"),
        Dim("housing rib between the seats", Z["rib"][1] - Z["rib"][0], 0.0050, sign=-1, process="cnc_mill_3p2", part="H-01"),
        Dim("clip thickness", 0.035, 0.002, sign=-1, fixed=True, src="Rotor Clip SH-50"),
        ], need=(0.004, 0.040), why="this is the gap the shim fills: stock 1/2 x 3/4 shims run from 0.001 up, so pick (gap - 0.003), one shim or two, for 0.002 to 0.005 of play"))
    m.stack(stack("carrier to housing ceiling gap", [
        Dim("ceiling above the motor face", Z["ceiling"], 0.005, process="cnc_mill_3p2", part="H-01"),
        Dim("lower rib face above the motor face", Z["rib"][0], 0.005, sign=-1, process="cnc_mill_3p2", part="H-01"),
        Dim("lower R8 width (gap)", 0.3125, lo=-0.005, hi=0.0, fixed=True, src="ABMA"),
        Dim("shoulder height above the plate", Z["shoulder"][1] - Z["plate"][1], 0.005, process="cnc_lathe", part="C-01")],
        need=(0.030, 0.090), why="moving parts keep 0.030"))
    m.stack(stack("motor shaft tip to carrier pocket", [
        Dim("pocket floor above the plate face", R["pocket_top"] - Z["plate"][1], 0.005, process="cnc_lathe", part="C-01"),
        Dim("shoulder height above the plate (tip)", Z["shoulder"][1] - Z["plate"][1], 0.005, sign=-1, process="cnc_lathe", part="C-01"),
        Dim("lower rib face above the motor face (tip)", Z["rib"][0], 0.005, process="cnc_mill_3p2", part="H-01"),
        Dim("lower R8 width (tip)", 0.3125, lo=-0.005, hi=0.0, sign=-1, fixed=True, src="ABMA"),
        Dim("motor shaft length", S.MOTOR["shaft_len"], S.MOTOR["shaft_len_tol"], sign=-1, fixed=True, src="21 +/-1 mm (datasheet)")],
        need=(0.020, 0.190), why="the shaft never touches bottom on the carrier"))


def _chk(name, kind, lines, sf_, need=2.0, note=""):
    c = Check(name, kind); c.lines = list(lines); c.values["sf"] = sf_
    if sf_ < 1: c.fails.append(f"{name}: SF {sf_:.2f} under 1")
    elif sf_ < need: c.reviews.append(f"{name}: SF {sf_:.2f} under {need:g} {note}")
    return c


def joints(m):
    e_rear = S.SCREW_L - S.MOTOR["flange_t"]
    arm = D["shock_arm"]; pt = 2 * S.BH
    ten = D["shock"] * arm / pt * 2 + D["shock"]
    m.joint(bolt_joint("motor to gearbox", "#10-32", "alloy SHCS", n=4, into="6061-T6", engage=e_rear,
                       shear=L["motor_peak_inlbf"] / (S.BH * math.sqrt(2)) + D["shock"], tension=ten, mu=0.15, lube="threadlocker",
                       src=f"17 in-lb and a {D['shock']:.1f} lbf bump on the motor {arm:.2f} in behind the joint; mu 0.15 anodized"))
    M_ = L["side_lbf"] * (Z["shaft_end"] - Z["front"]) + D["shock"] * (Z["front"] + arm)
    m.joint(bolt_joint("gearbox to the machine (output face)", "#10-32", "alloy SHCS", n=4, into="6061-T6", engage=0.32,
                       shear=L["out_torque_inlbf"] / (S.BH * math.sqrt(2)) + L["side_lbf"] + D["shock"], tension=M_ / pt * 2 + L["table_axial_lbf"], mu=0.15,
                       lube="threadlocker", src="85 in-lb, side load at the shaft tip and the motor bump together"))
    # planet bearings: planet speed on its pin = (motor - carrier) x Zs/Zp
    n = L["motor_rpm"]; nc = n / 5; npin = (n - nc) * S.NS / S.NP
    m.joint(bearing_life("planet R188-2RS, each of two", C=186, C0=84, Fr=D["pin"] / 2, rpm=npin, need_h=L["life_h"],
                         src="Bearings Canada R188-2RS page: C 186, C0 84 lbf"))
    m.joint(bearing_life("output R8-2RS, upper", C=885, C0=500, Fr=D["R_hi"], Fa=L["table_axial_lbf"], rpm=nc, need_h=L["life_h"],
                         src="National Precision Bearing R8: C 885, C0 500 lbf (McMaster lists C 1,140 for its R8-2RS). Size set by the 1/2 in shaft"))
    m.joint(bearing_life("output R8-2RS, lower", C=885, C0=500, Fr=D["R_lo"], rpm=nc, need_h=L["life_h"], src="same bearing"))
    A = 2 * math.pi * S.RING_OD_R * (Z["ring"][1] - Z["ring"][0]); tau = 1500.0
    m.joint(_chk("ring gear bonded in the housing", "bonded joint", [
        f"torque {L['ring_react_inlbf']:.0f} in-lb = {L['ring_react_inlbf'] / S.RING_OD_R:.0f} lbf at the bond; area {A:.2f} in^2, {tau:,.0f} psi shear on aluminum "
        f"(est, about 40% of the maker's steel value for a 638-type compound): SF {tau * A * S.RING_OD_R / L['ring_react_inlbf']:.0f}",
        "the housing shoulder and the pilot ring trap it endways as well"], tau * A * S.RING_OD_R / L["ring_react_inlbf"]))
    ln = Z["key"][1] - Z["key"][0]; Fk = L["out_torque_inlbf"] / R["shaft"]; pb = Fk / (ln * (S.KEY["h"] - S.KEY["seat"]))
    m.joint(_chk("output key 1/8 x 1/8 x 3/4", "keyed joint", [f"{Fk:.0f} lbf at the shaft surface; bearing on the hub side {pb:,.0f} psi, key shear "
                 f"{Fk / (ln * S.KEY['w']):,.0f} psi; 1018 key 53,000 yield: SF {53e3 / pb:.1f} bearing"], 53e3 / pb))
    r = S.MOTOR["shaft_d"] / 2; fl = S.MOTOR["d_af"] - r; h = math.sqrt(r * r - fl * fl); face = S.FACE
    p = 3 * L["motor_peak_inlbf"] / (h * h * face)
    m.joint(_chk("sun on the motor's D shaft", "D-bore joint", [f"17 in-lb on half the {2 * h:.3f} flat over {face} in: peak {p:,.0f} psi (load falling to zero at the middle); "
                 f"shaft taken at 60,000 yield (est): SF {60e3 / p:.1f}, with no help from the 641 compound that holds the sun endways"], 60e3 / p))
    m.joint(_chk("planet pin press in the carrier", "press fit", [f"0.0006 mean interference on 1/4 x {Z['plate'][1] - Z['boss'][0] - 0.01:.2f} long, steel in steel: about "
                 f"{0.0006 / 0.25 * 29.7e6 / 2 * (1 - 0.25):,.0f} psi, push-out about {0.0006 / 0.25 * 29.7e6 / 2 * .75 * math.pi * .25 * .28 * .12:,.0f} lbf (mu 0.12, est). "
                 "Spur teeth push nothing endways, so 10 lbf is a generous demand"], 0.0006 / 0.25 * 29.7e6 / 2 * .75 * math.pi * .25 * .28 * .12 / 10))


def structure_fea(m):
    """The two load paths on the real shapes. Loads are uniform pressures on faces, which is all stress.fea takes, so torque goes in as
    couples: at the pins for the carrier, at the motor screws for the housing (farther from the mount than the ring seat: the harsher way)."""
    from aigineer.stress import fea, cylinder
    import feafast; feafast.on()
    from build123d import Pos
    # --- housing, held by its four output-face threads
    rt = SCREWS[S.SCREW]["tap"] / 2; hb = m.get("H-01").shape
    def tap(sx, sy, front):
        c = cylinder((sx * S.BH, sy * S.BH, 0), (0, 0, 1), rt)
        f = lambda s: c(s) and ((s["lo"][2] > 1.0) == front)
        f.desc = f"{'output' if front else 'motor'} thread at {sx},{sy}"
        return f
    od = BEARINGS[S.BRG_OUT][1] / 2 + 0.0002
    def seat(hi):
        c = cylinder((0, 0, 0), (0, 0, 1), od)
        f = lambda s: c(s) and ((s["lo"][2] > 1.5) == hi); f.desc = "upper seat" if hi else "lower seat"; return f
    rib = lambda s: abs(s["lo"][2] - Z["rib"][1]) < 1e-3 and abs(s["hi"][2] - Z["rib"][1]) < 1e-3
    rib.desc = "rib face under the upper bearing"
    rr = S.BH * math.sqrt(2); Ft = L["out_torque_inlbf"] / (4 * rr)
    lo = [(seat(True), (D["R_hi"], 0, 0)), (seat(False), (-D["R_lo"], 0, 0)), (rib, (0, 0, -L["table_axial_lbf"]))]
    for sx in (-1, 1):
        for sy in (-1, 1):
            ax = -sx * D["shock"] * D["shock_arm"] / (2 * S.BH) / 2
            lo.append((tap(sx, sy, False), (-sy * S.BH / rr * Ft + D["shock"] / 4, sx * S.BH / rr * Ft, ax)))
    rh = fea(hb, "6061-T6", [tap(sx, sy, True) for sx in (-1, 1) for sy in (-1, 1)], lo, lc=0.25)
    rh.apply(m.get("H-01"))
    # --- carrier and shaft with the pins in place. The turntable's key pushes one wall of the keyseat, its hub pushes back on the
    # shaft (together the 85 in-lb couple), and a hand leans on the shaft end; the planets hold the pins. The two output bearings are left out,
    # so the side load bends the whole part from the pins up: harsher than real.
    c = m.get("C-01").shape
    for p in "abc":
        c = c + m.get(f"C-02{p}").shape
    c = c.solids()[0]
    kr = S.KEY["w"] / 2 + 0.0005
    wall = lambda s: s["type"] == "Plane" and abs(s["c"][0] - kr) < 1e-3 and s["lo"][2] > Z["keyseat"][0] - .01 and abs(s["hi"][0] - s["lo"][0]) < 1e-3
    wall.desc = "keyseat wall the key pushes"
    cy = cylinder((0, 0, 0), (0, 0, 1), R["shaft"])
    hub = lambda s: cy(s) and s["lo"][2] > Z["groove"][1] - 0.01
    hub.desc = "shaft beyond the clip"
    seat_mid = (R["shaft"] - S.KEY["seat"] + S.KEY["corner"] + math.sqrt(R["shaft"] ** 2 - kr ** 2)) / 2
    F = L["out_torque_inlbf"] / seat_mid
    hold = [cylinder((R["pin"] * math.cos(math.radians(120 * k)), R["pin"] * math.sin(math.radians(120 * k)), 0), (0, 0, 1), R["pin_d"] / 2) for k in range(3)]
    ds = 2 * R["shaft"]                                          # by hand at the keyseat: end-milled seat, stress raiser 3.0 in torsion, 2.2 in bending
    hand = math.sqrt((2.2 * L["side_lbf"] * 0.6 * 32 / (math.pi * ds ** 3)) ** 2 + 3 * (3.0 * L["out_torque_inlbf"] * 16 / (math.pi * ds ** 3)) ** 2)
    rc = fea(c, HT, hold, [(wall, (F, 0, 0)), (hub, (-F, L["side_lbf"], 0))], lc=0.07, hand=hand)
    rc.apply(m.get("C-01"))
    # --- planet pin, held in its hole in the carrier (a collar of the carrier's own size stands in for it), pushed by the planet's bearings
    q = (m.get("C-02a").shape + ann(R["pin"], 0, R["lobe"], R["pin_d"] / 2 - 0.0005, *Z["plate"]) + ann(R["pin"], 0, R["pin_head"], R["pin_d"] / 2 - 0.0005, Z["boss"][0], Z["plate"][0] + 0.01)).solids()[0]
    bare = cylinder((R["pin"], 0, 0), (0, 0, 1), R["pin_d"] / 2)
    span = lambda s: bare(s) and s["hi"][2] < Z["boss"][0] + 0.01
    span.desc = "pin under the two planet bearings"
    pm = D["pin"] * ((Z["gear"][1] - Z["gear"][0]) / 2)
    for p in "abc":
        if p == "a":
            rp = fea(q, HT, [cylinder((R["pin"], 0, 0), (0, 0, 1), R["lobe"])], [(span, (0, D["pin"], 0))], lc=0.05, hand=tube_bending_stress(pm, R["pin_d"]))
        rp.apply(m.get(f"C-02{p}"))
    return rh, rc, rp


def build(m):
    link = "STEPPERONLINE 23HS30-2804S datasheet"
    m.add(Part("M-01", "Motor body 23HS30-2804S space claim", "SC", "bought", M.motor_body(), group="fixed", component="motor", vendor=S.MOTOR["vendor"], vpn=S.MOTOR["pn"],
               note=f"1.9 N m, 1.2 kg (weight not counted). From the {link}; flange thickness and corner notches est", allow=("H-02",), kit="motor", tol=0.002))
    m.add(Part("M-01s", "Motor shaft 1/4 D space claim", "SC", "bought", M.motor_shaft(), group="sun", component="motor", vendor=S.MOTOR["vendor"], vpn=S.MOTOR["pn"],
               note="0.2500 +0/-0.0005, 5.85 mm over the flat, 21 +/-1 mm long. Used as made", kit="motor", tol=0.002, allow=("S-01",)))
    # --- housing
    hp = H.housing()
    m.add(Part("H-01", "Ribbed housing", "AL", "cnc_mill_3p2", hp, role="structure", grade="6061-T6, clear anodize type II (mask bores, seats and threads)",
               route="cnc_mill_3p2 6061-T6 billet: 2.75 x 2.75 x 2.25, two holdings on an indexed 5-axis for 4 off; a casting pattern costs more than four billets",
               tool_axes=((0, 0, 1), (1, 0, 0), (0, 1, 0)), qty=1,
               note="governor: fit (R8 seats, ring seat, NEMA 23 pattern) and 0.10 machined wall; sixteen 0.080 ribs tie flange to flange. Slots cut from the four sides: rough with a "
                    "5/16 end mill, finish with a 1/8 ball where the outer slots end R0.085, a 3/16 ball in the middle ones, R0.120: the dome is steep to these tools, so its corners against the ribs are the tool's "
                    "own radius. The middle slots start above the ring gear, where they are deep enough for that tool; corners R0.120 and R0.180; one tangent dome over the carrier. Bearing seats and ring seat bored in one setup from the motor side "
                    "except the upper R8 seat, indicated to the lower one. Seat corners R0.010 max",
               allow=("R-01", "H-02", "C-04a", "C-04b", "B-01a", "B-01b", "B-01c", "B-01d"), load="inner_rotating",
               gdt=("A: motor mounting face, flat 0.002 (fit: seals on the motor flange)",
                    f"B: ring seat bore 2.2210 to 2.2216 (slip fit: compound gap for the ring gear, close on the pilot ring; stack: sun-planet center distance)",
                    f"C: lower R8 seat bore 1.1250 {F_SEAT} (bearing slip fit, ring does not turn), runout 0.0010 |B|",
                    f"upper R8 seat bore 1.1250 {F_SEAT} (bearing slip fit), runout 0.0015 |C| (fit: R8 pair in line)",
                    f"rib between the seats {Z['rib'][1] - Z['rib'][0]:.4f} +/-0.0050 (stack: gap for the shim)",
                    "output pilot 1.500 +0.000/-0.002 (fit: same register as the motor's), runout 0.003 |C|",
                    "4x #10-32 thru, each face, position dia 0.010 (fit: 0.205 clearance holes) |A|B|")))
    m.add(Part("H-02", "Motor pilot ring", "AL", "cnc_lathe", H.pilot_ring(), role="structure", grade="6061-T6, as machined",
               route="cnc_lathe 6061 bar, one chucking, 4 off",
               note="governor: fit (centers the motor's 1.500 pilot in the same bore that holds the ring gear). Also shuts the open end so grease stays in",
               allow=("R-01",),
               gdt=("A: face to the motor", "B: OD 2.2206 to 2.2210 (slip fit in the ring seat; stack: sun-planet center distance)", "bore 1.5007 +/-0.0004 (fit: motor pilot 1.498 to 1.500), runout 0.0010 |B| (stack: sun-planet center distance) why: half the slack between sun and planets sits in this one fit")))
    m.add(Part("R-01", "Ring gear 72T 36DP internal", "FE", "wire_edm + cnc_lathe", H.ring_blank(), detail=H.ring_gear, role="mechanism", group="fixed",
               grade="4140 HT 28-32 HRC, black oxide on faces only",
               route="wire_edm + cnc_lathe 4140 HT: turn the blank, wire-cut the teeth, 4 off (stack two to a cut); no hob or shaper cutter to buy",
               drive="bonded in the housing seat (638-type compound), reacts 68 in-lb",
               note=f"teeth: 20 deg full depth, spaces {S.THIN} wide at the pitch circle, root R{S.R_ROOT}", simple=H.ring_blank(),
               gdt=("A: face on the housing shoulder", "B: OD 2.2200 +0.0000/-0.0004 (slip fit, bonded)", "teeth: runout 0.0010 |B| (stack: planet-ring center distance)")))
    # --- sun and planets
    zg = Z["gear"]
    m.add(Part("S-01", "Sun pinion 18T 36DP", "FE", "wire_edm", cyl(0, 0, 10 / S.DP, *zg) - cyl(0, 0, 0.12515, zg[0] - .01, zg[1] + .01), detail=G.sun, group="sun", role="mechanism",
               grade="4140 HT, gas nitrided 0.010 case (mask the bore), no other finish: raw", route="wire_edm 4140 HT plate with two skim passes: teeth and D bore in one cut, 4 off",
               drive="D bore on the motor's D shaft", simple=cyl(0, 0, 10 / S.DP, *zg) - cyl(0, 0, 0.126, zg[0] - .01, zg[1] + .01),
               note="held endways with 641 (medium strength: comes off with a puller). Wire over-travel at the two D corners clears the shaft's sharp edges",
               gdt=("A: D bore 0.2503 +/-0.0002 (slip fit on 0.2500 +0/-0.0005) why: sun eccentricity comes straight off the backlash; the wire holds it free", "across the flat 0.2306 +0.0060/-0.0000 (fit: shaft flat 5.85 +/-0.15 mm: measure the motor, cut to suit)",
                    "teeth: runout 0.0008 |A| (same wire cut)")))
    for k, p in enumerate("abc"):
        a = math.radians(120 * k); x, y = R["pin"] * math.cos(a), R["pin"] * math.sin(a)
        disk = ann(x, y, S.NP / (2 * S.DP) + 1 / S.DP, 0.2498, *zg)
        m.add(Part(f"P-01{p}", f"Planet gear 27T 36DP", "FE", "wire_edm", disk, detail=functools.partial(G.planet_at, k), group=f"planet {p}", role="mechanism",
                   grade="4140 HT, gas nitrided 0.010 case (mask the bore), no other finish: raw", route="wire_edm 4140 HT plate with two skim passes: teeth and bearing bore in one cut, 12 off, stacked",
                   drive="idler (free on 2x R188-2RS)", load="outer_rotating", simple=disk,
                   note="bearings pressed flush with both faces; teeth cut 0.0004 under per flank for nitride growth",
                   allow=(f"P-02{p}1", f"P-02{p}2"),
                   gdt=("A: bearing bore 0.4994 to 0.4998 (housing_rotating press: the outer rings turn with the gear)", "teeth: runout 0.0008 |A| (same wire cut)",
                        "width 0.3750 +0.0000/-0.0020 (fit: two 0.1875 bearings flush)")))
        for n, z0 in enumerate((zg[0], zg[0] + 0.1875), 1):
            b = bearing(x, y, S.BRG_PLANET, z0); pn = f"P-02{p}{n}"; o = f"P-02{p}{3 - n}"; cat = "catalog Fast Eddy Bearings R188-2RS (also McMaster R188-2Z 57155K376)"
            m.add(Part(pn, "R188-2RS outer race", "FE", "bought", b["outer"], group=f"planet {p}", kit=pn, vendor=b["vendor"], vpn=b["vpn"], src=cat, allow=(o,), tol=0.0002))
            m.add(Part(pn + "-in", "R188-2RS inner race", "FE", "bought", b["inner"], group="carrier", kit=pn, vendor=b["vendor"], vpn=b["vpn"], src=cat,
                       allow=(f"C-02{p}", "C-01", o + "-in"), tol=0.0002))
            m.add(Part(pn + "-ring", "R188-2RS ball band", "FE", "bought", b["band"], group=f"band {pn}", kit=pn, internal=True, vendor=b["vendor"], vpn=b["vpn"], src=cat))
            m.running_gap([pn], [o + "-in"], 0.02, "two bearings side by side on one pin: race lands stand apart as made")
    # --- carrier, pins, shaft hardware
    m.add(Part("C-01", "Carrier and output shaft", "FE", "mill_turn", O.carrier(), group="carrier", role="structure", grade="4140 HT 28-32 HRC, black oxide",
               route="mill_turn 4140 HT 1-3/4 bar: journals, pin holes, keyseat and end thread in one holding, 4 off",
               note="governor: catalog size (1/2 in output shaft asked for) and pin-hole length; one piece deletes the shaft-to-carrier joint",
               allow=("C-02a", "C-02b", "C-02c", "C-04a-in", "C-04b-in", "C-05", "C-06", "C-07"), load="inner_rotating",
               gdt=("A: journal 0.5001 to 0.5003 for the lower R8 (shaft_press), 0.4995 to 0.4998 from there up (slip)", "B: shoulder face, runout 0.0005 |A| (bearing seat)",
                    "3x pin holes 0.2492 +/-0.0002 ream (press the 0.2498 pins) why: 0.0002 to 0.0010 of press on every pair, position dia 0.0020 (stack: sun-planet center distance) |A|B|",
                    f"clip groove 0.468 +/-0.002 x 0.0405 +/-0.0015 (fit: SH-50), far wall {Z['groove'][1] - Z['shoulder'][1]:.4f} +/-0.0030 from B (stack: gap for the shim)",
                    "keyseat 1/8 wide, 0.430 +/-0.003 to the far side (fit: ANSI B17.1)")))
    for k, p in enumerate("abc"):
        m.add(Part(f"C-02{p}", "Planet pin", "FE", "cnc_lathe", Rot(0, 0, 120 * k) * O.pin(), group="carrier", role="structure", grade="4140 HT 28-32 HRC, ground shank, black oxide",
                   route="cnc_lathe 4140 HT, shank ground between centers, 12 off",
                   note="governor: catalog size (1/4 bore of the R188); bending at the carrier face by hand calc. The head holds both inner rings against the carrier boss: no screw, washer or clip. "
                        "Presses out from the shaft side",
                   gdt=("A: shank 0.2498 +/-0.0002 (slip in the R188, press in the carrier) why: one ground diameter does both fits; the carrier hole is reamed to suit", "head face runout 0.0010 |A| (bearing seat)", "relief under the head 0.234 dia x 0.024, R0.008")))
    ph = S.BRG_OUT
    for tag, z0, w in (("a", Z["brg_lo"][0], "lower"), ("b", Z["brg_hi"][0], "upper")):
        b = bearing(0, 0, ph, z0); pn = f"C-04{tag}"; cat = "catalog McMaster-Carr 60355K691 R8-2RS https://www.mcmaster.com/products/bearings/bearing-trade-number~r8-2rs"
        m.add(Part(pn, f"R8-2RS {w} outer race", "FE", "bought", b["outer"], group="fixed", kit=pn, vendor="McMaster-Carr", vpn="60355K691", src=cat, tol=0.0003))
        m.add(Part(pn + "-in", f"R8-2RS {w} inner race", "FE", "bought", b["inner"], group="carrier", kit=pn, vendor="McMaster-Carr", vpn="60355K691", src=cat, tol=0.0003, allow=("C-06",)))
        m.add(Part(pn + "-ring", f"R8-2RS {w} ball band", "FE", "bought", b["band"], group=f"band {pn}", kit=pn, internal=True, vendor="McMaster-Carr", vpn="60355K691", src=cat))
    m.add(Part("C-05", "Retaining ring SH-50", "FE", "bought", O.clip(), group="carrier", vendor="Rotor Clip", vpn="SH-50", src="catalog Rotor Clip SH-50 https://www.rotorclip.com/product/sh-50", allow=("C-06",)))
    m.add(Part("C-06", "Shim 1/2 x 3/4 x 0.012", "FE", "bought", O.shim(), group="carrier", vendor="McMaster-Carr", vpn="3088A342",
               src="catalog McMaster-Carr 3088A342 https://www.mcmaster.com/products/shims/thickness~0-012/", note="drawn 0.012, which suits nominal sizes. At assembly measure the gap (0.008 to 0.037 possible) and pick 0.003 less, one shim or two, for 0.002 to 0.005 end play"))
    m.add(Part("C-07", "Key 1/8 x 1/8 x 3/4", "FE", "bought", O.key(), group="carrier", vendor="any", vpn="ANSI B17.1 1/8 sq x 3/4, 1018", src="catalog ANSI B17.1 square key 1/8 x 1/8 x 3/4", note="break its long corners 0.018 to clear the keyseat radius"))
    for t, (sx, sy) in zip("abcd", ((1, 1), (-1, 1), (-1, -1), (1, -1))):
        m.add(Part(f"B-01{t}", "Screw #10-32 x 1/2 SHCS", "FE", "bought", M.screw_at(sx, sy), group="fixed", vendor="McMaster-Carr", vpn="#10-32 x 1/2 alloy SHCS, ASME B18.3 (pick PN)",
                   src="catalog ASME B18.3 #10-32 x 1/2 socket head cap screw", note=f"engagement {S.SCREW_L - S.MOTOR['flange_t']:.3f}; Loctite 243"))
    # --- designed gaps, all located by bearings
    pls = [f"P-01{p}" for p in "abc"]; outs = [f"P-02{p}{n}" for p in "abc" for n in "12"]; ins = [x + "-in" for x in outs]; pins = [f"C-02{p}" for p in "abc"]
    m.running_gap(pls + outs, ["C-01"] + pins, 0.03, "planets run beside the carrier on their own bearings: 0.040 to the plate, 0.055 round the pin head and boss")
    m.running_gap(pls, ins, 0.03, "gear face to its own bearing's inner ring")
    m.running_gap(pls + pins + outs, ["H-01", "H-02", "R-01", "C-04a"], 0.03, "planet and pin-head faces over the pilot ring 0.055 and 0.090, planet faces under the housing shoulder 0.040, pin ends under the ceiling 0.070")
    m.running_gap(pls + outs, ["S-01", "M-01s"], 0.03, "planet hub and bearings beside the sun and the motor shaft, 0.097: set by the center distance")
    m.running_gap(["C-01"], ["H-01", "C-04a", "C-04b", "S-01", "M-01s", "R-01"], 0.03, "carrier under the housing ceiling 0.060, over the sun 0.040, round the motor shaft tip 0.055: every one held by the R8 pair")
    m.running_gap(["S-01", "M-01s"], ["M-01", "H-02"] + pins, 0.03, "sun and shaft on the motor's own bearings")
    m.running_gap(["C-04a-in", "C-04b-in", "C-05", "C-06"], ["H-01", "C-04a", "C-04b"], 0.03, "rings, shim and clip turn with the shaft inside the bearing seat")
    # --- hand numbers on the made parts
    pin_M = D["pin"] * ((zg[1] - zg[0]) / 2 + Z["plate"][0] - zg[1])
    for p in "abc":
        q = m.get(f"C-02{p}"); s_ = tube_bending_stress(pin_M, R["pin_d"]); q.sf = sf(s_, HT)
        q.note += f"; hand calc: {D['pin']:.0f} lbf at {pin_M / D['pin']:.3f} in = {s_:,.0f} psi, SF {q.sf:.1f}"
    meshes(m); stacks(m); joints(m)
    if True:
        smesh = [c for c in m.meshes]
        for pn, vals in (("S-01", [min(c.values["bend_sf"][0], c.values["contact_sf"]) for c in smesh if c.name.startswith("sun")]),
                         ("R-01", [min(c.values["bend_sf"][1], c.values["contact_sf"]) for c in smesh if "ring" in c.name])):
            m.get(pn).sf = min(vals)
        for p in "abc":
            m.get(f"P-01{p}").sf = min(min(c.values["contact_sf"], *c.values["bend_sf"]) for c in smesh if f"planet {p}" in c.name)
    # --- what each function rides on
    m.trace("F1", ["S-01", "P-01a", "P-01b", "P-01c", "R-01", "C-01"], "18T sun, three 27T planets, fixed 72T ring: 1 + 72/18 = 5.000; the carrier is the output shaft")
    m.trace("F2", ["H-01", "H-02", "B-01a", "B-01b", "B-01c", "B-01d"], "47.14 mm square of #10-32 threads; the pilot ring locates the motor's 1.500 register in the ring gear's own bore")
    m.trace("F3", ["C-01", "C-04a", "C-04b", "C-05", "H-01"], "two R8 bearings 0.713 apart carry side load and moment; weight goes clip, shim, upper bearing, housing rib")
    m.trace("F4", ["R-01", "H-01"], "ring bond to barrel, sixteen ribs and the core to the output flange, which carries the NEMA 23 pattern again because the gearbox has used up the motor's")
    m.trace("F5", ["H-02", "C-04b", "C-04a"], "the pilot ring closes the motor end as a cover, the R8 rubber seals close the output end; no separate cover part")
    m.trace("F6", ["B-01a", "C-05", "C-02a"], "four screws, one clip; the service steps below are swept")
    for k, v in S.SERVICE.items():
        m.removal(k, v["moving"], v["path"], v.get("remove", ()), v.get("why", ""))
    for k, v in S.INTERFACES.items():
        m.interface(k, v["body"], v["holes"], v.get("min_edge", 0.08), v.get("ref", ""))
    m.lock("ratio", 1 + S.NR / S.NS, *S.LOCKS["ratio"][:2], src=S.LOCKS["ratio"][2])
    m.lock("output shaft diameter", 2 * R["shaft"], *S.LOCKS["output_shaft_dia"][:2], src=S.LOCKS["output_shaft_dia"][2])
    assert (S.NS + S.NR) % S.NPL == 0 and S.NR == S.NS + 2 * S.NP
    return m


class Mod(Module):
    """Module.add swaps in a fresh solid before it looks up which cached function made it, so DEPENDS.md comes out empty and is not
    written. Look it up first."""
    MADE = {"S-01": "sec_gears.sun", "P-01": "sec_gears.planet", "R-01": "sec_housing.ring_gear", "C-02": "sec_output.pin"}
    def add(self, part):
        from aigineer.buildcache import SHAPE_SRC
        src = SHAPE_SRC.get(id(part.shape), "") or self.MADE.get(part.pn[:4], "")
        p = super().add(part); p.built_by = p.built_by or src
        return p


def show(chk, q, rev):
    for c in chk: print("  PROBLEM", c)
    for pn, pr in q.items(): print("  QUALITY", pn, "; ".join(pr))
    for pn, pr in rev.items(): print("  review", pn, "; ".join(map(str, pr))[:900])


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    m = Mod("PG23-5")
    m.require(S.INHERIT, S.FUNCTIONS, challenges=S.CHALLENGES, deleted=S.DELETED)
    build(m)
    if mode == "package":
        r = m.package_check(); print("package:", "clean" if not r else ""); [print(" ", k, v) for k, v in r.items()]
        print(m.mass_report()["mass_lb"], m.mass_report()["bbox"]); [print(c.report()) for c in m.meshes[:2] + m.stacks + m.joints]
    elif mode == "check":
        chk, q, st = m.check_changed(detail=True); show(chk, q, m.review); print(m.mass_report()["mass_lb"])
    elif mode == "fea":
        for r in structure_fea(m): print(r.summary(), r.flags)
        import feafast; print(feafast.LOG)
    elif mode == "export":
        structure_fea(m)
        root, mr, chk, changed = m.export(os.path.join(HERE, "out"), simple=True)
        show(chk, m.last_quality, m.review)
        import drawings; drawings.write(m, os.path.join(HERE, "drawings"))
        print(root, "| mass", mr["mass_lb"], "| CG", mr["cg"], "| clearance problems", len(chk), "| parts with quality problems", len(m.last_quality), "| changed", len(changed))
