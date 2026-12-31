---
description: Design rules for cut plate (laser, waterjet, plasma, router, punch), bent sheet metal, hardware, tube and extrusion, welding and finishing, with inches and source keys; adds to references/dfm.md, does not repeat it
---
# Sheet, plate and tube rules

Units: inches, t = sheet or plate thickness, r = inside bend radius, D = hole or fastener diameter. Source keys in
[brackets] are in sources.md. (gen) = our synthesis. Already in the plugin's references/dfm.md and NOT repeated here:
router corner >= 1/2 bit dia, waterjet R ~0.015 (use R 1/8), waterjet holes undersize / laser oversize, use measured
stock thickness, slot/tab +0.005, holes >= t and 2t from edge, the generic sheet table (5052, r >= 1t, K 0.44, flange
>= 4t, hole 2t from bend, reliefs, notches, hems), fastener thread rules. Where a rule below changes one of those, it
says "replaces".

## 1. Cut plate: numbers by process

### 1.1 Fiber laser (metal, the default for sheet up to ~1/4 in)
- Kerf about 0.006-0.010; holes come out slightly oversize at the top; taper negligible below 1/2 in. [OSH-6061] [FAB-LASER]
- Minimum hole and minimum bridge (web between cuts): vendor floor ~0.25-0.5t, aim for >= 0.5t, 1t if the part
  matters. Replaces the plugin's "hole >= t" for laser (that is a punch rule). [SCS-SPEC] [SCS-SMALL] [OSH-6061]
- Hole-to-edge minimum is about 0.3t at SendCutSend for a cut to hold, but keep 1D or 2t for strength (plugin rule stays
  for structural parts). [SCS-SPEC] [SCS-HOLE]
- Positional tolerance on 6061 at OSH Cut: +/-0.005 to 0.040 t, +/-0.007 to 0.080, +0.008/-0.005 at 0.125,
  +/-0.010 at 0.188-0.250, +/-0.017 at 0.375, +/-0.020 at 0.5. Design fits to these, not to a mill's +/-0.002. [OSH-6061]
- Holes cut by laser are not bearing bores at 1/4 in and up: cut 0.010-0.020 under and ream, or call it a press fit
  only after a test plate. (gen) [CD-WJ]
- Sharp inside corners are allowed but overburn rounds them ~0.005-0.010; add R 0.5t or 0.030 if the corner is loaded.
  [XOM-CUT] [FAB-LASER]
- Micro-joints (tabs) 0.010-0.015 leave a nub on the edge; mark faces where a nub can't go (sliding faces, sealing
  edges) so the shop puts them elsewhere. [OSH-MJ] [SCS-MJ]
- Tapping at SendCutSend: draw the hole at tap-drill size (8-32 0.136-0.138, 10-32 0.159-0.164, 1/4-20 0.201-0.209,
  6-32 0.106-0.116), thread depth <= 3D; tapped hole center >= tap drill/2 + material minimum from an edge. [SCS-TAP]
- Countersink service: t >= 0.125, depth <= 60% of t, 82 or 90 deg, +/-0.015; keep tapped holes and countersinks
  >= 1/2 the bend die width from any bend line. [SCS-CSK]
- Cut-through lettering: stroke width >= the bridge minimum, cap height >= 5x stroke; small text should be etched,
  not cut. (gen)
- CO2 laser is for plastics: acrylic kerf ~0.008 with 1-2 deg taper, flame-polished edge. Never laser polycarbonate
  (chars, yellows, weak edge) or PVC (chlorine gas). [XOM-PC] [PONOKO]

### 1.2 Abrasive waterjet (thick plate, any material, no HAZ)
- Jet ~0.030-0.040 wide, so inside corners come out R ~0.016-0.020 minimum; design R 1/32 to 1/8. [WARD] [OMAX-B]
- Minimum hole about 0.060-0.070 (pierce limit); minimum feature 2t but >= 0.125 at Xometry. [OMAX-B] [XOM-CUT]
- Taper: V-shaped at speed, reverses when very slow. Measured in 3/4 Al: 0.017 narrower at the bottom at 26 ipm,
  0.011 at 9.7 ipm. Holes over ~3/8 t that must be straight: cut 0.020 under and drill or ream. [WARD] [FAB-WJ]
- Tolerance by cut quality (OMAX scale): Q1 rough +/-0.020, Q3 +/-0.010, Q5 fine +/-0.005; machine class
  +/-0.001-0.005. Ask for Q4-Q5 on fits, Q2-Q3 elsewhere to save cost. [OMAX-T] [WARD]
