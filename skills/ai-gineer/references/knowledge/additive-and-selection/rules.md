# Additive manufacturing rules (FDM, SLA, SLS, MJF, metal LPBF, binder jet, bound metal, fiber composites)

How to read this: inches throughout, tags point to `sources.md` (F = FDM/SLA, P = powder polymer and binder jet,
L = metal LPBF, X = selection). (gen) = general practice, no page read gave the number. Where sources disagree the
range is given with both tags; design to the conservative end unless the shop gives its own number.
Process keys used here match the plugin's `standards.PROCESS` style: `fdm`, `fdm_cf`, `sla`, `sls_pa12`, `sls_pa11`,
`sls_pa11cf`, `mjf_pa12`, `lpbf_ti`, `lpbf_al`, `binder_jet`, `metal_fff`, `cff` (Markforged continuous fiber).
`checks.md` turns the measurable rules into gate specs; `selection.md` says when to pick each process.

## 0. Rules that hold for every printed part
- **Pick the build direction before drawing.** Every printed part gets a declared build vector (`build=(0,0,1)` in
  the part spec, like `pull=` on castings). Overhangs, holes, strength and finish all follow from it. (gen)
- **Loads along the layers, never peeling them apart.** Tension and bending run in XY; Z only takes compression or
  clamp load [F26][F7]. If no single orientation keeps the main loads in XY, split the part [F7].
- **Critical fits in the XY plane**: printers are most accurate there [F7][F2]. Gear and pulley axes vertical (Z) so
  teeth, bore and hub torque sit in XY (gen, from [F7][F26]).
- **Don't print fits you can machine.** Bearing seats, dowel holes and anything tighter than about +/-0.005 in get
  printed undersize and are reamed, bored or machined [F1][P29][L16]. Threads are tapped or thread-milled after
  printing, or take inserts, except large coarse threads (1/4-20 and up) [F23][F34][P29][L18].
- **Fatigue lives at the surface.** As-printed surfaces start cracks; machine or polish highly stressed faces on
  metal parts [L13][L12].
- **Never pre-scale for shrink.** SLS, binder jet and bound-metal software scale the part; model nominal [P14][P30][P35].
- **Hollow = escape holes.** Any closed cavity needs at least two drain/escape holes sized for the process (table in
  section 9) [P1][L2][F35].
- **Cost scales with Z height, support volume and solid volume**, not part count on a full plate. Shell or rib
  thick sections, orient for the lowest support area, nest parts [L25][L26][L27].

## 1. FDM / FFF (`fdm`: PLA, PETG, ABS/ASA, PC; `fdm_cf`: PETG-CF, PA6-CF, PAHT-CF on a Bambu-class printer)

### Walls and small features
- Walls are whole multiples of line width: 0.4 mm nozzle line about 0.018 in, so 2 lines 0.035, 3 lines 0.053,
  4 lines 0.071 in. Never between 1 and 2 lines [F4].
- Load-carrying walls at least 0.047 to 0.059 in; absolute floor about 0.020 in [F2][F6][F3]. Ribs 0.059 in or more [F2].
- Structural FRC parts: 4 or more perimeters (about 0.07 in). Strength comes from walls, not infill: in CNC Kitchen
  hook tests 2 perimeters held about 44 lb, 4 held about 73 lb [F19]. Bambu suggests 5 to 6 walls at 25% infill for
  nylon-CF structure; keep infill at or under 50% to limit shrink [F11].
- CF filaments run a 0.6 mm nozzle (line about 0.026 to 0.030 in); scale every line-width rule up [F11][F12].
- Holes under about 0.08 in: model undersize and drill [F2][F6]. Pins under 0.20 in print as perimeters only and are
  weak: fillet the root, or press a steel dowel instead [F1][F7]. Posts 0.08 in and up; tapped holes 0.15 in and up [F3].
- Text: 0.04 in stroke and height minimum, 0.047 to 0.059 in for legible text, on a face parallel to the bed [F2][F3].

### Overhangs, bridges, orientation for printability
- Design limit 45 deg from vertical; tuned, well-cooled printers reach 60 to 75 deg; Bambu rates PA6-CF about 70 deg
  [F1][F6][F4][F15].
- Bridges: 0.20 in guaranteed, about 0.4 in typical, up to 1.6 in for PA6-CF; design to 0.20 in [F1][F6][F15].
- Bed edges get a 45 deg chamfer (about 0.02 in), never a fillet: a fillet at the bed is a steep overhang and the
  chamfer hides elephant foot (about 0.008 in) [F1][F4][F5][F6]. Fillet the vertical edges instead to reduce warp [F7].
