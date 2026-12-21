---
description: Design rules for cast, molded and formed parts (injection molding, urethane, die/sand/investment/permanent-mold casting, MIM, powder metal, forging, extrusion, impact extrusion), inches, with source keys
---
# Cast, molded and formed parts: design rules

Inches and degrees. t = nominal wall. `[KEY]` = source in sources.md. Ranges mean the sources disagree; the
default to use is in **bold**. Die casting basics already live in the plugin (`references/dfm.md`, `dfm.CAST`);
section 3 only adds what was missing.

## 0. One idea under all of these
A pulled part (molded, cast, forged, MIM, PM) is shaped by a tool that has to open and let go. So every part gets,
in this order: a pull direction and parting line chosen first, even walls, draft on every face along the pull,
fillets at every inside corner, ribs instead of mass, no undercut without a named slide, and machining only on the
few fits and datum faces that need it. Extrusion is the same idea in 2D: one profile, even walls, round corners.

## 1. Plastic injection molding

### Walls
- Wall range by resin [PL-wall], [FV-guide]: ABS 0.045-0.140; POM 0.030-0.120; PA6/66 0.030-0.115; PC
  0.040-0.150; PP 0.025-0.150; PE 0.030-0.200; PBT 0.080-0.250; PPS 0.020-0.180; PEEK 0.020-0.200 (0.039-0.118 in
  practice [FV-peek]); TPE/TPU 0.025-0.125; PU 0.080-0.750. **Default robot part: 0.080-0.100.**
- PA-GF30: no own range found; use nylon's and stay at the thick end (glass cuts sink, adds warp in thin areas)
  [PL-wall].
- Neighbour walls: no wall under **40-60%** of the wall next to it [PL-wall]. Taper a thickness step over **3x**
  the step [XM-rib], [HB-im].
- Deeper walls need more wall or more draft: 0.25 deep 0.040 at 0.5 deg; 1.0 deep 0.060 at 2 deg or 0.080 at 1 deg;
  2.0 deep over 0.100 at 2 deg [PL-draft].

### Draft and texture
- Every face along the pull: 0.5 deg least, **1-2 deg** normal, about 1 deg per inch of depth [PL-draft]. Hubs asks
  2 deg plus 1 per extra inch past 2 in [HB-im]. 0.25 deg only with the molder's yes.
- Texture: add **1.5 deg per 0.001 of texture depth** [SS-im], [FV-tex]. Light bead blast (PM-T1) 3 deg, PM-T2 5 deg
  or more, leather grains 5-12 deg [PL-guide], [FV-tex].
- Ribs 0.25-0.5 deg per side least, 0.5-1.5 preferred; crush ribs 0 [XM-rib].

### Corners
- Inside R at least **0.5t**, outside R = inside R + t, same centre, so the wall stays constant [HB-im], [FV-guide].
- Loaded inside corners R **1.0t**: stress rises fast under R/t 0.5 [SS-im].

### Ribs and gussets
- Thickness **0.4-0.6t** (0.4t under glossy cosmetic faces) [XM-rib], [HB-im].
- Height at most **3x rib thickness** (or 2.5-3t) [XM-rib], [WIKI-pl]; two short ribs beat one tall one.
- Gap between ribs at least **2.5-3t** (2t floor) [XM-rib], [WIKI-pl].
- Root R **0.25-0.5t**: a bigger root makes a thick node that sinks [FV-guide].

### Bosses, screws and inserts
- Boss wall at most **60%** of t (60-70%) [EF-boss], [PL-boss]; tie bosses to walls with cored ribs, never a solid
  web; height under 3x OD; base R 0.25-0.5t; bosses 2t apart [WIKI-pl].
- OD **2-3x** the hole or insert [HB-im], [DUP]. Self-tapping screw hole = screw minor dia (use the screw maker's
  chart).
- Heat-set / ultrasonic inserts [SPIROL]: hole depth = insert length + 2 pitches; boss OD 2-3x insert OD; straight
  hole at most 1 deg included taper (tapered holes 8 deg); insert at most 0.005 proud; open the hole +0.003 at 15%
  glass, +0.006 at 35% glass. Same holes work in printed parts, so a printed part can move to molding unchanged.

### Holes and cores
- Blind hole depth at most **2x dia**, floor at least D/6; deeper: step the pin or core from both sides [DUP].
- Through holes can go longer (pin held both ends); no number found, review over L/D 4 (mine) [ENV-hole].
- Holes 1D apart and 1D from walls [WIKI-pl].