- FRC practice: 1.125 bearing bores in 1/4 Al cut at 1.125 give a light press; at 1/2 in, cut under and ream; 10-32 tap
  pilots cut 0.120 then drilled; add +0.002-0.003 to gear center distances. Hole positions hold even when sizes drift.
  [CD-WJ]
- Use round-ended slots (no sharp slot ends); expect a frosted ring on the back face around pierces and a striated
  edge. Acrylic chips at the pierce: use laser for it. [OMAX-B]
- Waterjet wins on carbon fiber, G10, titanium, thick Al (> 1/2), and anything that must not see heat. [SCS-HOW] [HYP-CHOOSE]

### 1.3 Plasma (thick steel, cheap, rough)
- Conventional plasma +/-0.030 with 3-5 deg bevel; high-definition +/-0.010 with 0-3 deg. [HYP-HOLE]
- "Small hole" = D < 1.5t; plasma can't make it well. True Hole on mild steel <= 1 in reaches D:t 1:1. [HYP-HOLE]
- Hobby/air plasma (Langmuir-class tables): no holes under t, anything under 1/4 is not accurate, drill every precision
  hole after cutting; air plasma leaves a nitrided edge that must be ground before welding. [LANG] [FAB-LASER]
- Plugin rule: for aluminum robot plate, plasma is a last resort. Fine for steel brackets and frames with all precise
  holes drilled after. (gen)

### 1.4 CNC router plate (the FRC in-house process)
- Corner radius = bit radius: 1/8 bit R 0.063, 4 mm R 0.079, 3/16 R 0.094, 1/4 bit R 0.125. Pick the bit per part
  and draw every inside corner >= that. SendCutSend routes with a 1/8 bit only (min hole 0.125, R 0.063). [SCS-LC]
  [SCS-ROUTE]
- Square-cornered mates need dogbone or T-bone reliefs, opening ~15-20% over the bit (>= 0.288 for a 1/4 bit). They
  show, so hide them on the hidden side of the part. [SCS-LC] (forum: Portland CNC)
- Bores: run a test plate with offsets 0.001-0.002 apart for each bearing size on each machine, then lock in the offset
  per bit. Trick: set a 1/4 bit to 0.249 in the tool table so bores run slightly big. [CD-2485] [CD-BEAR]
- Bearing and interior contours: stepdown <= 0.125, equal passes (2 for 3/16, 3 for 1/4), two finishing passes at full
  depth. Ramp, don't plunge. [CD-2485] [WCP-OMIO]
- Aluminum feeds (single-flute carbide, air): 4 mm at 24k RPM, 0.002-0.004 chip load, 50-100 ipm, ~0.06 DOC; 6 mm
  0.003-0.006, 60-140 ipm, ~0.125 DOC. Formulas: RPM = 3.82 x SFM / D, IPM = RPM x flutes x chip. [WCP-OMIO] [AMANA]
- Polycarbonate: 2-3x the aluminum feed, 16-24k RPM, air blast, raise feed first if chips weld. No threadlocker on PC
  (it crazes). [WCP-OMIO] [CD-PC]
- Fixturing: sacrificial spoilboard, cut 0.05-0.10 into it; screw the sheet down outside the part and inside any part
  over ~4 in through holes that will be cut out; onion skin ~0.020 for small parts; cut small parts first on vacuum.
  [WCP-OMIO] (forum: Laguna, WoodWeb)
- Desktop routers are rarely stiff enough for aluminum past 1/8 in; plan FRC plates at 1/8-1/4 on a stiff gantry
  machine. [CD-ROUTER]
- Router tolerance at a shop +/-0.005; in a team shop expect +/-0.005-0.010 on position and verify bores. [SCS-ROUTE] (gen)

### 1.5 Turret punch (industrial sheet, high volume)
- Minimum punched hole: Al D >= 0.75t (0.5t guided), mild steel 1t, stainless 2t. Protolabs: D >= 1.2t. [MATE] [PL-PUNCH]
- Hole-to-hole and hole-to-edge spacing: >= 2t (Al, mild steel), 3t stainless; 6t for close-hole patterns. [MATE]
- Punch can form what a laser can't: louvers, lances, extruded holes, dimples, card guides, countersinks. Use punch
  plus brake in production; laser plus brake in prototype. [PL-PUNCH]
- Inside corners on punched outlines follow tool shapes: allow R >= 0.5t or a standard tool corner. (gen)

