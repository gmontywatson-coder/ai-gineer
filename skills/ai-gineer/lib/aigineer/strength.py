"""Quick strength and stiffness sizing so load-carrying parts are not just shapes.
Inches, lbf, in-lbf, psi.
Yield and modulus are (est) typical minimums; confirm the grade and heat treat. Put stress result on the
Part as sf=. Put the constraint that actually sets the section in the note as governor: (references/decisions.md).
Every load case comes from the SPEC's LOADS (intake answers), never invented here.
Yield-only sizing makes chunks: check deflection when alignment, mesh, or a sensor cares, and move material
to the extreme fiber (rectangular_shape_factor) before changing alloy.
"""
import math

YIELD_PSI = {   # (est) typical minimum yield
    "6061-T6": 40e3, "7075-T6": 73e3, "4140 HT 28-32 HRC": 95e3, "4140 annealed": 60e3, "17-4 H900": 170e3,
    "1018": 53e3, "Ti-6Al-4V": 120e3, "Ti-6Al-4V LPBF": 125e3, "AZ91D": 22e3, "PA12 SLS": 6.5e3,
    "SAE 841": 15e3, "bronze": 20e3, "POM": 9e3, "alloy steel screw (12.9)": 160e3,
}
E_PSI = {       # (est) typical tensile modulus
    "6061-T6": 10.0e6, "7075-T6": 10.4e6, "4140 HT 28-32 HRC": 29.7e6, "4140 annealed": 29.7e6,
    "17-4 H900": 28.5e6, "1018": 29.7e6, "Ti-6Al-4V": 16.5e6, "Ti-6Al-4V LPBF": 16.5e6,
    "AZ91D": 6.5e6, "PA12 SLS": 0.23e6, "SAE 841": 10.0e6, "bronze": 14.5e6, "POM": 0.4e6, "alloy steel screw (12.9)": 30.0e6,
}


def lewis_y(N):
    """Lewis form factor y (circular-pitch form), 20 deg full depth (est fit to the standard table).
    The diametral-pitch form is Y = pi * y (about 0.34 at 24 teeth)."""
    return 0.154 - 0.912 / N


def gear_tooth_stress(torque, N, DP, face, kv=1.5):
    """Lewis bending stress at the root (psi) for torque (in-lbf) on an N-tooth gear: kv Wt P / (F Y), Y = pi y.
    kv: dynamic factor."""
    rp = N / (2.0 * DP)
    Wt = torque / rp
    return kv * Wt * DP / (face * math.pi * lewis_y(N))


def cantilever_stress(F, L, b, h):
    """Bending stress at the root of a rectangular cantilever (F at length L, width b, depth h in load direction)."""
    return 6.0 * F * L / (b * h * h)


def cantilever_defl(F, L, E, b, h):
    """Tip deflection (in) of that cantilever. E from E_PSI. Often governs before yield."""
    I = b * h ** 3 / 12.0
    return F * L ** 3 / (3.0 * E * I)


def tube_bending_stress(M, od, id_=0.0):
    """Bending stress for a round bar or tube under moment M."""
    I = math.pi * (od ** 4 - id_ ** 4) / 64.0
    return M * (od / 2.0) / I


def tube_defl(F, L, E, od, id_=0.0, how="cantilever"):
    """Deflection (in) of a round bar or tube. how='cantilever' (end load) or 'simple' (midspan of a simple span)."""
    I = math.pi * (od ** 4 - id_ ** 4) / 64.0
    k = 3.0 if how == "cantilever" else 48.0
    return F * L ** 3 / (k * E * I)


def rectangular_shape_factor(b, h):
    """Ashby elastic-bending shape factor against a solid square of the same area. A square is 1.
    Taller than it is wide (h in the load direction) is higher, until it buckles. Near 1 means a chunk:
    move material to the extreme fiber before you change alloy."""
    A = b * h
    I = b * h ** 3 / 12.0
    return 12.0 * I / (A * A)


def pin_shear_stress(F, d, planes=1):
    return F / (planes * math.pi * d * d / 4.0)


def bearing_stress(F, d, t):
    """Projected bearing stress of a pin of dia d in a hole of length t."""
    return F / (d * t)


def sf(stress, grade):
    return YIELD_PSI[grade] / stress if stress > 0 else float("inf")
