"""Catalog standards for mechanism CAD (FRC and product). Every number is tagged (doc) from a vendor page or
standard, (calc) computed, or (est) recalled or assumed. Inches, pounds, in-lbf throughout.
Edit this file to change a team convention; parts read from it, never from memory."""

# ---------------------------------------------------------------------------------------------
# Material suffix codes. Every part name ends in _<CODE>. density lb/in^3.
# ---------------------------------------------------------------------------------------------
MATERIALS = {
    # code : (description, density lb/in^3, tag)
    "AL":   ("aluminum (6061-T6 / 7075-T6: alloy in the BOM)", 0.098, "doc"),
    "FE":   ("steel (4140, 1018, 17-4, alloy screws: grade in the BOM)", 0.284, "doc"),
    "TI":   ("titanium Ti-6Al-4V (LPBF print or machined)", 0.160, "doc"),
    "MG":   ("magnesium AZ91D die cast", 0.0654, "doc"),
    "ZN":   ("zinc Zamak 3 / ZA-8 die cast", 0.238, "doc"),
    "BRZ":  ("bronze / brass (bushings, pads)", 0.320, "est"),
    "PA12": ("Nylon 12, Formlabs Fuse 1 SLS", 0.0365, "est"),
    "PC":   ("polycarbonate sheet", 0.0434, "doc"),
    "XYZ":  ("FDM plastic printed on a Bambu (PLA/PETG/PA-CF: grade in the BOM)", 0.045, "est"),
    "ABS":  ("ABS injection molded", 0.0376, "doc"),
    "PCABS": ("PC/ABS injection molded (housings)", 0.0408, "est"),
    "PA66": ("Nylon 66, 30% glass filled, injection molded", 0.0491, "doc"),
    "POM":  ("acetal (Delrin), molded or machined", 0.0513, "doc"),
    "PP":   ("polypropylene, molded (living hinges)", 0.0325, "doc"),
    "PBT":  ("PBT, 30% glass filled, molded", 0.0553, "est"),
    "PE":   ("polyethylene (HDPE/UHMW), molded or machined", 0.0340, "est"),
    "TPU":  ("TPU, molded or printed (bumpers, tread)", 0.0430, "est"),
    "PEEK": ("PEEK, molded or machined", 0.0473, "est"),
    "RES":  ("Formlabs resin (Tough 2000 etc.)", 0.042, "est"),
    "RUB":  ("rubber / urethane (belts, tread)", 0.040, "est"),
    "SC":   ("space claim (belt or chain swept volume, motor envelope): not a real part", 0.0, "calc"),
}

# Coating growth per side, in (sheet-plate-tube/checks.md F): size fits for it or mask them.
FINISH_GROWTH = {"ano2": 0.0009, "ano3": 0.002, "powder": 0.005, "chem": 0.0}

