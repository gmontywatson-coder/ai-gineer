# Check specs for printed parts and process choice (for the plugin gate, dfm.py style)

Written to match the plugin's gate: each check reads the solid by process, returns plain-language problems, and marks
soft ones with `REVIEW` (quality.REVIEW) like `cast_issues` does. Numbers belong in one data block (`PRINT` below),
never per part. Tags point to `sources.md`; (gen) = no page gave the number.

## 1. New Part field and process keys
- `build: tuple = ()` on `Part`: build direction (unit vector, part frame), like `pull` for castings. Default for
  printed parts = the axis that minimises downward-facing area (compute it), and the gate says which it chose.
- `stock: tuple = ()` (optional): face tags or bores that will be machined after printing, so the gate checks they
  carry stock instead of flagging them as downskins or undersize holes.
- Process keys (add to `standards.PROCESS` and a `PRINTED` tuple in dfm.py): `fdm`, `fdm_cf`, `sla`, `sls_pa12`,
  `sls_pa11`, `sls_pa11cf`, `mjf_pa12`, `lpbf_ti`, `lpbf_al`, `binder_jet`, `metal_fff`, `cff`.
- Material codes already in standards: XYZ (Bambu FDM), RES (resin), PA12 (Fuse), TI. New codes needed only if the
  plugin wants them: `PA11`, `PA11CF`, `ALSI` (AlSi10Mg LPBF), `SS` (316L / 17-4PH).

## 2. Proposed data block (paste into dfm.py; every value sourced in rules.md)
```python
PRINTED = ("fdm", "fdm_cf", "sla", "sls_pa12", "sls_pa11", "sls_pa11cf", "mjf_pa12",
           "lpbf_ti", "lpbf_al", "binder_jet", "metal_fff", "cff")
PRINT = {   # angles: overhang = least angle between a down-facing face and the build plane (0 = flat ceiling)
    #            wall   hole   pin    ovh_deg bridge  escape_d n_escape gap_sep  gap_pip  z_ratio tol    tol_per_in envelope (in)
    "fdm":      dict(wall=0.047, hole=0.080, pin=0.200, ovh=45, bridge=0.20, escape=None, gap_sep=0.020, gap_pip=0.012,
                     z_ratio=0.85, tol=0.010, tol_in=0.0, env=(10.0, 10.0, 10.0), insert_wall=0.080),
    "fdm_cf":   dict(wall=0.059, hole=0.080, pin=0.200, ovh=45, bridge=0.20, escape=None, gap_sep=0.020, gap_pip=0.016,
                     z_ratio=0.50, tol=0.010, tol_in=0.0, env=(13.4, 12.6, 13.4), insert_wall=0.080),
    "sla":      dict(wall=0.060, hole=0.020, pin=0.024, ovh=10, bridge=1.14, escape=0.030, gap_sep=0.016, gap_pip=0.024,
                     z_ratio=0.95, tol=0.003, tol_in=0.003, env=(7.9, 4.9, 8.3), insert_wall=0.060),
    "sls_pa12": dict(wall=0.040, hole=0.060, pin=0.031, ovh=None, bridge=None, escape=0.14, gap_sep=0.016, gap_pip=0.024,
                     z_ratio=0.85, tol=0.012, tol_in=0.003, env=(6.3, 6.3, 11.6), insert_wall=0.25),
    "sls_pa11": dict(wall=0.040, hole=0.060, pin=0.031, ovh=None, bridge=None, escape=0.14, gap_sep=0.016, gap_pip=0.039,
                     z_ratio=0.85, tol=0.012, tol_in=0.003, env=(6.3, 6.3, 11.6), insert_wall=0.25),
    "sls_pa11cf": dict(wall=0.059, hole=0.060, pin=0.031, ovh=None, bridge=None, escape=0.14, gap_sep=0.016, gap_pip=0.039,
                     z_ratio=0.55, tol=0.012, tol_in=0.003, env=(6.3, 6.3, 11.6), insert_wall=0.25),
    "mjf_pa12": dict(wall=0.039, hole=0.020, pin=0.020, ovh=None, bridge=None, escape=0.079, gap_sep=0.016, gap_pip=0.028,
                     z_ratio=0.95, tol=0.010, tol_in=0.002, env=(14.0, 11.0, 14.0), insert_wall=0.25),
    "lpbf_ti":  dict(wall=0.040, hole=0.040, pin=0.039, ovh=40, ovh_big=50, bridge=0.040, ledge=0.020, hhole=0.24,
                     escape=0.08, gap_sep=0.020, gap_pip=0.030, stock=(0.020, 0.040), tol=0.005, tol_in=0.002,
                     env=(9.8, 9.8, 12.8), ar=8.0),
    "lpbf_al":  dict(wall=0.040, hole=0.040, pin=0.039, ovh=45, ovh_big=50, bridge=0.040, ledge=0.020, hhole=0.24,
                     escape=0.08, gap_sep=0.020, gap_pip=0.030, stock=(0.020, 0.040), tol=0.005, tol_in=0.002,
                     env=(9.8, 9.8, 12.8), ar=8.0, min_feature=0.030),
    "binder_jet": dict(wall=0.030, hole=0.030, pin=0.080, ovh=60, bridge=0.79, ledge=0.30, hhole=0.24, escape=0.06,
                     section_max=0.98, tol_pct=0.01, tol=0.020, env=(5.9, 3.9, 2.0), ar=8.0),
    "metal_fff": dict(wall=0.035, hole=0.050, pin=0.120, ovh=45, tol=0.010, env=(9.25, 2.69, 2.73), ar=6.0),
    "cff":      dict(wall=0.040, hole=0.060, pin=0.120, ovh=45, bridge=0.20, gap_sep=0.008, z_ratio=0.5,
                     fiber_w=(0.11, 0.14), fiber_run=1.77, tol=0.005),
}
```
Notes on the block: fdm envelope 10 in cube is a Bambu X1C-class estimate (gen); fdm_cf uses the H2S volume [F17];
z_ratio for SLA, SLS PA12 and MJF is (gen) from "near-isotropic" and the Z elongation data [F44][P4][P28];
`sla.wall` is the structural value (gen), printability floor is 0.008 [F28]; `tol` + `tol_in` x size is the
expected band for the tolerance check. Everything else is tagged in rules.md section 9 and the per-process sections.