### 1.6 Slot and tab, nests and clips (all cut processes)
- Slot = tab + 2x the cut tolerance, or +0.010 total at SendCutSend; Fictiv: 0.004-0.008 per side on laser,
  0.006-0.012 on waterjet. Replaces the plugin's flat +0.005. [SCS-TAB] [FIC-TAB]
- Tab width 1-1.5t (and >= 0.125), length 1-1.2t of the mating sheet (0.5-0.75 of it for plug welds), 2-4 tabs per edge,
  spacing 3-6t, slots >= 1.5t from a bend. [FIC-TAB] [SCS-TAB]
- Router slots need dogbones; laser/waterjet slots only need a small corner relief. [SCS-LC]
- Captured nut slot (T-slot): nut width + 0.010, nut thickness + 0.010. [SCS-SLIP] (gen)

## 2. Bent sheet metal (press brake)

### 2.1 Design to the shop's tooling, not to a textbook radius
- Air bending: die opening V = 6-8t; inside r comes out ~12% of V on 5052, 16% on mild steel, 21% on 304. You get the
  die's radius whatever you draw. [FAB-DIE] [FAB-FLANGE]
- Minimum flange length about 0.7V or 2t + r, whichever is larger. [FAB-FLANGE]
- SendCutSend 5052 (thickness -> K, real r): 0.040 K .45 r .024; 0.063 K .42 r .035; 0.080 K .48 r .038; 0.090 K .37
  r .032; 0.100 and 0.125 r .125; 0.187 and 0.250 r .250; 0.375 and up not bendable. Use the vendor's calculator for
  other alloys. Replaces "K 0.44, r >= 1t" when the vendor is known. [SCS-BCALC]
- SendCutSend 5052 minimum flange: 0.040-0.090 -> 0.255; 0.100/0.125 -> 0.368; 0.187 -> 0.620; 0.250 -> 1.150.
  [SCS-MINMAX]
- Die widths 0.472 / 0.630 / 0.984 / 1.575; keep holes, slots, countersinks and tapped holes >= 1/2 die width from the
  bend centerline (0.125 5052 uses the 0.630 die, so 0.315). [SCS-BEND]
- SendCutSend limits: max bend angle 130 deg, bend angle +/-1 deg, bend-to-edge +/-0.015 plus 0.015 per extra bend; no
  hems, curls or coining; U-channel base >= 2x flange; box flanges <= 3.0 tall if hardware goes inside. [SCS-BEND] [SCS-BGUIDE]
- Tolerance: bend-to-bend +/-0.010-0.015, bend-to-hole +/-0.015-0.020; dimension parts from one datum flange, not in a
  chain across bends. [PL-TOL] [FAB-TOL]

### 2.2 Alloy and grain
- 5052-H32 is the bending alloy. 6061-T6 needs r >= 6t (more past 1/8) and cracks past ~86 deg at 1/4; SendCutSend
  doesn't bend 6061 or 7075 at all. If a 6061 part must bend: 6061-T4/O stock and age after, or anneal the bend
  locally (~500 F, Sharpie-burn trick in a team shop), or make it two parts. [FAB-6061] [SCS-BCALC]
- 7075-T6 does not bend usefully; mild steel and 304 bend tight (r ~1t). [SCS-BCALC] (gen)
- Bend across the rolling grain where you can; along the grain, add 0.5t to r. Vendors pick grain unless asked. [SCS-GRAIN] [FAB-TOL]
- Springback: 5052 2-4 deg at r ~1t, more with larger r/t; 6061-T6 and stainless spring back more. The shop compensates;
  don't call a bend angle tighter than +/-1 deg. [FAB-SPRING]

### 2.3 Features near bends (refines the plugin's 2t rule)
- Round hole edge >= 2.5t + r from the inside bend face; slot parallel to the bend >= 4t + r. [PL-SM] [GEO]
- Bend relief: width >= max(t, 0.030), depth = r + t + 0.020, obround end. [SCS-BEND] (gen)
- Offset (jog) height >= 2t, or it needs a special die. [PL-SM]
- Open hem inside dia >= t, return >= 4t; closed hems only under 0.080 and not on aluminum. Teardrop hem for safety
  edges. [PL-SM] [FAB-HEM]
- Curled edge: outside radius at least 2t, and holes at least r + t away from it. [PL-SM]
- Extruded (flanged) holes: spacing >= 6t, edge >= 3t. Dimples: use the vendor's die sizes and edge distances.
  [GEO] [SCS-DIMPLE]
