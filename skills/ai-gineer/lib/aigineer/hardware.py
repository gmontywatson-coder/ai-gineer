"""Bought hardware as simplified, correctly sized bodies: screws (no threads, stock lengths), washers,
bearings (inner race, outer race, rolling band), hex shafts, shaft collars."""
import os
import math
from .geom import cyl, ann, rev_profile, hex_prism
from .standards import SCREWS, BHCS_HEAD, SHCS_HEAD, STOCK_LENGTHS, BEARINGS


def stock_length(grip, size, into="al", nut=False):
    """Shortest stock length that leaves enough thread: 1.5 d in aluminum/magnesium, 1.0 d in steel,
    a full nut + 2 threads if nut=True. Returns (length, engagement)."""
    d = SCREWS[size]["d"]
    need = {"al": 1.5 * d, "mg": 2.0 * d, "fe": 1.0 * d, "plastic": 2.5 * d}[into]
    if nut:
        need = 0.875 * d + 0.08
    for L in STOCK_LENGTHS:
        if L >= grip + need:
            return L, L - grip
    raise ValueError(f"grip {grip} too long for stock list")


def screw(x, y, z_head_seat, size, length, head="button", down=True):
    """Screw with its head seated at z_head_seat. down=True: shank goes -z from the seat (head above).
    Shank shown at the major dia, no threads (team convention)."""
    d = SCREWS[size]["d"]
    hd, hh = (BHCS_HEAD if head == "button" else SHCS_HEAD)[size]
    s = 1 if down else -1
    if down:
        h = cyl(x, y, hd / 2, z_head_seat, z_head_seat + hh)
        sh = cyl(x, y, d / 2, z_head_seat - length, z_head_seat + 0.001)
    else:
        h = cyl(x, y, hd / 2, z_head_seat - hh, z_head_seat)
        sh = cyl(x, y, d / 2, z_head_seat - 0.001, z_head_seat + length)
    if head == "button":  # dome: trim the head edge
        r = hd / 2
        zt = z_head_seat + hh if down else z_head_seat - hh
        if down:
            trim = rev_profile(x, y, [(r * 0.55, zt + 0.001), (r + 0.01, zt + 0.001), (r + 0.01, zt - hh * 0.55)])
        else:
            trim = rev_profile(x, y, [(r * 0.55, zt - 0.001), (r + 0.01, zt - 0.001), (r + 0.01, zt + hh * 0.55)])
        h = h - trim
    return h + sh


def washer(x, y, ro, ri, z0, z1):
    return ann(x, y, ro, ri, z0, z1)


def bearing(x, y, pn, z0, race_frac=0.28, flange_up=True):
    """Ball bearing as three bodies on a z axis: inner race, outer race (with flange if any), rolling band.
    Returns dict(inner, outer, band, dims). z0 = bottom face of the rings (flange on top if flange_up)."""
    if pn not in BEARINGS:
        raise KeyError(f"bearing {pn} is not in BEARINGS: add the real catalog part with add_bearing(...) from the "
                       f"vendor page (never invent a bearing size)")
    bore, od, w, fod, fw, vendor, vpn, tag = BEARINGS[pn]
    ri, ro = bore / 2, od / 2
    t = (ro - ri) * race_frac
    z1 = z0 + w
    inner = ann(x, y, ri + t, ri, z0, z1)
    outer = ann(x, y, ro, ro - t, z0, z1)
    if fod:
        zf0, zf1 = (z1 - fw, z1) if flange_up else (z0, z0 + fw)
        outer = outer + ann(x, y, fod / 2, ro - t, zf0, zf1)
    gap = 0.004
    band = ann(x, y, ro - t - gap, ri + t + gap, z0 + 0.15 * w, z1 - 0.15 * w)
    return dict(inner=inner, outer=outer, band=band, dims=dict(bore=bore, od=od, w=w, fod=fod, fw=fw),
                vendor=vendor, vpn=vpn, tag=tag,
                src=(f"catalog {vendor} {vpn}" if tag == "doc" else ""))   # est entries stay unsourced -> flagged


def add_bearing(pn, bore, od, width, vendor, vpn, link, flange_od=None, flange_w=None):
    """Add a REAL bearing you can buy (dims from the vendor page at `link`, inches). Refuses without a link."""
    if not (link and link.startswith("http")):
        raise ValueError("add_bearing needs the vendor page link for the dimensions")
    BEARINGS[pn] = (bore, od, width, flange_od, flange_w, vendor, f"{vpn} ({link})", "doc")


def to_inches(s, k=1 / 25.4):
    """A shape read from a millimeter file, in inches and where the file has it. scale() alone leaves the shape's own placement in
    millimeters, so a body placed 3 in from the origin would land 76 in from it."""
    from build123d import Location, scale
    at = s.location
    out = scale(s.located(Location()), k)
    p = at.position
    return Location((p.X * k, p.Y * k, p.Z * k), tuple(at.orientation)) * out


def vendor_step(path, x=0.0, y=0.0, z=0.0, rx=0.0, ry=0.0, rz=0.0, file_unit="mm"):
    """Import a vendor STEP (motor, servo, bearing, wheel) and place it in the global frame (inches).
    build123d reads STEP in mm; file_unit says what the file's own numbers mean: 'mm' (most vendors) is
    scaled to inches. Put the file in <module>/vendor/ and pass src=f"vendor STEP {name}" on the Part."""
    from build123d import import_step, Pos, Rot, Compound
    from .buildcache import note_file
    note_file(path)                                    # a cached part that loads this STEP reruns if the file changes
    s = import_step(path)
    sols = [to_inches(x) if file_unit == "mm" else x for x in s.solids()]
    s = sols[0] if len(sols) == 1 else Compound(children=list(sols))
    VENDOR_VOL[os.path.basename(path)] = s.volume      # the quality gate checks the part was not cut or changed
    return Pos(x, y, z) * Rot(rx, ry, rz) * s


VENDOR_VOL = {}      # vendor STEP file name -> volume as supplied (in^3)


def hex_shaft(x, y, kind_af, z0, z1, round_od=None, rot_deg=0.0, chamfer=0.02):
    s = hex_prism(x, y, kind_af, z0, z1, round_od, rot_deg)
    return s