## 3. Checks (each: what, how to compute on the solid, threshold, severity, message hint, source)

### P1. Build direction declared and sensible (all PRINTED)
- How: if `part.build` empty, try the six axis directions and pick the one with least down-facing area below the
  overhang limit; report it. If given, compare its down-facing area to the best axis.
- Fail: none. REVIEW when the declared build has over 1.5x the best axis's support area (gen).
- Message: "built along +Z: 2.3 sq in needs support; building along -Y needs 0.4 sq in".

### P2. Minimum wall (all PRINTED) [F2][F4][P1][P17][P25][L1][L5][P30]
- How: `wall_probe(shape)` (exists). Compare min reading with `PRINT[proc]["wall"]`.
- Fail under the process printability floor (FDM 0.020, SLA 0.008, SLS 0.024, MJF 0.020, LPBF 0.016, binder jet
  0.030); REVIEW under the structural value in the table.
- FDM extra: REVIEW walls between 1 and 2 line widths (0.018 to 0.035 in, or 0.026 to 0.052 on a 0.6 mm nozzle) [F4].
- Binder jet extra: REVIEW when wall is under the size rule (0.04 / 0.06 / 0.08 / 0.12 in for parts up to 3 / 6 / 8 /
  12 in long) [P31].

### P3. Overhang / downskin map (fdm, fdm_cf, sla, lpbf_*, binder_jet, metal_fff, cff) [F1][F28][L1][L3][L4][P30]
- How: for every face, normal n at a sample point; down-facing if n . build < 0. Overhang angle = 90 deg - angle(n,
  -build) measured from the build plane. Flag faces under `ovh`. Skip faces touching the bottom of the bounding box
  (they sit on the bed or plate). Sum flagged area = support area.
- FDM/SLA/fiber: REVIEW (supports scar the face; give area). LPBF: REVIEW; for faces over 1 sq in use `ovh_big`.
- LPBF extra: any face named in `gdt` or `stock` (seat, datum, seal) that is a downskin under 60 deg and has no stock
  is FAIL [L38] (gen threshold).

