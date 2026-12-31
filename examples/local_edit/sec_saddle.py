"""The saddle, with two reliefs added to an accepted part.   python3 examples/local_edit/sec_saddle.py   writes out/saddle/
python3 -m aigineer.edit try examples/local_edit/sec_saddle.py --set RELIEF.left.depth=20mm"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get("AIGINEER_LIB", os.path.join(HERE, "..", "..", "skills", "ai-gineer", "lib"))
sys.path[:0] = [LIB, HERE]
from build123d import Plane, RectangleRounded, extrude
from aigineer import *     # noqa
from aigineer.edit import accepted, feature
import spec
S = track(spec)


@feature("accepted", does="body", datum="the accepted part, rev B, where its STEP file has it", check="nothing: it is the reference")
def rev_b():
    b = S.CHANGE["base"]
    return accepted(os.path.join(HERE, b["file"]), b["sha256"])


def pocket(r, side):
    """from the back face forward: round corners, and a mouth that is already broken, so no finish has to run over the old edges"""
    w, h, e = r["w"], r["z1"] - r["z0"], S.EDGE
    at = Plane(origin=(side * (S.CHEEK["inner"] + S.CHEEK["t"] / 2), -S.BASE["y"] / 2, (r["z0"] + r["z1"]) / 2), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return extrude(at * RectangleRounded(w, h, r["r"]), r["depth"]) + extrude(at * RectangleRounded(w + 2 * e, h + 2 * e, r["r"] + e), e, taper=45)


@feature("relief.left", does="cut", datum="back face y = -BASE.y/2, middle of the left cheek", check="wall to the front face, wall under the pin")
def relief_left():
    return pocket(S.RELIEF["left"], -1)


@feature("relief.right", does="cut", datum="back face y = -BASE.y/2, middle of the right cheek", check="wall to the front face, wall under the pin")
def relief_right():
    return pocket(S.RELIEF["right"], 1)


@feature("saddle", does="finish", datum="the accepted part", check="strength at the pin, printing")
def saddle(body, *cuts):
    for c in cuts:
        body = body - c
    return body


def build(m):
    m.add(Part("S-01", "Pin saddle", "RES", "sla", saddle(rev_b(), relief_left(), relief_right()), role="structure", build=(0, 0, 1), sf=6.0,
               route="sla tough resin, two off", note="governor: stiffness at the pin; 4x 1/4-20 tapped"))
    m.trace("F1", ["S-01"], "the pin sits in two bores in the cheeks")
    m.change(S.CHANGE, HERE)
    return m


if __name__ == "__main__":
    m = Module("saddle"); m.require({}, spec.FUNCTIONS, challenges=spec.CHALLENGES, deleted=spec.DELETED)
    root, mr, chk, changed = build(m).export(os.path.join(HERE, "out"))
    print(root, "| mass", mr["mass_lb"], "| clearance", chk, "| quality", m.last_quality)