- Horizontal holes: teardrop (45 deg roof) or flat-topped, or turn the part so the hole is vertical [F25][F1].
- Downward-opening counterbores: one or two layer sacrificial bridge, drilled out after [F25].
- Supports scar the face they touch: keep them off mating, sealing and seen faces, or split the part [F4][F1].
- Chamfer hole entries and mating edges to ease assembly [F4][F7].

### Strength anisotropy (numbers for the strength check)
| Material (Bambu datasheet) | XY tensile | Z tensile | Z/XY | Z impact / XY |
|---|---|---|---|---|
| PLA Basic | 5.7 ksi | 5.1 ksi | about 0.90 | n/a [F13] |
| PETG-CF | 8.6 ksi | 5.5 ksi | about 0.64 | 0.26 [F14] |
| PAHT-CF | 12.8 ksi | 9.3 ksi | about 0.73 | 0.23 [F16] |
| PA6-CF | 14.8 ksi | 7.0 ksi | about 0.47 | 0.38 [F15] |
- Use Z = 0.5 x XY for CF grades in strength checks; Formlabs cites one FDM study at about 0.55 [F44]. Z stiffness
  is also about half (PA6-CF flexural 2240 vs 5460 MPa) [F15].
- Never put impact or shock across layers: Z impact is only 23 to 38% of XY [F14][F15][F16].
- Snap arms and cantilevers flex in XY; printed in Z they lose about half their elongation [F33].
- L-brackets stand on their edge so both legs are in XY; bolt clamp loads through Z are fine (compression) (gen,
  from [F26][F27]).

### Size accuracy, holes and fits
- Holes print small. Use the slicer's XY hole compensation per side: PLA 0.002, PETG and ABS 0.004, nylon 0.006 in
  (diameter grows by twice that) [F8][F9]. Without compensation add 0.004 to 0.010 in to clearance holes (gen).
- Tolerance: industrial FDM about +/-0.005 in, desktop about +/-0.008 in; generic FDM +/-0.5% with a +/-0.020 in
  floor [F2][F4][F31]. Z faces snap to layer height (0.004 to 0.012 in) (gen).
- Fits (diametral clearance, calibrated XY holes): press 0 to 0.002, close 0.002 to 0.004, free 0.004 to 0.008 in
  [F7]. Hobby printers without compensation: add 0.004 to 0.008 in (gen). FRC practice: about 0.010 in hole clearance,
  zero clearance is a press fit [X72].
- Print-in-place gap 0.012 in minimum, 0.024 in safer [F4][F6]. Separately printed mating parts about 0.020 in total [F32].
- Warp: ABS, ASA, PC and all nylons need an enclosed, heated-chamber printer; avoid sharp outside corners and big
  thick slabs in them [F10][F6][F7]. Large nylon parts that lift: 15 to 60% infill, concentric or spiral pattern [F11].

### Threads and fasteners in FDM
- Heat-set inserts are the default for anything bolted more than once [F47][F7]. Straight hole; blind depth = insert
  length + 0.04 in; install 18 to 36 F above print temperature, push 90% with the iron, finish flush with a cold flat
  tool [F18][F47].
- Inch insert holes (check the exact part number; vendors differ by up to 0.04 in):

  | Thread | Hole (Albany) | Hole max (McMaster, tapered) | Insert OD | Min boss OD |
  |---|---|---|---|---|
  | #4-40 | 0.129 | 0.157 | 0.175 | 0.250 |
  | #6-32 | 0.166 | 0.191 | 0.218 | 0.312 |
  | #8-32 | 0.196 | 0.221 | 0.250 | 0.375 |
  | #10-24 / #10-32 | 0.213 | 0.252 to 0.255 | 0.281 | 0.406 |
  | 1/4-20 | 0.323 | 0.315 | 0.375 | 0.531 |

  [F20][F21]. Metric holes: M3 0.157 to 0.173, M4 0.209 to 0.220, M5 0.252, M6 0.299 to 0.315 in [F21][F22][F18].