# Process holds (est, confirm with the shop) and minimum features.
PROCESS = {
    "wire_edm":  dict(tol=0.0005, inside_r=0.008, note="2D profiles; gears, pawls"),
    "cnc_mill":  dict(tol=0.005, tol_premium=0.002, inside_r=0.031, note="7075; pocket depth <= 4x tool dia; corner r >= depth/3"),
    "cnc_mill_3p2": dict(tol=0.005, tol_premium=0.002, inside_r=0.031, note="indexed 5-axis: several faces in one setup"),
    "cnc_lathe": dict(tol=0.005, tol_premium=0.001, inside_r=0.016, note="shafts, hubs, studs; 1/64 insert nose, relief grooves"),
    "mill_turn": dict(tol=0.005, tol_premium=0.001, inside_r=0.016, note="lathe with live tools: cross holes and flats in one op"),
    "swiss":     dict(tol=0.002, tol_premium=0.0005, inside_r=0.008, note="long thin turned parts under 1.25 dia"),
    "manual_mill": dict(tol=0.005, inside_r=0.125, note="student shop Bridgeport: square stock, few setups, holes on a DRO"),
    "manual_lathe": dict(tol=0.002, inside_r=0.016, note="student shop lathe: spacers, shafts, simple hubs"),
    "drill_press": dict(tol=0.010, note="COTS tube or plate with drilled holes on a punched layout"),
    "waterjet":  dict(tol=0.005, inside_r=0.030, min_hole=0.125, note="bearing bores finish-bored on a mill"),
    "router":    dict(tol=0.005, inside_r=0.0625, note="CNC router (1/8 bit), aluminum plate and polycarb"),
    "lpbf_ti":   dict(tol=0.005, min_wall=0.030, min_hole=0.040, stock=0.010, note="+0.010 stock on finish-machined fits"),
    "sls_pa12":  dict(tol=0.008, min_wall=0.030, note="Fuse 1; loose fit + retainer on bearing seats"),
    "fdm":       dict(tol=0.010, min_wall=0.047, note="Bambu; 0.005-0.010 hole oversize; build= sets the layer direction"),
    "fdm_cf":    dict(tol=0.010, min_wall=0.059, note="carbon-filled FDM (PA-CF, PETG-CF); Z strength about half of XY"),
    "sla":       dict(tol=0.003, min_wall=0.060, note="Formlabs resin; heat-set inserts don't hold, bond them"),
    "sls_pa11":  dict(tol=0.012, min_wall=0.040, note="PA11, tougher than PA12 on impact"),
    "sls_pa11cf": dict(tol=0.012, min_wall=0.059, note="PA11 CF: stiff, Z weaker"),
    "mjf_pa12":  dict(tol=0.010, min_wall=0.039, note="HP MJF service: fine holes, good for 100s of parts"),
    "lpbf_al":   dict(tol=0.005, min_wall=0.040, stock=0.020, note="AlSi10Mg; +0.020-0.040 stock on fits"),
    "binder_jet": dict(tol=0.020, min_wall=0.030, note="sintered steel: shrinks, sections under 1 in"),
    "metal_fff": dict(tol=0.010, min_wall=0.035, note="Markforged metal: sintered, small parts"),
    "cff":       dict(tol=0.005, min_wall=0.040, note="Markforged continuous fiber: fiber needs 0.11 wide lanes"),
    "die_cast":  dict(tol=0.010, draft_deg=1.5, min_wall=0.040, stock=0.040,
                      note="NADCA standard +/-0.010 first inch +0.001/in (precision +/-0.002 costs extra), plus "
                           "0.0055 across the parting line; draft 1.5 out / 3 in; machine fits and faces from "
                           "0.03-0.05 stock (dfm.CAST, references/dfm.md)"),
    "inj_mold":  dict(tol=0.005, draft_deg=1.0, min_wall=0.030,
                      note="uniform walls by resin (dfm.MOLD_RESIN), 1 to 2 deg draft, inside r >= half the wall, "
                           "ribs 0.5-0.6 x wall, bosses OD 2x hole (dfm.MOLD, references/molding.md)"),
    "printed_mold": dict(tol=0.006, draft_deg=3.0, min_wall=0.030,
                         note="printed resin mold on a bench press: 10s to 100 shots; PP, PE, TPU, POM, ABS only"),
    "urethane_cast": dict(tol=0.015, min_wall=0.040, note="silicone mold, 10 to 25 copies a mold; no draft needed"),
    "sand_cast":  dict(tol=0.079, draft_deg=1.0, min_wall=0.10, stock=0.06, note="CT10 band; walls Al 0.10, iron/steel 0.13"),
    "sand_print": dict(tol=0.079, min_wall=0.10, stock=0.06, note="printed sand mold: no draft, no pattern, cores free"),
    "investment_cast": dict(tol=0.010, min_wall=0.030, stock=0.016, note="+/-0.010 first inch +0.005/in; no draft"),
    "perm_mold":  dict(tol=0.015, draft_deg=3.0, min_wall=0.12, stock=0.045, note="draft by draw depth (dfm.PERM_DRAFT)"),
    "mim":        dict(tol=0.004, min_wall=0.040, note="parts under 3.9 in and 3.5 oz; +/-0.3 to 0.5% as sintered"),
    "forged":     dict(tol=0.031, draft_deg=5.0, stock=0.05, note="draft Al 3 / steel 5 out, +2 inside; webs 0.19 Al"),
    "pm_sinter":  dict(tol=0.002, min_wall=0.060, note="press and sinter: no side features, h/OD under 2.5 to 4"),
    "extrusion":  dict(tol=0.010, note="2D profile; rules in references, geometry checks not built yet"),
    "impact_ext": dict(tol=0.005, note="cans and cups; rules in references, geometry checks not built yet"),
    "sheet_metal": dict(tol=0.010, inside_r=0.030, note="5052 for bends: inside bend r >= t, flange >= 4t, K 0.44 "
                        "(NASA RAP 3.4); holes >= t, 2t from edges and bends (HCL)"),
    "laser_co2": dict(tol=0.005, inside_r=0.0, note="CO2 laser: acrylic, wood, Delrin; never PC or PVC"),
    "plasma":    dict(tol=0.010, inside_r=0.06, note="steel plate; HD +/-0.010, air +/-0.030; drill precise holes"),
    "punch":     dict(tol=0.005, inside_r=0.0, note="turret punch: hole >= t (Al 0.75t, SS 2t), sheet to 0.25"),
    "tube_laser": dict(tol=0.005, note="tube laser: through cuts only, hole >= wall; +/-0.015 cut to uncut face"),
    "tube_frc":  dict(tol=0.010, note="box tube drilled on the 0.5 grid from 0.25 at the end; #10 0.196/0.201"),
    "weldment":  dict(tol=0.030, note="welded frame: machine fits after; 6061 weld zone about 24 ksi tensile"),
    "laser":     dict(tol=0.005, inside_r=0.010, note="cuts on the line: holes oversize; ream fits (NASA RAP 2.1)"),
    "bought":    dict(tol=None, note="vendor part"),
}