### P4. Bridge and ledge length (fdm, sla, lpbf_*, binder_jet) [F1][F28][L2][L4][P30]
- How: down-facing planar faces within 5 deg of the build plane: measure their shortest in-plane width (bbox of the
  face in the plane). Width over `bridge` = REVIEW (needs support or will sag). One-side-attached ledge wider than
  `ledge` = REVIEW.

### P5. Horizontal holes (fdm, lpbf_*, binder_jet) [F25][L1][L2][L3][P32]
- How: cylindrical faces (`_cyl`) with axis within 45 deg of the build plane. FDM: any such hole over 0.25 in without a
  flat or teardrop roof = REVIEW "teardrop or turn the hole vertical". LPBF and binder jet: dia over `hhole` (0.24 in)
  = REVIEW, over 0.39 in = FAIL unless the hole is in `stock` (bored after) or has a teardrop/diamond roof.

### P6. Minimum hole and pin (all PRINTED) [F2][F3][F28][P1][P21][L4][L5][P30]
- How: concave cylinders (holes) and convex cylinders standing proud (pins). Hole under `hole` = REVIEW "model
  undersize and drill"; under half of it = FAIL (won't open). Pin under `pin` = REVIEW (FDM: "use a steel dowel").
- FDM extra: pins under 0.20 in and posts under 0.08 in [F1][F3].

### P7. Enclosed voids and escape holes (sla, sls_*, mjf, lpbf_*, binder_jet) [P1][P24][L2][L5][P31][F35]
- How: shells of the solid other than the outer shell = closed cavities. For each cavity open to the outside, count
  openings (holes connecting cavity to outside) and their diameters.
- FAIL: a closed internal cavity (trapped powder or resin). FAIL: fewer than 2 openings of at least `escape`
  (SLA: 1 near the platform + 1 more). REVIEW: lattice cell openings under 0.31 in on Fuse [P2].

### P8. Gaps between bodies (assembly level, PRINTED parts) [F4][F32][P1][P20][L5]
- How: the plugin's clearance check, but the minimum for a pair where either part is printed is `gap_sep` for parts
  printed separately and `gap_pip` for parts printed in place (parts sharing a `kit` printed together).
- FAIL under the value; the 0.10 in moving clearance rule still applies on top for moving pairs.

### P9. Fits and tolerance callouts (all PRINTED) [F28][F31][P14][P29][L1][L16]
- How: parse `gdt` like `_tightest`. Expected band = `tol` + `tol_in` x largest part size (binder jet `tol_pct`).
- REVIEW when a callout is tighter than the band and the text lacks "ream", "bore", "machined" or "drill".
- LPBF: any bore or face in `stock` must be modelled with 0.020 to 0.040 in stock (compare its size to the nominal
  in `gdt`) [L16]. SLS bearing seats: REVIEW unless the note says "loose + retainer" or "finish pass" (plugin rule).

### P10. Threads on printed parts [F23][F34][P19][P29][L18]
- How: any helical thread modelled (rare; plugin models simplified screws) or any `gdt`/note "tapped" on a printed
  part. FDM/SLS: thread under #10 / M5 (FDM) or 1/4 / M6 (SLS, SLA) printed = REVIEW "tap after print or insert".
  LPBF: modelled thread = FAIL "pilot hole, tap or thread-mill after".
- SLA: note "heat-set" on a RES part = FAIL "bond the insert; resin won't reflow" [F34].