- Boss wall: production rule 0.080 in or more beyond the insert OD on every side [F3]; vendor minimum about 0.025 to
  0.06 in [F21]. Around a plain screw hole, at least one screw diameter of wall (#10: about 0.19 in) [F23].
- No printed threads under #10 / M5; prefer a tap-drill hole tapped after printing [F23][F3].
- Captured nuts: pocket 0.008 in over across-flats (0.004 per side), axis vertical so the hex prints true [F23] (gen).
- Thread-forming screws: maker's pilot, or about 0.86 to 0.92 x nominal diameter in PC-type plastics; no countersunk
  heads in thermoplastic (they split the boss); torque at most half the strip torque [F24].

### Materials (pick for the job)
- PLA: easy, but HDT about 129 F at 264 psi: never near motors, in hot cars or under sustained load [F10][F13].
- PETG: tougher and more heat tolerant than PLA, low warp; the usual FRC robot plastic with PETG-CF [F10][X71].
- PETG-CF: 8.6 ksi XY, HDT about 154 F at 264 psi, hardened nozzle [F14].
- PA6-CF: 14.8 ksi XY, 640 ksi modulus, HDT about 327 F; absorbs up to 2.35% water; needs an enclosure at 113 to
  140 F and drying at 176 F for 8 to 12 h [F15][F10].
- PAHT-CF: 12.8 ksi XY, HDT about 338 F, only 0.88% water uptake: best nylon-CF for wet or humid use [F16].
- Wet nylon is weaker and softer but tougher in impact [F11]. Annealing nylon-CF at 248 to 266 F for 5 to 8 h adds
  about 10 to 20% but can warp it: leave stock on bores [F11].
- FRC teams report CF mostly adds stiffness, not strength; PC-CF and CF-PET for gears and pulleys; never print motor
  pinions; pulleys may need 6 walls / 100% infill and a metal hex insert [X71][X40].

## 2. SLA resin (`sla`: Formlabs Form 4 / Form 3 numbers, the most published)

### Minimum features (Form 4 / Form 3, Grey, 50 um layers; Form 2 column is the conservative fallback)
| Feature | Form 4 / 3 | Form 2 / unknown resin |
|---|---|---|
| Wall | 0.008 | 0.016 |
| Unsupported overhang length | 0.20 | 0.12 |
| Overhang angle from horizontal | 10 deg | 19 deg |
| Bridge (0.20 x 0.12 beam) | 1.14 | 0.83 |
| Hole (any axis) | 0.020 | 0.031 |
| Gap / clearance | 0.016 | 0.020 |
| Embossed / engraved detail | 0.004 / 0.006 | 0.004 / 0.016 |
| Drain hole | 0.030 | 0.14 |
[F28][F29][F30]
- Those are printability limits. Structural walls in Tough resins: 0.06 to 0.08 in or more (gen). Thin walls soak up
  IPA in the wash and soften [F28][F29].

### Orientation, supports, hollowing
- Tilt parts about 45 deg; never a large flat face parallel to the tank (it dimples and curls) [F37][F38].
- Keep each layer's area small and avoid sudden jumps in cross-section (H-, C- and box sections bow) [F37][F38].
- Supports mark down-facing surfaces: point mating, sealing and cosmetic faces away from them [F37][F42].
- Cupping: any closed or up-facing concave cavity becomes a suction cup; add drain holes or split and bond [F36][F37].
- Hollowed parts: one drain hole near the platform plus at least one more [F35]. Robot parts are usually better solid
  or ribbed in CAD (gen).
- Wash, then post-cure; properties depend on the cure. Support heavy parts during cure [F42][F37].

### Tolerance and fits
- Form 4: +/-0.15% (floor 0.0008 in) to 1.2 in, +/-0.2% to 3.1 in, +/-0.3% to 5.9 in; machine anything tighter
  than about 0.001 in [F28][F31].
- Mating clearance: 0.008 in for features under 0.031 sq in, 0.016 in for larger; under 0.008 becomes a press fit.
  Print-in-place 0.012 to 0.024 in, but Formlabs advises against it (trapped resin) [F32].
- SLA is nearly isotropic: orientation matters for finish and accuracy, much less for strength [F44].

### Threads and inserts in resin
- Printed threads only at 1/4-20 / M6 and up [F34]. Tap with plastic taps; self-tapping screws only in Tough and
  Durable (Rigid cracks); Tough 1500 suits self-tapping bosses [F34][F39].
- **No heat-set inserts in resin** (thermoset, won't reflow): bond inserts with thick CA or epoxy, or use a captured
  nut with a drop of CA [F34][F18].

### Resin choice
- Impact or crash: Tough 1500 (155% elong., HDT about 151 F) or Tough 1000 (highest impact) [F39].
- General structure: Tough 2000 (5.9 ksi, 261 ksi modulus, ABS-like; creep 1.3% after 2 weeks at 580 psi) [F39][F40][F48].
- Stiff or hot, no impact: Rigid 10K (12.8 ksi, 1,600 ksi modulus, HDT 198 F at 264 psi, under 2% elong.) [F40][F41].
- Durable: low friction but HDT about 106 F, no sustained load [F42]. High Temp: glass-brittle [F40].
- Sun (UV plus heat) embrittles resin: paint or cover load-bearing resin parts [F43]. Keep resin away from hot
  motors and regulators (gen, HDTs from [F39][F42]).
- Build volumes: Form 4 7.9 x 4.9 x 8.3 in; Form 3L 13.2 x 7.9 x 12.6 in [F45][F36].

## 3. SLS nylon (`sls_pa12`, `sls_pa11`, `sls_pa11cf`: Formlabs Fuse 1+ numbers first)

### Features
- Min wall: vertical 0.024 in, horizontal 0.012 in (cosmetic only); structural floor 0.040 in; best band for low warp
  0.040 to 0.15 in, kept uniform [P1][P2][P14][P16][P17].
- Walls over about 0.12 in hold heat and pull holes undersize (hoop shrink) where accuracy matters [P17].
- Min pin 0.031 in (at 2:1 length); min hole 0.039 in on the Fuse, 0.059 in at bureaus; default 0.06 in, small
  holes built vertical [P1][P14][P18]. About 0.12 in of wall around a hole [P18].
- Natural corner radius about 0.016 in: model at least that inside, over 0.08 in in stressed corners [P14][P17].
- Text: embossed 0.18 in tall x 0.012 in proud; engraved 0.12 in tall x 0.012 in deep (Fuse) [P1][P2].

### Clearances, escape holes, warp, size
- Separately printed mating parts: 0.008 in (small faces) / 0.016 in (large). Print-in-place PA12: 0.012 / 0.024 in;
  PA11 and TPU: 0.039 in. Faces that must not fuse: 0.039 in min, 0.079 in rec [P1][P2].
- Every cavity: 2 or more escape holes, each 0.14 in or larger; cleanable passages 0.10 in ID minimum, no sharp bends
  [P1][P2][P3][P14][P17].
- Large flat plates warp: rib them, or orient about 20 deg off the bed [P2][P14].
- Nesting gap 0.20 in (0.12 in for Nylon 12 White) [P1][P2]. Lattice openings 0.31 in for the Fuse Sift [P2].
- Fuse 1+ largest PA12 part about 6.3 x 6.3 x 11.6 in, chamber corners are R 0.63 in; bureaus to about 19 x 19 x 22
  [P1][P2][P16].
- Tolerance: about +/-0.3% with a +/-0.012 in floor; bureaus quote +/-0.003 + 0.001/in up to +/-0.015 in; design fits
  to the looser number [P14][P16][P17].

### Materials
- Nylon 12: 7.3 ksi, 1.9 GPa, elongation 8 to 11% XY and 5 to 6% Z, HDT 189 F at 264 psi [P4][P5]. Mildly anisotropic:
  bend snaps and hinges in XY [P4][P2][P10].
- Nylon 11: 7.1 ksi, 40% elongation, best impact, but HDT only 115 F at 264 psi: use for hinges, snaps, crash
  parts, not hot loaded ones [P7][P5].
- Nylon 12 GF: 5.5 ksi, 2.8 GPa, 3 to 4% elongation, HDT 235 F: stiff and brittle [P6][P5].
- Nylon 11 CF: 10 / 7.6 / 5.5 ksi in X / Y / Z, modulus 5.3 / 2.8 / 1.6 GPa, HDT 352 F; strongly anisotropic (main
  strain along X); electrically conductive, keep off exposed electronics [P8][P9][P10].

### Hinges, snaps, threads, bearing seats
- Living hinge 0.012 to 0.031 in thick, 0.20 in or longer, about 30 to 50 cycles; use PA11 [P15][P14][P17].
- Snap arms tapered (thick root), bent in XY; strain well under the Z elongation (about 2% PA12, 1% PA12 GF) [P10][P2] (gen).
- No functional printed threads under 1/4 in / M6; tap after printing (tap drill M3 0.098, M4 0.130, M5 0.165,
  M6 0.197 in) or use heat-set inserts with about 0.25 in of material around them, boss 2 to 3x insert OD
  [P19][P29][P17][P23].
- Bearing seats: print 0.04 in or more undersize and bore/ream, or 3 crush ribs; target 0.002 to 0.004 in
  interference after finishing [P29] (gen). Plugin rule stays: loose fit + retainer, or a finish pass.

## 4. HP Multi Jet Fusion (`mjf_pa12`)
- Differences from SLS: near-isotropic (PA12 7.3 ksi in XY and Z, elongation 17% XY / 9% Z), smaller holes and pins
  (0.020 in), smaller escape holes (2 x 0.079 in rec, 0.039 in min), gray parts normally dyed black, slightly looser
  stated tolerance, usually cheapest per part at quantity [P26][P27][P28][P21][P24].
- Walls: 0.039 in structural; hollow anything thicker than about 0.8 in, hollow walls 0.08 to 0.12 in [P25][P20].
- Mating parts 0.016 in total gap; print-in-place 0.028 in (0.012 in where walls are under 0.12 in) [P20][P24].
- Tolerance about +/-0.008 in to 3.9 in then 0.2% (about IT13); bureaus +/-0.010 to +/-0.012 in over the first inch
  [P24][P23][P26][P21].
- Warp: flats over 10:1 aspect, avoid letter-size plates [P20][P21][P25]. Max part about 14 x 11 x 14 in [P24][P26].
- Fusing agent is carbon: check before using MJF for RF windows or insulators [P23].

## 5. Metal laser powder bed fusion (`lpbf_ti` Ti-6Al-4V, `lpbf_al` AlSi10Mg; also 316L, 17-4PH, Scalmalloy, A20X)

### Overhangs and downskins (angles from the build plate)
- Self-supporting: Ti64 40 deg, AlSi10Mg 45 deg, 316L and copper 55 deg; large flat-ish areas need 50 deg (Ti/Al) or
  60 deg (steel); above 60 deg anything builds [L1][L3][L4].
- Downskins are rough (Ti64 Sa about 550 to 1,850 uin vs 350 on vertical walls): never put a seat, seal or sliding
  face on a downskin without machining stock [L38][L8] (gen).
- Sideways ledge without support: 0.020 to 0.030 in. Bridge: 0.040 in safe (0.04 to 0.08 in quoted) [L2][L4][L5][L1].
- Faces above about 20 deg from horizontal avoid visible stair-steps [L2].
- Replace round overhanging fillets with an elliptical (3:1) or 45 deg-tangent fillet: halved predicted distortion in
  Ti64 [L22]. Radius 0.10 to 0.20 in at the plate and at section changes [L3][L4].

### Holes, walls, gaps
- Vertical holes always fine. Horizontal round holes build without support to 0.24 to 0.31 in; above about 0.39 in
  use a teardrop or diamond (45 deg roof) [L2][L3][L4][L1]. Internal channels: round 0.30 in or less, or any size with
  a teardrop roof [L1].
- Min printed hole 0.040 in; smaller holes are drilled after [L4][L5][L2][L16].
- Min wall 0.040 in structural (0.047 in free-standing on one edge); pin 0.039 in; height-to-thickness 8:1 max
  [L1][L2][L5][L17]. Aluminium min feature 0.030 in [L1].
- Feature spacing 0.020 in; print-in-place 0.020 to 0.024 in, use 0.030 in in Ti/Al so powder blows out (gen) [L5].
- Engraved text 0.015 to 0.020 in deep, 10 to 14 pt [L1][L5].

### Powder and supports
- Every cavity: 2 or more escape holes of 0.08 to 0.20 in [L2][L5]; open lattice skins; lattice struts over 45 deg [L1][L35].
- Supports conduct heat and anchor against residual stress as well as holding overhangs [L20]. Put them only on faces
  that get machined; never inside bores a tool can't reach [L16][L7].
- Avoid big solid slabs parallel to the plate and sudden section changes (curl, cracking, plate lift) [L21][L17].
- Don't print threads (supports land between teeth): pilot hole or solid, then tap or thread-mill [L18][L19].

### Heat treatment and properties (design inputs)
- Stress relieve before support removal or plate cut-off [L3][L1]. Ti64: 1,472 F 2 h in vacuum [L8]. AlSi10Mg:
  518 F 90 min [L9]; T6 986 F 30 min, quench, 329 F 6 h [L9].
- Ti64 stress relieved: YS 141 to 155 ksi, UTS 157 to 167 ksi, 12 to 15% elong. HIP: YS 129 to 133, UTS 145 to 148,
  16% [L8]. As-built Ti64 has low ductility: never use it as-built on drivetrain parts [L15][L14].
- Ti64 fatigue: machining raised the endurance limit about 3x; HIP adds nothing on as-printed surfaces and 10 to
  20% on machined ones [L13]. At 10^5 cycles R = -1: as-built 28 to 36 ksi, ground 40 to 44, HIP + ground 52 to 60
  ksi [L12]. Rule for forks and cam rings: HIP (or at least stress relief) and machine every highly stressed face.
- AlSi10Mg: stress relieved YS 29 / UTS 45 ksi / 9%; as-built 36 / 57 / 3.9%; T6 33 / 42 / 7.2% [L9][L10].
  Low-temperature anneals lower fatigue; use about 9 ksi amplitude as a conservative limit until tested [L11] (gen).
- Scalmalloy YS 69 / UTS 73 ksi / 11.7% [L30]; A20X YS 64 / UTS 74 ksi / 13% [L31]; 17-4PH about 181 / 196 ksi / 5%
  (H900 likely) [L34]; 316L YS 72 ksi, 55% elong., tough but low strength [L32].

### Accuracy, finish, machining
- As-built tolerance: +/-0.003 in + 0.001 in/in at best; default +/-0.005 in + 0.002 in/in [L1][L17][L2].
  Post-machined features hold about +/-0.001 in [L1]. Ra as built 200 to 400 uin [L1][L27].
- Stock: 0.010 in minimum to clean up, 0.020 in to sound metal, 0.040 in on downskins, large parts and anything far
  from the plate [L16] (gen defaults). Bores and bearing seats printed 0.030 to 0.040 in under and bored (gen, [L16]).
- Plan the plate cut (wire EDM, about 0.040 in) into the design; add fixture bosses or tabs for machining; machine
  big flats first and use them as datums [L16][L17][L27]. Machine only functional faces [L16].
- Build volumes: EOS M 290 9.8 x 9.8 x 12.8 in; Protolabs 9.6 x 9.6 x 13.0 in normal [L29][L1].

### Using LPBF well (where the "new flare" comes from)
- If a part is easily machined, machine it; use LPBF where more metal would be cut away than kept, or where it
  consolidates parts [L27].
- Consolidate fixed assemblies into one part; compare its tolerance to the old stack, not to one machined part
  [L28][L27]. Topology-optimised brackets save about 25% [L3].
- Bearing seats and gear faces: print near-net with stock, stress relieve / HIP, then bore and face in one setup from
  printed datums (gen, [L16][L27]). Teardrop or diamond lightening holes in fork webs instead of round ones over
  0.24 in (gen, [L1]).

## 6. Binder jet metal (`binder_jet`: 316L, 17-4PH, bronze-infiltrated steels)
- Sinter shrink about 3% to over 20%, more in Z; tolerance about 1% with a 0.020 in floor: machine critical faces
  [P30][P32][P31].
- Best for small parts: ideal under 5.9 x 3.9 x 2.0 in, many vendors prefer under 2 in cube; max section 0.98 in,
  and not over that in more than two axes [P30][P32].
- Min wall 0.030 in (fragile to 0.08 in); main wall grows with size: 0.04 in to 3 in long, 0.06 to 6 in, 0.08 to 8 in,
  0.12 to 12 in [P30][P31]. Height-to-thickness 4:1 under 0.04 in walls, 8:1 otherwise [P30].
- Holes 0.030 in min, depth 4:1 (to 0.08 in dia) or 8:1; horizontal holes over 0.24 in teardrop [P30][P32].
- Sag: overhangs over 0.30 in and bridges over 0.79 in need sinter supports; faces more than 30 deg off vertical too.
  Design a flat face for the ceramic setter; keep sections even [P30][P31][P32].
- No acute edges under 70 deg; edge radius 0.020 in min; inside fillets about equal to the wall [P30][P31].
- Density 96 to 97% sintered; HIP for full density [P32][P33].

## 7. Bound-metal extrusion (`metal_fff`: Markforged Metal X, Desktop Metal Studio)
- Scaled 17 to 25% for sinter; Sinter-1 furnace limits parts to about 9.25 x 2.69 x 2.73 in; Studio about
  6 x 6 x 4.3 in recommended [P35][P38].
- Wall 0.03 to 0.04 in min; shell solid sections over about 0.2 to 0.4 in; never machine off more than half the shell
  [P35][P39][P36].
- Holes 0.04 to 0.06 in min, print 0.012 to 0.014 in oversize or machine; tap below M8 to M10 [P36][P37][P35].
- Overhangs past 40 to 45 deg need supports; walls 6:1 to 8:1; bottom edges chamfered 0.02 to 0.04 in [P36][P35][P39].
- Metal X 17-4PH: UTS about 152 ksi, YS 109 to 116 ksi, 4 to 6% elong., 96% dense [P37].

## 8. Markforged continuous fiber (`cff`: Onyx + CF / GF / Kevlar)
- Fiber far from the neutral axis (top and bottom), loads in XY; balance the layup or it warps [P42].
- Baseline: 2 to 4 fiber layers top and bottom, 2 concentric rings around walls and around Z bolt holes; 4 plain
  layers around each fiber group [P42][P40].
- Fiber needs width: 0.11 in for loops, 0.14 to 0.15 in for open features or gear teeth; runs 1.77 in or longer;
  reinforced posts 0.38 in [P41][P40].
- Clamp through Z with a bolt and ring the hole with fiber; heat-set inserts, not printed threads [P42][P40].
- Fits: press 0 to 0.002, close 0.002 to 0.004, free 0.004 to 0.008 in diametral [P40].

## 9. Quick table: minimums by process (inches)
| Process | Struct. wall | Min hole | Min pin | Overhang limit | Bridge | Escape holes | Mating gap | Print-in-place | Tolerance |
|---|---|---|---|---|---|---|---|---|---|
| fdm / fdm_cf | 0.047 to 0.059 (4 lines) | 0.08 (drill smaller) | 0.20 strong / 0.08 post | 45 deg from vertical | 0.20 | n/a | 0.020 | 0.012 to 0.024 | +/-0.005 to 0.020 |
| sla (Form 4) | 0.06 to 0.08 (gen) | 0.020 | 0.012 wire | 10 deg from horiz. | 1.14 | 2 x 0.030+ | 0.008 / 0.016 | 0.012 to 0.024 (avoid) | +/-0.15 to 0.3% |
| sls_pa12 (Fuse) | 0.040 | 0.06 | 0.031 | none (self-supp.) | n/a | 2 x 0.14 | 0.008 / 0.016 | 0.012 / 0.024 | +/-0.3%, min 0.012 |
| mjf_pa12 | 0.039 | 0.020 | 0.020 | none | n/a | 2 x 0.079 | 0.016 | 0.028 | +/-0.008 to 0.012 |
| lpbf_ti / lpbf_al | 0.040 | 0.040 | 0.039 | 40 / 45 deg from plate | 0.040 | 2 x 0.08 to 0.20 | 0.020 | 0.030 (gen) | +/-0.005 + 0.002/in |
| binder_jet | 0.030 to 0.12 by size | 0.030 | 0.08 practical | 30 deg off vertical | 0.79 | 0.06 | n/a | n/a | 1%, min 0.020 |
| metal_fff | 0.03 to 0.04 | 0.04 to 0.06 | 0.12 | 40 to 45 deg | n/a | n/a | 0.012 to 0.024 | 0.012 | machine fits |
Sources as tagged in the sections above.

## 10. Post-processing
- SLS/MJF: bead blast is standard (as printed about 100 to 470 uin) [P16][P17][P23][P29]. Dye at 176 to 194 F, 20 to
  25 min, properties unchanged; blast before dyeing [P13]. Vapor smoothing cuts Ra 63 to 81%, seals the surface
  (fuel and oil uptake 5 to 20x lower), strength -2% to +13% [P11][P12].
- Machining printed nylon: leave 0.020 in or more (more on Z faces); holds about +/-0.002 in; machine anything
  tighter than +/-0.010 in XY or +/-0.016 in Z; sharp positive-rake tools, air cooling; inspect at 68 to 73 F
  (PA12 expands 56 to 83 uin/in/F) [P29].
- Coatings and paint change fits: leave clearance on snaps and press fits [P26][P10].
- Metal LPBF: stress relieve on the plate, then cut off (wire EDM), then HIP if specified, then machine fits, then
  finish (blast, anodise for Al) (order from [L3][L16][L8]; finish gen).