### Undercuts, actions, shutoffs
- Best: redesign it away. Second: a pass-through shutoff (window in the wall), which costs nothing in the tool
  [PL-under].
- Bump-off (stripped) undercut: at most **5% of dia** in PP, PE, PA with a 30-45 deg lead-in; POM under 5% and round
  only; glass-filled 1-2%; never PC or PA-GF [HB-im], [DUP], [PL-bump].
- Shutoff faces (steel on steel) at least 3 deg, **5-7 deg** better [PL-draft], [FV-tex].
- Actions: slides for outside undercuts, lifters inside, collapsible cores for inside rings and big threads,
  unscrewing cores for threads at volume, hand-loaded inserts for cheap low volume. Each one adds tool cost [XM-side].

### Threads, text, snaps, hinges
- Molded internal threads: 0.30-2.75 dia, coarse pitch, 1 deg draft, ABS/POM/PA only, at most 2 a part. Outside
  threads split on the parting line; a flat on the thread removes the undercut [PL-thread]. For robot parts:
  **heat-set inserts** beat molded threads.
- Text raised **0.020**, 20 pt or more, bold sans-serif (raised text = cheap recess in the tool) [PL-text].
- Cantilever snap strain = **1.5 t y / L^2** (constant section); taper to half thickness at the tip for 60% more
  deflection; root R 0.5t [FV-snap], [BAY-snap]. Allowable once: PC 4%, PC/ABS 2.5%, PC-GF 2%; x0.6 if it opens
  again and again [BAY-snap]. POM/PA/PP: get the resin maker's number.
- Living hinge, PP/PE only: **0.008-0.014** thick, about 0.060 long, 0.030 R outside, gate so flow crosses it,
  split hinges over about 6 in [PL-hinge], [HB-im].

### Gates, knit lines, ejection, parting line
- Gate into the thickest section, off cosmetic faces [FV-gate2]. Sub/tunnel and hot-tip gates break off by themselves
  and hide; edge/fan gates need trimming [FV-gate].
- Knit lines = gates + cores flow splits around - 1. Unfilled nylon keeps 83-100% strength there; **PA-GF30 can lose
  half**: keep knit lines out of the load path [MD-knit]. Design stress at a knit: unfilled PC 75% of yield, glass
  filled 50% [COV-weld].
- Ejector pins 1/8-5/16 dia on the moving (B) side, on hidden flats; sleeves on bosses, blades on ribs [FV-eject].
- Parting line where flash and a witness line don't matter; Protolabs depth limit 4 in from the parting line
  [PL-guide].

### Shrink, warp, tolerance
- Shrink in/in [RJC-shrink]: ABS .005-.007; PC .008; POM .019-.023; PA66 .005-.025; PA-GF30 .003-.015; PP
  .010-.025; PBT .015-.025; PEEK-CF30 .001-.005 [FV-peek]. Use the grade's datasheet for the tool.
- Warp comes from uneven shrink: thick spots, glass fibre direction (GF nylon shrinks 50-200% more across flow)
  [PT-warp], [UL-pa]. Gate so fibres run along the main load.
- Commercial / fine tolerances [STAR-tol], PC/PA-GF, at 0.04-0.79, 0.8-3.9, 4-6.3 in: +/-0.0024 / 0.0047 / 0.0094
  commercial, +/-0.0012 / 0.0039 fine. POM/PA +/-0.0030 / 0.0063 / 0.0122; ABS +/-0.0039 / 0.0059 / 0.0128; PP
  +/-0.0049 / 0.0067 / 0.0148. Flatness to 4 in: PC/GF 0.006, POM/PA 0.012, PP 0.034.
- Robot rule: **molded bores for bearings get a pressed metal sleeve or are reamed**; plastic alone won't hold H7.

### Overmolding and insert molding
- Overmold no thicker than the substrate; lock it on with through-holes or undercuts [PL-over].
- Chemical bond: TPU/TPC to ABS, PC, PBT (only mechanical to PP, PA66); TPV to PP; special TPE grades to PA66
  [PL-over]. LSR molds at 350 F and can soften ABS [PL-insert].