### P11. Insert bosses (fdm, fdm_cf, sls_*, mjf, cff) [F3][F18][F20][F21][P19]
- How: holes tagged as insert holes (note "heat-set" or the hardware module's insert list). Hole dia vs the insert
  table; blind depth at least insert length + 0.04 in; wall around the hole at least `insert_wall` beyond insert OD.
- FAIL hole outside the vendor's range; REVIEW thin boss.

### P12. Bed-contact edges (fdm, fdm_cf, metal_fff) [F1][F4][F7][P39]
- How: edges of faces lying on the bed plane (min along `build`). Fillet there = REVIEW "use a 45 deg chamfer about
  0.02 in"; no edge break at all = REVIEW (elephant foot).

### P13. Strength direction (fdm, fdm_cf, sls_pa11cf, cff, metal_fff) [F15][F44][F26][P9][P42]
- How: if the part has a load case (strength.py), find the principal tensile stress direction at the critical spot;
  if it is within 45 deg of `build`, divide the allowable by `z_ratio` and recompute SF. Impact loads across layers on
  FDM = REVIEW always (Z impact 23 to 38% of XY) [F14][F15][F16].
- Without a load case: REVIEW thin features (pins, snap arms, gear teeth, cantilevers) whose long axis is within
  45 deg of `build` [F33].

### P14. Aspect ratios (lpbf_*, binder_jet, metal_fff, mjf, cff) [L2][P30][P36][P20][P40]
- How: free-standing walls and pins: height along the free direction / thickness. REVIEW over `ar` (LPBF and binder
  jet 8, binder-jet walls under 0.04 in 4, metal_fff 6, cff posts 5). MJF cantilever under 0.039 in wide: L/W over 1.

### P15. Section mass and warp (all PRINTED) [L21][P17][P20][P25][P30][F37]
- LPBF: any solid section parallel to the plate over about 1 sq in = REVIEW (curl, plate lift) (gen from [L21]).
- SLS/MJF: flat plate over 10:1 aspect, or walls over 0.12 in where accuracy matters = REVIEW; MJF solid over 0.8 in =
  REVIEW "hollow or rib".
- Binder jet: section over 0.98 in in more than two axes = FAIL.
- SLA: large face within 5 deg of the build plane = REVIEW "tilt about 45 deg"; slice-area jumps over 3x between
  adjacent 0.05 in slices = REVIEW (gen threshold).

### P16. Build envelope (all PRINTED) [F17][F45][P1][P24][L29][P30][P38]
- How: oriented bounding box along `build` vs `env` (allow any rotation about `build`). FAIL over; REVIEW within 0.2 in.
  Fuse: also subtract the R 0.63 in chamber corners [P1].

### P17. Inside corners (sls_*, mjf, binder_jet, lpbf_*) [P14][P17][P30][L3]
- SLS/MJF: inside radius under 0.016 in = REVIEW (prints rounded anyway; stress corners want 0.08 in).
- Binder jet: acute edge under 70 deg or edge radius under 0.020 = REVIEW.
- LPBF: radius under 0.10 in at the plate contact or a big section change = REVIEW [L3][L4].

### P18. Text and fine detail (all PRINTED) [F2][F28][P1][L1][P30]
- Embossed/engraved features thinner or shallower than: FDM 0.04, SLA 0.004 raised / 0.006 engraved, SLS 0.012 deep
  and 0.12 in tall, LPBF 0.015 deep, binder jet 0.020 deep and 0.08 tall = REVIEW.

### P19. Fiber can fit (cff) [P40][P41]
- Features meant to carry fiber narrower than 0.11 in (loops) or 0.14 in (open ends, gear teeth), or straight runs
  under 1.77 in = REVIEW "fiber won't route here".

## 4. Process-choice check (all parts) [X9][X10][X4][X31][X48]
- Inputs: `part.process`, `part.qty` and a new module field for yearly volume (`m.volume_per_year`, default 1).
- REVIEW when the chosen process is outside its economic band for that volume, with the cheaper candidates named:
  printing above about 2,000 per year (consider molding) [X4]; CNC above about 2,000 per year on a shell-shaped part
  (consider casting) [X10]; die casting or MIM under 5,000 or 20,000 per year (tooling won't pay back) [X10][X48];
  LPBF on a plain prismatic part with no internal features (machine it) [L27].
- REVIEW when a tolerance in `gdt` is tighter than the process band in selection.md section 3 and no secondary
  operation is named.
- Output: one line per part: "C-06 idler: cnc_mill fits qty 4 (band 1 to 500); at 2,000/yr consider PM gear blank".

## 5. Suggested order in dfm_issues
P1 (needs build) -> P16 -> P2 -> P3 -> P4 -> P5 -> P6 -> P7 -> P17 -> P14 -> P15 -> P9 -> P10 -> P11 -> P12 -> P13 ->
P18 -> P19; then section 4 for every part. Cheap ones first; P7 and P13 are the costly ones.