# ---------------------------------------------------------------------------------------------
# Fasteners. Drill diameters (doc, Machinery's Handbook / McMaster tables).
# tap = tap drill dia (75 % thread), close / free = clearance drill dia.
# ---------------------------------------------------------------------------------------------
SCREWS = {
    "#2-56":  dict(d=0.086, tap=0.0700, close=0.0890, free=0.0960),
    "#4-40":  dict(d=0.112, tap=0.0890, close=0.1160, free=0.1285),
    "#6-32":  dict(d=0.138, tap=0.1065, close=0.1440, free=0.1495),
    "#8-32":  dict(d=0.164, tap=0.1360, close=0.1695, free=0.1770),
    "#10-24": dict(d=0.190, tap=0.1495, close=0.1960, free=0.2010),
    "#10-32": dict(d=0.190, tap=0.1590, close=0.1960, free=0.2010),
    "1/4-20": dict(d=0.250, tap=0.2010, close=0.2570, free=0.2660),
    "5/16-18": dict(d=0.3125, tap=0.2570, close=0.3230, free=0.3320),
}
# Head dims (doc, ASME B18.3 nominal): button head (dia, height), socket head (dia, height), flat head (dia).
BHCS_HEAD = {"#2-56": (0.164, 0.045), "#4-40": (0.213, 0.059), "#6-32": (0.262, 0.073), "#8-32": (0.312, 0.087),
             "#10-24": (0.361, 0.101), "#10-32": (0.361, 0.101), "1/4-20": (0.437, 0.132), "5/16-18": (0.547, 0.166)}
SHCS_HEAD = {"#2-56": (0.140, 0.086), "#4-40": (0.183, 0.112), "#6-32": (0.226, 0.138), "#8-32": (0.270, 0.164),
             "#10-24": (0.312, 0.190), "#10-32": (0.312, 0.190), "1/4-20": (0.375, 0.250), "5/16-18": (0.469, 0.3125)}
# Stock lengths you can buy (est, McMaster typical). Screws round UP to the next one that leaves
# >= 1.5 x d of thread engagement in aluminum, 1 x d in steel or a nut.
STOCK_LENGTHS = [0.125, 0.1875, 0.25, 0.3125, 0.375, 0.4375, 0.5, 0.625, 0.75, 0.875, 1.0, 1.25, 1.5,
                 1.75, 2.0, 2.25, 2.5, 2.75, 3.0]
DEFAULT_SCREW = dict(size="#10-24", head="button")   # catalog fallback for a call that passes no size. Not a design choice. The project CONSTRAINTS.md names the fastener.

# ---------------------------------------------------------------------------------------------
# Bearings: (bore, od, width, flange_od, flange_w, vendor, pn, tag). Tolerances in FITS below.
# ---------------------------------------------------------------------------------------------
BEARINGS = {
    "R188-2RS":  (0.250, 0.500, 0.1875, None, None, "Fast Eddy Bearings", "R188-2RS", "doc"),
    "R1810-2RS": (0.3125, 0.500, 0.156, None, None, "Fast Eddy Bearings", "R1810-2RS", "doc"),
    "R6-2RS":    (0.375, 0.875, 0.281, None, None, "Fast Eddy Bearings", "R6-2RS", "doc"),
    "R8-2RS":    (0.500, 1.125, 0.3125, None, None, "Fast Eddy Bearings", "R8-2RS", "doc"),
    "6800-2RS":  (10 / 25.4, 19 / 25.4, 5 / 25.4, None, None, "Fast Eddy Bearings", "6800-2RS", "doc"),
    "61804-2RS": (20 / 25.4, 32 / 25.4, 7 / 25.4, None, None, "VXB", "61804-2RS", "doc"),
    # WCP 1/2 rounded hex (ThunderHex 13.75 mm) flanged: 1.000 OD x 0.281 wide (doc friend's prompt / WCP-2058)
    "WCP-2058":  (13.75 / 25.4, 1.000, 0.281, 1.125, 0.0625, "West Coast Products", "WCP-2058 (verify flange)", "est"),
}
# Fit bands (est, ABMA/ISO normal class recalled; confirm per bearing). inches on diameter vs nominal.
# Bearing fit bands on diameter vs nominal (in), by size (doc: design-and-elements/selection.md S2.3 [BR5][BR6]).
# Rings: housing_rotating = outer ring turns with the bore (idler or gear on a fixed stud): press it.
FIT_BANDS = {
    "housing_stationary": ((1.2, (-0.0005, -0.0002)), (2.0, (-0.0006, -0.0002))),
    "housing_rotating":   ((1.2, (-0.0010, -0.0004)), (2.0, (-0.0012, -0.0005))),
    "housing_slip":       ((1.2, (0.0000, 0.0005)),),                     # H6; H7 0/+0.0008 if the shop can't hold H6
    "shaft_slip":         ((1.2, (-0.0006, -0.0002)),),                   # g6
    "shaft_press":        ((0.7, (0.00005, 0.00035)), (1.2, (0.0001, 0.0004))),   # k5
    "shaft_press_shock":  ((1.2, (0.0003, 0.0006)),),                     # m5
    "printed_housing":    ((99.0, (0.002, 0.004)),),                      # loose + retainer (PA12 / FDM) (est)
}
FIT_ALIAS = {"press_al_housing": "housing_rotating", "slip_al_housing": "housing_slip", "slip_shaft": "shaft_slip",
             "press_shaft": "shaft_press"}