### Plastics for robot parts
- **POM**: gears, cams, bushings; stiff, slippery, stable; shrinks a lot [PL-mat], [AZ-pom].
- **PA6/66**: tougher, quieter gears and wear parts; takes up water (PA66 2.8% at 50% RH, grows about 0.6%): leave
  room in backlash and fits [ZYT], [UL-pa].
- **PA-GF30**: structural brackets and housings; warps, weak knits, wears aluminum tools [ZYT], [PL-soft].
- **PC** impact and clear covers; **ABS** cheap cosmetic covers; **PP** hinges and snap lids; **PBT** gears and
  slides; **PEEK** heat and chemicals, very costly [PL-mat].
- Long-held loads: size from creep (isochronous) curves; no plastic springs under constant load [DUP]. POM and PA
  run well against steel [CURB].

## 2. Low-volume plastic bridges

### Printed (SLA) molds on a benchtop press
- Mold resin: Rigid 10K first (HDT 424 F); High Temp is brittle. Mold faces at least 0.08 (0.04 deforms), insert
  about 0.39 thick in a metal frame; draft **3-5 deg**; vents 0.002-0.004; leave 0.020 finishing stock [FL-pim].
- Under 11,500 psi; cool mold below 140 F between shots; melts over about 464 F wreck it [FL-pim].
- Shots per printed mold [FL-pim-cond]: PP 90-1,500; HDPE, TPU 95A 100+; ABS 60+; POM 60+; PA6 70; PA66 12; PC 4.
- Presses: HoliPress about $3.5k, Galomb B-100 about $4.3k (manual), APSX-PIM about $13.5k (electric) [A3D-press].

### Urethane / vacuum casting (silicone molds)
- About 20-50 parts per silicone mold [SS-ure], [FL-vac]. Wall 0.040 least (0.020 floor), 0.060-0.160 typical;
  uneven walls and undercuts are fine; ribs at most 0.6t; inside fillets 0.125 [SS-ure], [FL-vac].
- Tolerance **+/-0.015 or +/-0.003/in**, whichever is bigger [SS-ure].
- Inserts in urethane: #10-24 hole 0.297, boss OD 0.430; 1/4-20 hole 0.375, OD 0.520 [SS-ure].
- Mold $200-1,000, parts $10-100, about 10 days; resins that act like ABS, PC, PP, GF nylon and rubbers [FL-vac].
  Use platinum silicone for accuracy.

### RIM
- Polyurethane at under 1,450 psi; aluminum or composite tools 10-20x cheaper than injection; walls to about 0.5;
  big low-volume covers [XM-rim].

## 3. Die casting: what the plugin was missing
- Hot chamber (Zn, ZA-8, Mg AZ91D, 200-300 shots/hr) vs cold chamber (Al 380, Mg, Cu) [ENG-hpdc], [CWM].
- Thin walls: Zn 0.025 at 0.25 deg; Al 0.035 at 0.5 deg; 0.020-0.040 where strength matters [EF-dc], [DYN-faq].
- Precision: Zn and Mg +/-0.002 to 1 in + 0.001/in [CWM].
- **Heat treat, weld or fatigue/crash load on a die casting**: plain HPDC porosity blisters. Use vacuum HPDC with a
  structural alloy (Silafont-36, 12-14% elongation at T6) or go to low-pressure / permanent mold [ENG-hpdc],
  [FR-sila].
- Die life: Zn about 1M shots, Mg about 400k, Al about 200k [ZN-dc]. Die $3k-100k+; Zn 0.8x, Al 1.0x, Mg 1.3x the
  cost; lead time Zn 5-8 wk, Al 6-8, Mg 7-9 [ZN-dc], [RD-dccost].
- Gate stubs and flash after trim 0.010-0.060: put gates on non-functional edges [CWM].
- Ejector marks stand up or sink up to **0.012** with ring flash: put them on pads or rib ends that don't seal, mate
  or show [DYN-eject].
- Cast-in steel or brass inserts for wear threads and bearing loads; knurl or groove them; seal dissimilar metals
  against galvanic attack [DYN-insert].
- Leak paths: vacuum impregnate after machining, before plating [WIKI-seal].

## 4. Sand casting (green sand, no-bake, printed sand)
- Min wall: Al **0.10**, Mg and steel 0.13, ductile iron 0.16 (thinner needs special practice) [EE-sand], [DOE-iron].
- Neighbour sections at most **2:1**; past that taper at most 1:4 or split the casting; no lone heavy masses [EE-sand],
  [TFG].
