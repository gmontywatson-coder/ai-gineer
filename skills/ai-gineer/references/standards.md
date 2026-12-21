# Catalog numbers (read with lib/aigineer/standards.py)

## Names
- Onshape part name: `<PN> <plain name>_<MAT>`, e.g. `C-06 Idler 58T 32DP_AL`, `ACT-12 Rocker fork_TI`.
- PN prefix = section letter or code; suffix letters for the parts of one kit (`C-11a`, `C-11a-in`).
- Material codes: AL aluminum (alloy in the BOM grade column), FE steel, TI titanium, MG magnesium cast,
  BRZ bronze/brass, PA12 SLS nylon, PC polycarbonate, XYZ FDM plastic, RES SLA resin,
  RUB rubber/urethane, SC space claim (belt/chain sweep, motor envelope, mesh partner). Add a code in
  `standards.py` before using it.

## Fasteners
- No team default. The module CONSTRAINTS.md names the size and the head. Use a vendor's size where that part dictates it.
- Model simplified screws: head + shank at major dia, no threads, stock lengths only (`stock_length`).
- Holes: tapped at the tap drill, clearance at close or free drill (`SCREWS`), counterbores and
  countersinks at real sizes. One plate tapped, the mating plate free-fit (0.201 for #10).
- Thread engagement: 1.5 d in aluminum, 2 d in magnesium, 1 d in steel; Helicoil in magnesium.

## Bearings and shafts
- Bearings from `BEARINGS` (Fast Eddy, WCP, VXB) as inner race, outer race, rolling band (one `kit`).
- Fits: press where the ring turns relative to the load, slip where it does not; limits in the note.
  Printed housings: deliberately loose + retainer, or a finish pass. Say which.
- A flanged bearing is installed the way its vendor says. That is not a default bearing.
- Hex: 1/2 hex, ThunderHex (1/2 rounded hex, 13.8 mm OD), 3/8 hex, 5/8 hex (`HEX`).

## Gears, pulleys, belts
- Spur gears: DP, 20 deg full depth unless the vendor set is 14.5 (WCP 20DP 14.5 sets). Real involute
  teeth on custom gears; thin each gear's teeth for backlash (SPEC mesh table).
- Pick a centre distance mode for every mesh in the SPEC:
  - running (slop is fine): extra centre distance. A published band at 20 DP is +0.0015 to +0.003.
    Any other pitch is an estimate until the project confirms it.
  - precise (shifters, steering, encoders, anything that must not slop): nominal centre distance,
    backlash from tooth thinning only.
  An idler meshing two gears has one tooth thickness: thin it for the tighter mesh and give the
  looser mesh its slop by centre distance.
- Every gear, pulley, sprocket also gets a simplified model: OD disk with a 0.020 deep groove on each
  face from root dia to pitch dia (`simple_disk`), used for layout and as mesh-partner space claims.
- Pulleys: 3 mm flanges 3 mm over the OD, 2x2 mm chamfer on the belt side of each flange, 16 mm clear
  between flanges for 15 mm HTD 5 mm belt, tooth count debossed ("16T") on printed pulleys.
- Belts and chains: a space claim body (material SC) for the swept volume; choose a stock tooth count
  and set the centre distance from it (`center_for_teeth`), with an adjuster (slots or vernier).
- Motor shafts are used as made (never cut). Kraken SplineXS bores are a tight slip fit over the
  usable shaft length; retain with washer + screw into the shaft.

## Processes (not team choices)
- The process comes from `references/process-select.md` and the part's role. A preferred alloy, a preferred
  first stage, or a preferred shop route is a line in the module CONSTRAINTS.md, or it is not decided.

## Clearance
- 0.10 in between parts that move relative to each other. Designed running gaps inside a gearbox
  (bearing-located) may be 0.03, declared pair by pair with a reason. Every gap at worst case.
