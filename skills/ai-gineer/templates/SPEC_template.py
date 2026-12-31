"""<MODULE> SPEC rev A (<date>). Single source of truth: every part reads its numbers from here.
Inches, global frame: origin on <main axis> at <the floor or the mounting face>, z up. Tag every number (doc) (calc) (est)."""
import math

# ---- From INTAKE.md (answers before any geometry) ----
FUNCTIONS = {   # what the mechanism must do; the report traces each one to the parts that deliver it
    # "F1": "what it must still do",
}
INHERIT = {     # carried over from the prior design: part -> features that must still be there (Part.keeps)
    # "R-01": ["feature that must remain"],
}
LOADS = dict(   # (doc/est) from intake; parts on the load path get sf= from strength.py
    weight_lb=None, working_lbf=None, side_lbf=None, impact_g=None, input_stall_inlbf=None, sf_target=2.0,
)
LOAD_CASES = {  # the ways it is really loaded; strength.py and stress.fea run each on the parts it reaches
    # "clamped": dict(at=(x, y, z), force=(fx, fy, fz), moment=(0, 0, 0), why="how it happens, who says so"),
}
QUANTITY = dict(first=1, per_year=0)   # (intake) sets the process of every made part, and volume= on it
PROFILE = ()     # fabrication profiles this shop works to, e.g. ("grid_tube",). Empty: only the general rules (references/profiles.md)
VENDOR_STEPS = {  # bought parts with the vendor STEP in <module>/vendor/ (asked for at intake)
    # "drive motor": "vendor/<file as downloaded>.step",
}

SERVICE = {      # removal steps that must work: moving parts, path legs (dx, dy, dz) in, parts removed first
    # "part_off": dict(moving=["P-01"], path=[(1.0, 0, 0)], remove=["P-30"], why="why this path"),
}
INTERFACES = {   # copied from the reference design's GEOMETRY (all rails), not from memory: body + holes
    # "mount": dict(body="B-01", holes=[(x, y, z, dia, (0, 0, 1))], min_edge=0.08, ref="reference.step"),
}
KEEP_OPEN = {    # space the team keeps free outside the housing: ((x0, x1), (y0, y1), (z0, z1))
    # "wiring_side": (((-2.3, -1.0), (2.5, 3.3), (3.8, 6.4)), "wiring and sensor mounting"),
}
LOCKS = {        # decided numbers the build must match: name -> (wanted, tol, who/when)
    # "a_decided_size": (1.0, 0.001, "who, date"),
}
CHALLENGES = {   # every given treated as a hypothesis and tested with numbers before any part (references/challenge.md)
    # A lock stays a lock: its verdict is "keep" or "challenge" (asked), never silently changed.
    # A physical limit (yield, buckling, rated speed, a process minimum) is the law: owner="physics", calc="<method and
    # source>", no who=, never overridden. Its inputs (load case, safety factor) are requirements with a person.
    # "<given>": dict(given="<what was given>", who="<the person who set or kept it>", owner="lock|inherited|physics|assumed",
    #                 cost="<number>", alternative="<best option, with its number>",
    #                 verdict="keep|challenge|drop|open", answer="<the user's reply, name, date>"),
}
# Every INHERIT part also has a CHALLENGES row with inherit="<pn>": the job it did in its source design and
# whether that job exists here. The gate fails an INHERIT part with no row.
DELETED = {      # step 2: what was cut, with the number that justified it. Put it back only if a measured
    # requirement broke (added_back=True, broke="the requirement and its number"). A cut that stays cut is a success.
    # "<part, feature or process step>": dict(why="<what it cost, with a number>", added_back=False, broke=""),
}

SPEC_REV = "A"

# Axes (x, y) in the global frame
AX = {
    "S": (0.0, 0.0),            # (doc) main axis
    # "motor": (x, y),          # (doc vendor drawing / calc from centre distance)
}

# Z planes (bottom, top)
Z = {
    "floor": 0.0,
    # "plate_lower": (z0, z1),  # (doc 1/8 stock)
}

# Gears: N, DP, pressure angle, face, material, process
GEAR = {
    # "stage2_pinion": dict(N=12, DP=20, pa=14.5, face=0.5, mat="FE", grade="4140 HT", process="bought", vendor="<maker>", vpn="<part number>"),
}

# Meshes: mode "running" (extra centre distance, slop fine: a power path) or "precise" (nominal, little
# slop: positioning, indexing), centre distance (calc), backlash target, tooth thinning per gear
MESH = {
    # "M1": dict(gears=("stage2_pinion", "stage2_gear"), mode="running", extra=None, C=(12 + 36) / (2 * 20), thin_each=0.002, backlash=(0.002, 0.008)),
}

# Belts: type, width, pulleys, stock teeth, centre distance (calc from teeth)
BELT = {
    # "B1": dict(type="HTD5", width_mm=15, N1=16, N2=48, teeth=100),
}

# Bought parts with vendor part numbers (doc), fits with limits (doc table or est)
BOUGHT = {}
FITS = {}

# Designed gaps smaller than the 0.10 rule, with the reason
GAPS = {}

# Packaging limits to report against
LIMITS = dict(top=None, footprint=None, mass_lb=None)

# Changing an accepted part (references/local-edits.md): what one revision may touch, and the values open to a patch
CHANGE = None    # dict(part="C-01", asked="<their words>", by="<who, date>", base=dict(file="accepted/C-01.step", sha256="..."),
                 #      may_cut={"<name>": (x0, x1, y0, y1, z0, z1)}, may_add={}, opens={}, keep={})
EDIT = {         # "RELIEF.left.depth": dict(unit="in", least=0.04, most=0.12, why="what stops it at each end"),
}

OPEN = [
    # "Thread engagement in the cast boss: confirm Helicoil length (est)",
]