- Draft: green sand 1-1.5 deg (2 deep pockets), no-bake 1 deg (1.5) [SFSA]; inside pockets 2-3, deep 3-5 [TFG].
  **Printed sand molds need no draft** [MC-print].
- Fillets: every inside corner; no number found, use R at least half the thinner wall (mine).
- Tolerance (ISO 8062 total band) [SFSA]: CT10 is typical sand: 0.079 to 0.4 in, 0.102 at 1-1.6 in, 0.126 at 2.5-4
  in, 0.157 at 6.3-10 in. Printed cores run about a grade tighter [MC-ct].
- Machining stock per face: small Al **0.06-0.12** (RMA G-H) [SFSA]; iron 0.118 least [WAU].
- Finish 200-500 RMS: every fit and seal face is machined [EE-sand].

## 5. Investment casting
- Wall 0.030 absolute least, **0.060-0.094** normal [SIG], [MD-inv], [RUG]. Sections at most **4:1**, tapered [MD-inv].
- No draft needed; fillets 0.010 least [MD-inv], [ICI].
- Cast through holes: 0.06 dia up to 2x dia long; 0.25 dia up to 5x; else ceramic core or drill [OFC].
- Tolerance +/-0.010 first inch + 0.005/in [ICI]; best foundries +/-0.003-0.004/in [SIG]; machining stock 0.016-0.028
  per face [SFSA]. Finish 64-125 RMS [ICI].
- Printed SLA castable patterns: about 0.12 thick, hollow with lattice, detail 0.020 least, drain holes 0.08
  [FL-invest].
- Wins by joining many parts into one (27-piece weldment to one casting) [ICI].

## 6. Permanent mold and low-pressure casting
- Wall **0.180** least (Al gravity) [BAT-pm]. Draft by draw depth: 0.125 deep 10 deg; 0.5 7; 1 5; 5 3; 12 2
  [BAT-pm]. Fillets 0.030 least.
- Tolerance 0.015 first inch + 0.003/in in one half; +0.010 to 0.025 across the parting line by area [BAT-pm].
- Low-pressure: sounder than HPDC, takes T6 (A356), cheaper tool than HPDC [FV-lpdc].

## 7. Metal injection molding (MIM)
- Small parts: under 3.9 in, best under **3.5 oz** [MDDI-mim].
- Wall **0.040-0.25**, never over 0.5 (core it out), even walls [MIMA], [CAD-mim]. Draft 0.5-2 deg (0 on short
  features) [MIMA], [MD-mim]. Fillets 0.015-0.030; ribs no thicker than the wall [MIMA].
- Blind holes past L/D 4: make them through [MIMA]. Give the part one big flat to sit on in the sinter furnace
  [CAD-mim].
- Shrinks 15-20% in sintering; holds +/-0.3-0.5% (best +/-0.002 small dims); 95-99% dense; 17-4PH, 316L, 4605 steels
  [MD-mim], [MDDI-mim].

## 8. Powder metal (press and sinter)
- Everything ejects along the press axis: no side holes, cross threads, undercuts or reverse taper (machine after)
  [MPIF-dc], [AZ-pm].
- Height/dia at most **2.5** hollow, 4 solid [AZ-pm]; wall at least **0.060** [MPIF-dc].
- Edges: **30-45 deg chamfer with a 0.005-0.015 flat**, not a radius; no knife corners (0.012 flat) [NB-pm], [PMC].
- Bosses at most 85% of the height with 12 deg draft [MPIF-dc].
- Holds ID/OD +/-0.002 [PMC]; strength about 75% of wrought (FC-0208 45-70 ksi) [AZ-pm], [PMC].
- Gears: AGMA 6-8; hub at least 0.035 from the tooth root; chamfer tooth ends [AGMA-pm]. Oil-filled bronze bushings:
  PV at most 50,000, L/ID at most 4 [OIL].

## 9. Forging
- Parting line on one flat plane through the largest section; stepped ones symmetric and within 75 deg of the main
  plane [EE-forge2], [NPTEL-f].
- Draft: Al **3 deg** out, steel **5-7 deg**, inside +2 deg; blockers 7-10 [FIA], [EE-forge2]. Precision Al "no-draft"
  0-1 deg only from that kind of forge [NIST-al].