- Ribs and beads stiffen flat panels: depth <= 3t, keep 3t from bends and edges. [GEO]

### 2.4 Countersinks in thin sheet
- A flush 82 deg #10 head needs about 0.203 of thickness; in thinner sheet use a dimple, a PEM flush nut or a button
  head. Machined countersink depth <= 60% of t (or 0.6t at SendCutSend). [SCS-CSK] (gen)

## 3. Hardware in sheet and plate

### 3.1 Clinch (PEM) hardware
- Sheet must be softer than the fastener: aluminum nuts (CLA) only in Al <= HRB 50; steel nuts in steel <= HRB 80;
  stainless (CLS) in steel <= HRB 70; hardened 400-series for stainless sheet. [PEM]
- Minimum sheet for an S/CLS nut ~0.040-0.060 by size; hole and edge distance (S nuts): 4-40 0.166 / 0.19; 6-32 0.188
  / 0.22; 8-32 0.213 / 0.27; #10 0.250 / 0.28; 1/4-20 0.344 / 0.34. Hole tolerance +0.003/-0.000; punch or drill,
  don't laser the hole oversize. [PEM] (some catalog rows were garbled in our read; verify before release)
- Install studs and standoffs from the head side with the head flush; keep 2x the hole dia from a bend. [PEM-FH] [PEM-SO]
- Install hardware after anodize or mask the holes; install after powder coat only with masked holes. [PEM] (gen)

### 3.2 Blind rivets (the FRC structural joint)
- POP aluminum dome rivets (hole / shear / tensile, lb): 1/8 0.129-0.133 155/235; 5/32 0.160-0.164 225/350; 3/16
  0.192-0.196 315/500. Steel-mandrel rivets are stronger; verify catalog rows. [POP] [CD-RIVET]
- FRC standard: 3/16 rivets in the 0.196 hole of a #10 hole grid; 5/32 rivets in the 0.159 holes of a #8 grid. [CD-RIVET] [AM-STD]
- Edge distance >= 2D, pitch >= 3D; total grip = all sheets stacked; pick the grip code whose range covers it.
  [HANSON] [POP]
- A tube end usually wants ~4 rivets on the 0.5 grid; a gusset ~8 per tube face. Riveted frames get at least one bolt
  per joint for disassembly. [CD-RIVET] (forum)
- Rivets carry shear well and tension poorly; use bolts where the joint pulls apart. (gen)

### 3.3 Rivnuts and other threads in thin walls
- Rivnut 10-32 aluminum: ~617 lb tensile, ~25 in-lb torque-out; use a hex or knurled body where it must not spin.
  [BOLL]
- Don't tap 1/16 wall (under 2 threads). Use a rivnut, a PEM, a through bolt with a nut, or a tube plug. [FRCD-FAST] [WCP-PLUG]

## 4. Tube and extrusion

### 4.1 FRC box tube
- Standard stock: 2x1 and 1x1, 6061 or 6063, 1/16 or 1/8 wall. 2x1x1/8 is ~0.067 lb/in, 2x1x1/16 ~0.035. Pick wall
  before pocketing: the thinner wall is lighter than pocketed thick wall for the same stiffness. [WCP-FRAME] [REV-MAX]
  [CD-TUBEPKT]
- Hole grid: #10 holes at 0.5 in pitch, 0.196 (rivets, close fit) or 0.201 (bolts); first hole 0.25 from the end. Keep
  every hole on the grid so COTS brackets and gussets fit. [AM-STD] [WCP-FRAME]
- Pocketing: pocket the faces that see bending least (flanges parallel to the load plane), use slots over triangles,
  keep >= 1.0 solid at each end and over supports, >= 0.5 around holes, webs >= 2x wall and >= 0.125. (forum: FEA
  threads [CD-TUBEPKT] [CD-2x1] [CD-BOXPKT]; numbers are our default, not a vendor limit)
- Tube laser (SendCutSend): through cuts only, inside corner radius ~0.5x wall on Al and 3x on steel, cut-to-cut
  +/-0.005, cut-to-uncut +/-0.015, min hole >= wall. [SCS-TUBE] [XOM-TUBE]

### 4.2 Telescoping and shafts
- Telescoping tube overlap 20-30% of the stage length at full extension; less and slop grows fast. [CD-TELE] [TTB-TELE]
- Hex shaft: 1/2 hex in 3/8 or 1/2 bearings; ThunderHex 13.75 mm rounded hex. Tap hex ends 1/4-20 with a #7 drill or
  10-32 with a #21 drill; spiral-point taps. [WCP-HW]
