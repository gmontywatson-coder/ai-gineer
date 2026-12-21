"""Example SPEC for the idler gear example: one free idler between a motor gear and an output gear.
Inches, global frame: origin on the output gear's axis, z up. Tags: (doc) vendor or standard, (calc), (est)."""
SPEC_REV = "A"
GEAR = {
    "motor_68T":  dict(N=68, DP=32, face=0.092, rp=1.0625, ro=1.09375, rr=1.02344),
    "idler_58T":  dict(N=58, DP=32, face=0.082, rp=0.90625, ro=0.9375, rr=0.86719),
    "output_64T": dict(N=64, DP=32, face=0.092, rp=1.0, ro=1.03125, rr=0.96094),
}
AX = {
    "motor": dict(xy=(3.8447, -0.1015), note="motor gear axis (est)"),
    "idler": dict(xy=(1.8971, 0.1864), note="idler stud axis: meets both centre distances (calc)"),
}
Z = {"band": (0.0, 0.092)}                       # gear face band (est)
FITS = {   # 6800-2RS (10 x 19 x 5 mm), ISO 286 bands (doc)
    "6800_hous": dict(seat=(0.74709, 0.7476), basis="19 N6 (-24/-11 um): outer ring turns with the gear"),
    "6800_stud": dict(seat=(0.39315, 0.3935), basis="10 g6 (-5/-14 um) slip"),
}
MESH = {
    "M1": dict(gears=("motor_68T", "idler_58T"), C=1.96875, thin_each=0.0034),
    "M2": dict(gears=("idler_58T", "output_64T"), C=1.90625, thin_each=0.0026),
}
