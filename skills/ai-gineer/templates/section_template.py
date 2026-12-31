"""Section <NAME> of <MODULE>: <one line on what it holds>. Reads every number from spec.py.
Run alone:  python3 -I sec_<name>.py   (writes out/<MODULE>_<name>/)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("AIGINEER_LIB", os.path.join(HERE, "lib")))  # path to skills/ai-gineer/lib
sys.path.insert(1, HERE)
from aigineer import *     # noqa
import spec as S

use_profile(*getattr(S, "PROFILE", ()))      # the shop's own standard, if the SPEC names one. Before the first part
OPEN = []


def build(m):
    """Add this section's parts to Module m. One part = one valid solid, born in the global frame."""
    # Example: a 1/8 aluminum plate with a bearing bore and a tapped #10-24 bolt circle
    # z0, z1 = S.Z["plate_lower"]
    # plate = box(-2, 2, -2, 2, z0, z1) - cyl(0, 0, BEARINGS["R8-2RS"][1] / 2 + 0.0002, z0 - 0.01, z1 + 0.01)
    # plate = plate - ring_of_holes(0, 0, 0.8, 6, SCREWS["#10-24"]["tap"], z0 - 0.01, z1 + 0.01)
    # m.add(Part("G-01", "Lower plate 1/8", "AL", "router", plate, grade="6061-T6",
    #            route="router 6061, one off in the shop",
    #            note="bearing bore 1.0002-1.0007 slip (est), finish-bored; 6x #10-24 tapped"))
    # A gear needs its torque transfer feature and a strength check on the SPEC load case:
    # g = spur_gear(x, y, 46, 20, z0, z1) - hex_prism(x, y, 0.5 + 0.003, z0 - 0.01, z1 + 0.01)
    # s_t = gear_tooth_stress(S.LOADS["input_stall_inlbf"] * ratio, 46, 20, z1 - z0)
    # m.add(Part("G-11", "Input gear 46T 20DP", "AL", "wire_edm", g, group="input", grade="7075-T6",
    #            route="wire_edm 7075, two off",
    #            drive="1/2 hex bore", sf=sf(s_t, "7075-T6"), keeps=("1/2 hex bore",)))
    # Bought parts come from the catalog or the vendor STEP, never a guessed envelope:
    # mot = vendor_step(os.path.join(HERE, S.VENDOR_STEPS["drive motor"]), 0, 0, 0.25)
    # m.add(Part("C-01", "Drive motor", "FE", "bought", mot, component="motor", vendor="<maker>", vpn="<part number>",
    #            src="vendor STEP " + S.VENDOR_STEPS["drive motor"]))
    # Say which parts deliver each SPEC function:  m.trace("F1", ["Q-12", "Q-14", "Q-PL0"], "rod cams the pawls ...")
    return m


if __name__ == "__main__":
    m = Module(os.path.basename(HERE) + "_<name>")
    m.require(getattr(S, "INHERIT", {}), getattr(S, "FUNCTIONS", {}),   # carried-over parts and functions are checked
              challenges=getattr(S, "CHALLENGES", None),             # givens questioned first (references/challenge.md)
              deleted=getattr(S, "DELETED", None))                   # step 2: what was cut, with its number
    m = build(m)
    if getattr(S, "CHANGE", None):                        # a change to an accepted part: held to the zones it was agreed in
        m.change(S.CHANGE, HERE)
    for k, v in getattr(S, "SERVICE", {}).items():        # service paths, frame interfaces, open space, decided sizes
        m.removal(k, v["moving"], v["path"], v.get("remove", ()), v.get("why", ""))
    for k, v in getattr(S, "INTERFACES", {}).items():
        m.interface(k, v["body"], v["holes"], v.get("min_edge", 0.08), v.get("ref", ""))
    for k, (box, why) in getattr(S, "KEEP_OPEN", {}).items():
        m.keep_open(k, box, why)
    # m.lock("azimuth_bearing_id", <value the build used>, *S.LOCKS["azimuth_bearing_id"][:2], src=S.LOCKS["azimuth_bearing_id"][2])
    root, mr, chk, changed = m.export(os.path.join(HERE, "out"), simple=True)
    q = m.last_quality
    print(root, "| mass", mr["mass_lb"], "| CG", mr["cg"], "| clearance problems", len(chk),
          "| parts with quality problems", len(q), "| changed", len(changed))
    for c in chk:
        print(" ", c)
    for pn, probs in q.items():
        print(" ", pn, "; ".join(probs))