- 80/20-style T-slot: 1010 is 1x1 in, ~0.042 lb/in, 6063-T6 (~25 ksi yield). Good for fixtures, carts and frames that
  change; heavy and floppy for robot structure. [8020]

## 5. Welding and weldments

### 5.1 Strength
- 6061-T6 welded drops to about 24 ksi tensile in the HAZ (AWS D1.2), roughly half the parent; the HAZ runs ~1 in each
  side of the weld. Design welded 6061 to as-welded strength, or weld T4 and age to ~35 ksi. Aging after welding T6
  adds only 1-2 ksi. [ESAB-T6] [FAB-T6W] [ADM]
- Keep bores, threads, and tight fits >= 1 in from welds, or machine them after welding. (gen) [ADM]
- Filler: 4043 (crack-resistant, fluid, fillet shear ~11 ksi, anodizes dark gray); 5356 (stronger, fillet shear
  ~18 ksi, color-matches after anodize). 5356 for anodized or high-shear welds. [FAB-FILLER]
- Fillet size: a fillet leg ~= the thinner member is plenty; overwelding adds heat and distortion, not strength. Follow
  AWS minimum fillet by plate thickness. [TWI-FIL]

### 5.2 Weldment design
- Tab-and-slot weldments self-fixture: slot clearance per side ~0.003 (thin sheet), 0.005 (1/8-1/4), 0.010-0.020
  (thick plate). [SCS-TAB] [PCBW-WELD]
- Fight distortion by design: balance welds about the neutral axis, use intermittent (stitch) welds, put welds near
  the neutral axis, and leave machining allowance on precision faces. [TWI-DIST] [ESAB-DIST]
- Show welds with AWS symbols (arrow side below the line, other side above). [MILLER-SYM]
- Anodize after welding, never before. [MILLER-AL]
- FRC: no welding at events; a welded frame needs a bolted or riveted repair path. [CD-WELD]

## 6. Finishing allowances

- Type II anodize grows ~0.0002-0.0009 per side, about half of it outward; Type III hard anodize 0.001-0.002 per side.
  Fits under +/-0.001 must be sized for growth or masked. Threads: mask for Type III, chase for Type II if tight.
  [SCS-ANO] [OMW] [PL-ANO]
- Anodize needs a hanging point (hole >= 0.063 or a hidden face) and edge breaks >= 0.015 R for even color and no
  burned edges. [5FLUTE] [OMW]
- Alloy color: 6061 anodizes clean; 7075 goes slightly yellow; cast 380 and high-silicon alloys go blotchy gray;
  welded parts with 4043 show dark seams. [AAC] [FAB-FILLER]
- Hard anodize costs fatigue life (~up to 50% on 7075); keep it off highly stressed fatigue parts or shot peen first. [OMW]
- Powder coat 0.002-0.005 per side; holes under ~0.040 fill; mask bores, threads and grounding faces; aluminum must stay
  under ~300 F metal temperature for T6 to survive the cure. [SCS-PC] [PCI]
- Chem film (alodine/iridite) adds nothing dimensionally, keeps conductivity (MIL-DTL-5541 Class 3) for grounding and
  is a paint primer. [FIC-CHEM]
- Bead blast before anodize gives the matte "product" look and hides tool marks; it takes ~0.0001-0.0005 and rounds edges. [XOM-BEAD]
- Per ASME Y14.5, dimensions apply after plating or inorganic coatings (anodize) and before organic paint or powder unless
  noted: add "dims apply before/after finish" on drawings with tight fits. [ENGTIPS-FIN]

## 7. Common FRC plate practice
- Thickness roles: 1/16 covers and non-structural; 1/8 low-stress brackets and gussets; 3/16 structural plates and
  arm sides; 1/4 gearbox plates and anything with bearings. [T3255] (gen)
- Pocket plates with webs ~t (>= 0.125), large radii, and webs that connect load points (bearing to bolt to bearing),
  not a uniform triangle pattern. [CD-PLATE]
- No CNC: print a 1:1 drawing, spray-glue it to the stock, center punch, drill press, band saw, file; hold hole position
  with a step-drill or transfer punch from a mating part. [T3255] (gen)
- Outsourcing: SendCutSend/OSH Cut ship in ~2-5 business days plus finish time (anodize/powder adds days); order spares
  of thin parts. [SCS-6061] (gen)