- Fillet by rib height [EE-forge]: under 1.5 in **0.13**; 1.5-3 in 0.19; over 3 in 0.25. Corners about half the rib
  thickness. Ti and stainless larger [FIA].
- Rib height/thickness at most **6** (4 is easy); ribs no thicker than the web; low and wide [EE-forge].
- Min rib/web: precision Al 0.090; normal Al 0.19-0.25; steel about 0.20 [NIST-al], [EE-forge].
- Allowances add up: flash, mismatch 0.016, die closure +0.031 to 0.094, 0.3% length [NPTEL-f].
- Machining stock **0.06** (0.05-0.10) under about 8 in, more as parts grow [FIA], [DROP].
- Why forge: grain follows the shape; forged steel knuckles about 100x the fatigue life of cast Al [FIA-cmp],
  [NE-knuckle].

## 10. Extrusion
- Profile CCD **under 8 in** is cheapest; 0.10-3 lb/ft sweet spot [AEC-key], [XM-ext].
- 6061 least wall by CCD [EE-ext]: 0.5-2 in 0.040; 2-3 0.045; 3-4 0.050; 4-6 0.062; 6-7 0.078; 7-8 0.094; 8-10
  0.109; 10-11 0.125; 11-12 0.156; 12-20 0.188. 6063 can go 25-35% thinner [ALEX-alloy].
- Neighbour walls at most **2:1** [AEC-man], [MD-ext]. Channel depth at most **3x** its width [XM-ext]. Tongue ratio
  (tongue area / gap^2) at most **3** [ET-ext], [GAB-1].
- Corners: inside 0.015, outside 0.020 least [AEC-tips]. Avoid hollows where a screw slot works; never nested hollows
  [XM-ext], [AEC-lim].
- Tolerance about +/-0.008/in across, wall +/-10%, twist 0.5 deg/ft [EE-ext] (confirm H35.2 with the extruder).
- Alloys: 6063 for finish and detail; **6005A** for structure (extrudes and anodises better than 6061, same yield);
  6061 structure; 7005 strong but slow [AEC-lim], [ALEX-alloy].
- Build features into the profile: screw ports, T-slots, drill marks, hinges, snap arms (at least 12x wall long)
  [ALEX-mach], [HYD-snap]. Heat sink fins about 10:1 height:gap [ED-fin].
- Plastic profiles: even walls; wall tol +/-0.010 to 0.015 [GEM-plext].

## 11. Impact extrusion (cups, cans, motor housings)
- L/D 2-4 (asymmetric at most 3) [NPTEL-i]; base **10-25%** thicker than the wall; zero side draft; inside boss at
  most 1/4 the shell dia [TALAT-imp], [NPTEL-i].
- 6061 least wall by OD: 1 in 0.015; 2 in 0.030; 4 in 0.059; 6 in 0.091 [NPTEL-i].
- Neuman size: to 19.7 long, 5.9 OD; heat sinks and motor housings [NEU]. From about 3,000 parts [ASM-impact].

## 12. Border with sheet metal (brief)
- Spinning: depth/dia under 0.25 easy, to 0.75 moderate; min R 0.125-0.25; wood chucks for prototypes [WIKI-spin],
  [FAB-spin].
- Deep draw: blank/punch dia at most 2 per draw; die R 5-10t [WIKI-draw].
- Stamping dies $10k-350k, 8-20+ weeks; laser + brake to about 1-5k parts [FV-stamp], [DOE-stamp]. Printed-resin
  forming dies for 18-22 ga steel, under a day [FL-sheet].

## 13. Making parts look like industry parts (gen)
Industry parts read as designed for a process; FRC parts read as plate with holes. To give parts that look:
- Pick the production process even for a prototype, and shape the prototype for it: a machined housing drawn as a
  die casting (even walls, 1-2 deg draft on walls, ribs at 0.6t, R 0.5t fillets, bosses tied with ribs) costs a
  little more to machine now and can be cast later with no redesign.
- One parting line you can point to, with a crisp break where the two halves meet; cosmetic faces on the fixed
  (A) half, ejector pads and gates on hidden faces.
- Constant-radius blends, constant wall, tangent transitions; no square pockets on a molded or cast look.
- Covers as molded shells (PC or PA-GF) with snaps, ribs inside and raised text; urethane-cast for 20-50 units.
- Load paths through forged-looking webs and ribs (fillets growing with rib height), not flat plates.
- A note on each part: process now, process at volume, and which faces get machined after.
