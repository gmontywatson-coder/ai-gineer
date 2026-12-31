"""One sheet per made part, to go with its STEP."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "skills", "ai-gineer", "lib"))
from aigineer import drawing
WHAT = {"H-01": ("clear anodize type II, 0.0002 to 0.0004 thick; mask bores, seats, mounting faces and threads", "4"),
        "H-02": ("", "4"), "R-01": ("black oxide, faces and OD masked where bonded", "4"), "S-01": ("gas nitride 0.010 case, 83.5 HR15N min, mask bore", "4"),
        "P-01a": ("gas nitride 0.010 case, 83.5 HR15N min, mask bore", "12"), "C-01": ("black oxide", "4"), "C-02a": ("black oxide before grinding", "12")}
def write(m, out):
    os.makedirs(out, exist_ok=True)
    for pn, (fin, qty) in WHAT.items():
        p = m.get(pn); f = os.path.join(out, f"{pn}_{p.name.replace(' ', '-')}.pdf")
        notes = {"P-01a": ["ALL THREE PLANETS OF A GEARBOX ARE THE SAME PART"], "C-02a": ["ALL THREE PINS ARE THE SAME PART"],
                 "S-01": ["GEAR DATA: 18T, 36 DP, 20 DEG, TOOTH THINNED .0022 AT 0.5000 PITCH DIA"], "R-01": ["GEAR DATA: 72T INTERNAL, 36 DP, 20 DEG, SPACE WIDENED .0022 AT 2.0000 PITCH DIA"]}.get(pn, [])
        if pn == "P-01a": notes += ["GEAR DATA: 27T, 36 DP, 20 DEG, TOOTH THINNED .0022 AT 0.7500 PITCH DIA"]
        r = drawing(p, f, stacks=(), finish=fin, qty=qty + " (4 gearboxes)", notes=notes)
        print("drawing", os.path.basename(f), r, flush=True)
if __name__ == "__main__":
    import build as B
    m = B.Module("d"); B.build(m); m.realize(); write(m, os.path.join(os.path.dirname(os.path.abspath(__file__)), "drawings"))