def fit_band(fit, d=1.0):
    """(lo, hi) for a fit at nominal d; second value flags a band stretched past the table (est)."""
    rows = FIT_BANDS[FIT_ALIAS.get(fit, fit)]
    for top, band in rows:
        if d <= top:
            return band, False
    return rows[-1][1], True


FITS = {k: fit_band(k, 1.0)[0] for k in list(FIT_BANDS) + list(FIT_ALIAS)}   # old callers: 1 in band

# ---------------------------------------------------------------------------------------------
# Belts and pulleys (doc Gates catalogs unless tagged).
# ---------------------------------------------------------------------------------------------
BELTS = {
    # pitch (in), pitch-line differential u (in, radial: OD = PD - 2u), belt thickness (in), tooth depth (in)
    "HTD5": dict(p=5 / 25.4, u=0.0225, t=0.142, h=0.081, tag="doc (Gates HTD 5M: PLD 0.5715 mm, ht 3.6 mm, tooth 2.06 mm)"),
    "GT2-3": dict(p=3 / 25.4, u=0.0150, t=0.095, h=0.045, tag="est (Gates GT2 3 mm)"),
}
PULLEY_RULES = dict(flange_w=3 / 25.4, flange_over_od=3 / 25.4, flange_chamfer=2 / 25.4,
                    clear_between_flanges={"HTD5-15": 16 / 25.4, "HTD5-9": 10 / 25.4, "GT2-3-9": 10 / 25.4},
                    deboss_depth=0.020, tag="team rule (friend's prompt, Dec 2026)")

# ---------------------------------------------------------------------------------------------
# Gears (doc WCP / AGMA full depth).
# ---------------------------------------------------------------------------------------------
GEAR_STD = {"20DP-20": dict(DP=20, pa=20.0), "20DP-14.5": dict(DP=20, pa=14.5), "24DP-20": dict(DP=24, pa=20.0),
            "32DP-20": dict(DP=32, pa=20.0)}
SIMPLE_GROOVE_DEPTH = 0.020
# Per-mesh centre distance mode: "running" meshes (slop is fine) may take extra centre distance.
# "precise" meshes run at nominal centre distance and get backlash from tooth thinning only.
# Other pitches are an estimate until the project confirms them.
MESH_MODES = {"running": "extra centre distance for efficiency where slop is fine (wheels, drivetrain)",
              "precise": "nominal centre distance, backlash from thinning only, little slop"}
# Extra centre distance (in) for running meshes, by diametral pitch. Empty unless a project confirms a value.
# 20 DP at +0.003 is one published shop point (WCP's band is +0.0015 to +0.003), not a personal default.
# Any other DP falls back to an estimate (scaled with module from the nearest confirmed value) that the
# build must report as (est) for the user to confirm. Not a personal default.
RUNNING_EXTRA_BY_DP = {20: 0.003}      # inside the published WCP band for 20 DP; a project may set its own

# ---------------------------------------------------------------------------------------------
# Shafts
# ---------------------------------------------------------------------------------------------
HEX = {"1/2 hex": dict(af=0.500, round_od=None), "ThunderHex 1/2": dict(af=0.500, round_od=13.8 / 25.4),
       "3/8 hex": dict(af=0.375, round_od=None), "5/8 hex": dict(af=0.625, round_od=None)}

# ---------------------------------------------------------------------------------------------
# Clearances. A project SPEC may name a smaller designed gap.
# ---------------------------------------------------------------------------------------------
CLEARANCE_MOVING = 0.10     # in, between parts that move relative to each other unless the SPEC names a smaller gap
RUNNING_GAP_MIN = 0.03      # in, bearing-located running gaps inside a gearbox, declared pair by pair
