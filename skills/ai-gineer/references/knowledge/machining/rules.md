# Machining and tolerancing rules (CNC milling, turning, router, manual shop, GD&T, fits)

Inches throughout. Tags like [M2] are sources in sources.md. (est) = derived, recalled or forum figure.
Where these rules overlap the plugin's references/dfm.md and lib/aigineer/standards.py, the plugin's existing value is
noted so the merge keeps one number. Shop-specific limits from the team's own shop always replace these.

How to use: pick the process with selection.md, then shape every feature with this file's section for that process,
then put tolerances and datums on it with sections 9 to 13. checks.md lists which rules the gate can measure.

---

## 1. Milled geometry (3-axis, 3+2, 5-axis)

**Inside vertical corners** (corner along the cutter axis)
- Smallest radius = cutter radius; make it 8 to 30% larger than the tool radius so the tool arcs instead of
  stopping in the corner: 1/4 end mill -> R 0.135 to 0.150, not 0.125 [M1][M6].
- Radius at least 1/3 of the pocket depth (a 0.50 deep pocket wants R 0.17 or more) [M1][M3][M4]. SendCutSend's
  machining rule is the larger of the cutter radius or depth/5 [F10]. Use depth/3 as review, depth/5 as fail.
- Tool size sets time: a 1/8 tool takes about 1.5x a 3/16 and 2x a 1/4 [M5]. One corner radius per part where you
  can; each size is a tool change. Plugin today: min 0.005, rec 0.030, deep 0.060 (keep; add the depth rule).
- Square mating corners: T-bone (extend one way by the cutter radius) or dog-bone (centred about 0.707 R in from
  the corner along the bisector) [M3]. On a router, open dog-bones 15 to 20% wider than the bit [M16].
- Truly sharp inside corners: wire EDM to about R 0.001, at real cost [M3]. Industry polish option for keys and
  pawls; the plugin already routes gears and pawls to wire_edm.

**Floor fillets**
- None, 0.020 or 0.040 (standard ball and bull-nose sizes). Floor radius smaller than the wall radius [M1][M4][M5].

**Pocket and cavity depth**
- Depth up to 4x the pocket width [M1][M4]. Depth vs tool: 2 to 3x tool dia is cheap, 4x is the normal limit,
  feed drops past 2x, over 6x is "deep" and needs long-reach tools [M1][M3][M5][M7].
- Standard end mill flute length is 3 to 4x dia [M1]. Small cutters: keep pockets 0.375 deep or less [M11].
- Slots: depth under 6x the slot width [M11]. Aluminum and plastic allow about 2x deeper than steel [M12].
- Protolabs mills at most 2.0 deep from each side [M2].

**Walls, floors, small features**
- Metal walls 0.031 recommended, 0.020 feasible; plastic 0.059 recommended, 0.039 feasible [M1][M4].
- Wall height to thickness 10:1 or less; a short rib tied at its ends can reach about 25:1 [M24]. SendCutSend asks
  walls at least 1/8 of their height (8:1) [F10]. Plugin MIN_WALL cnc_mill 0.030 matches.
- Anything 0.020 or thinner is flagged as a breaking or warping risk [M12]. Leave 0.020 or more beside a slot [M11].
- Bosses and pins under 4:1 height to width [M4].
- Blank at least 0.125 larger than the part each way: a 0.875 part fits 1.0 bar; a 1.0 part does not [M4][M5].

**Undercuts** (avoid unless they earn their cost)
- T-slot cutters 0.12 to 1.57 wide in standard widths; dovetails 45 or 60 deg [M1]. Use standard cutter radii (a
  0.062 slot radius costs under half a custom 0.053) [M5]. Head-to-shank about 2:1; clear 4x the undercut depth from
  the opposite wall [M1]. Each T-slot or lollipop feature adds 15 to 45 min of programming [M7].

**Text and engraving**
- Recessed, sans-serif. Stroke at least 0.018 wide x 0.012 deep in soft metals and plastic, 0.033 wide in hard
  metals [M2][M11]; Fictiv 0.030 x 0.020 [M7]. Engraving is slow: part number and logo only [M13].

**Edges**
- "Break all sharp edges 0.005 to 0.015" is the default note; chamfers are cheaper than radii [T17]. Edge breaks
  modelled as 3D features need their own tool and path, so model only the ones that matter [M12]. Plugin already
  asks for 0.005 to 0.015 outside breaks.

## 2. Holes and threads

**Drilled holes**
- Use standard drill sizes [M1]. Avoid holes under 1/8 where you can (drills break) [M22]; Protolabs axial minimum
  0.040, radial 0.080 [M11].
- Depth: 3x dia is cheap [M22], 4x recommended, 6x "check early", 10x typical limit, 40x feasible with gun drills
  [M1][M5][M23]. Plugin gate: review over 6x, fail over 12x (keep).
- Model blind holes with a 118 deg cone; never flat-bottom unless the function needs it [M21][M22]. Drill blind
  holes about 25% deeper than the working depth for chips [M22].
- Entry and exit faces square to the hole; prefer through holes; don't break into other cavities [M22].
- Edge distance is measured from the largest diameter (counterbore or countersink) [M23].
- Drilled-hole size tolerance is plus-heavy (-0.001 always): +0.004 to 1/8, +0.005 to 1/4, +0.006 to 1/2,
  +0.008 to 3/4, +0.010 to 1, +0.012 to 2 [M17]. A drilled hole is never a bearing, dowel or press bore.

**Reamed and bored holes**
- Standard reamers give H7 [M18]; reamed holes hold +/-0.0005 in size [G14]. Leave reaming stock: up to 0.008 under
  1/4, 0.008 to 0.012 to 1/2, 0.012 to 0.020 to 1, 0.016 to 0.031 over 1; hand reaming about 2/3 of that [M18].
- Bearing and dowel bores are reamed or finish-bored, and every concentric bore of one part is done in one setup
  [T25][T17].

**Tapped threads**
- Model the tap drill (about 75% thread) and call the thread cosmetically; never model helical threads [M2][M12].
  A 75% thread keeps about 95% of the strength [T17].
- Engaged length: about 1x dia in steel, 2x in aluminum [M25]; at least 5 threads [M26][F20]; Hubs 1.5x min, 3x
  max useful [M1]. Plugin standards: 1.5d aluminum, 2d magnesium, 1d steel (keep; FRC data below for thin plate).
- Drill past the last full thread in blind holes. Sources disagree (0.5x to 1.5x dia) [M1][M4][M26]; use 1x dia as
  the default (est). Tapped holes can thread to about 2.5 threads from the drill bottom [T20].
- Small taps break: avoid under #6 in student shops [F20]; machine shops go to #2 [M2].
- Special pitches need $30 to $150 custom taps [M7].
- **Tap vs thread mill** [M19]: tap for standard sizes, speed (1/4-20 in about 5 s) and small or deep threads in
  steel. Thread-mill for thin-walled or hard-to-hold parts, threads over about 3/4, many sizes on one pitch, size
  tuning in 0.0005 steps, and external threads. Keep thread-milled depth near 1.5x dia.
- **Inserts**: coil inserts (Helicoil) or key inserts in aluminum and plastic where the thread is reused or loaded.
  Tap depth for 1D/2D/3D inserts: #10-32 0.220/0.410/0.600; 1/4-20 0.300/0.550/0.800; M5 0.228/0.425/0.622;
  M6 0.276/0.512/0.748 [M20]. Plugin already requires Helicoil in magnesium.

**Thin plate threads (FRC)** [F33][F32]
- Plan 3 full threads plus 1 exposed at least; aluminum on a steel bolt wants about 6 turns. So 1/8 plate takes
  #8-32 or #10-32 only, lightly loaded or in compression; 1/4 and up taps freely; never 1/4-20 in 1/8.
- A #10 tapped into 1/8 tube wall is weaker than the bolt. Use rivnuts, PEM nuts (hole +0.003/-0.000 [F6]) or a
  through bolt and nut instead. Drill tap pilots fully through where you can (a 4-40 tap broke at a cross hole) [F43].

**Fastener holes**
- Close fit #9 (0.196) for one precise hole, free fit #7 (0.201) for hand-drilled patterns; AndyMark uses 0.210 on
  flanges to absorb stack [F29][F28]. Coatings: 0.201 for powder coat, 0.196 for anodize [F29]. Plugin SCREWS table
  already has these.
- Countersinks 82 deg inch, 90 deg metric [M23] (plugin matches).

## 3. Setups, workholding, 3+2 and 5-axis

- Every new face direction is a setup: about 15 to 30 min each; going from 4-6 setups to 2-3 saves 30 to 90 min
  per part [M7]. 3 to 4 setups are acceptable, more is excessive [M1]. One-setup 3-axis parts are cheapest [M5].
- **3+2 (indexed 5-axis)** reaches most faces in one clamping with shorter, stiffer tools, so faces cut in one
  clamping hold position to each other better; much cheaper than continuous 5-axis [M15][M10]. Use it for motor
  faces at an angle (a motor on a tilted face), angled holes and multi-face housings. Continuous 5-axis only for
  sculpted surfaces [M15].
- Protolabs envelope: 3-axis aluminum 22 x 14 x 3.75; 5-axis aluminum 10 x 7 x 3.75; 5-axis steel/Ti 10 x 7 x 1.75
  [M2]. SendCutSend machining: 6061 only, 7 x 7 x 12, +/-0.005 [F10].
- Splitting a complex part into bolted pieces can beat one monolithic part on cost [M13].
- **Workholding**: give the part a flat datum face and a parallel pair for the vise; clamping on unparallel faces
  gets point contact [M27]. Parallels: 0.25 thick, 1 to 1.5 tall [M27]. Grip jaws can hold on about 0.060 of lip,
  so a thin sacrificial lip cut off later is an option [M28]. Plan about 0.20 to 0.25 extra on one side for vise
  grip on one-offs (est).
- Features cut on the same side in one setup hold about +/-0.002 to each other [G14]; anything that must locate to
  something else goes in the same setup (bearing bore pairs, gear centres).

## 4. Turning, mill-turn, Swiss

**Shape and size**
- Unsupported L/D about 3:1 comfortable, 4:1 target, 10:1 chatters; tailstock above about 2.5 to 4:1; steady rest
  for mid-span work [T11][T12][T16]. Say on the print if a centre hole may stay (removal costs extra) [T16].
- Swiss-type for L/D 4:1 and up, bar 0.125 to 1.25 (some 1.5), holds +/-0.0005 to 0.001 and 16 to 32 Ra; 2 to 8 h
  setup, so it pays at volume [T8][T13].
- Protolabs turning: dia 0.16 to 3.95, length to 9, wall 0.020 min, local dia 0.030 min, cone points over 30 deg [T1].
- Design it axisymmetric plus features only parallel or square to the axis, so one live-tool setup does it all;
  every odd-angle feature adds a mill op [T1][T2] (derived).

**Shoulders, corners, edges**
- Insert nose radius: 1/64 (0.016), 1/32 (0.031), 3/64 (0.047) [T26]. A turned inside corner gets at least the
  nose radius unless you add an undercut. Use 0.008 or more where faces meet; bigger is faster and stronger [T16].
  Plugin PROCESS cnc_lathe inside_r 0.005 is too small for a standard insert: use 0.016 as the default (est).
- Outside corners: 0.005 chamfer default [T1]; commercial break 0.016 x 45 deg [T10].
- **Bearing shoulders**: the shaft fillet must be smaller than the bearing's minimum chamfer [T25][G12]. Shoulder
  height (bearing chamfer -> max fillet, min shoulder): 0.006 -> 0.006, 0.024; 0.012 -> 0.012, 0.049 (0.039 light
  axial); 0.024 -> 0.024, 0.089; 0.039 -> 0.039, 0.108 [T24]. Rule of thumb h about 4x the bearing chamfer [G12].
  Leave ring face showing past the shoulder for a puller [T25]. For 0.012-chamfer bearings (6800, R-series, est)
  a 1/64 nose is too big: use a DIN 509 undercut or a sharp-nose finishing insert (derived).

**Reliefs and undercuts** (DIN 509, converted) [T23][T22]
- Type E by part dia (depth / width / radius, 15 deg side): 0.12-0.39: 0.008/0.079/R0.008; 0.39-0.71:
  0.008/0.079/R0.024; 0.71-3.15: 0.012/0.098/R0.024; over 3.15: 0.016/0.157/R0.039. Type F also plunges the face
  0.004 (0.008 at 0.71-3.15) at 8 deg, for when the shoulder face is ground too.
- Thread relief: external at least 0.015 below the minor dia and 1.5 threads long; internal 0.015 above the major
  [T21][T20]. External threads run full to within about 1.5 threads of a shoulder without one [T20].

**Grooves**
- External retaining ring grooves (shaft: groove dia / width / min edge margin) [T19]: 0.250: 0.234/0.025/0.015;
  0.3125: 0.294/0.031/0.015; 0.375: 0.353/0.035/0.015; 0.500: 0.469/0.042/0.020; 0.625: 0.587/0.046/0.025;
  0.750: 0.706/0.050/0.030; 0.875: 0.825/0.056/0.035; 1.000: 0.943/0.062/0.040. Internal, 0.875 bore: groove
  0.895 / 0.056 / 0.035.
- Groove concentric to the shaft within 0.002 TIR, bottom radius 0.003 to 0.010 (Rotor Clip max: sharp for -12 to
  -23, 0.003 for -25 to -35, 0.005 for -37 to -100), bottom finish 63 or better [T19][T18].
- On 1/2 hex: a 0.469 groove clears the flats and cuts a full ring (derived from T19, T51).
- OD groove width 0.047 min (0.019 in aluminum and brass) [T1]. ID grooves need a bore of about 0.50 or more on a
  manual lathe (one common tool needs 0.495) [T46].
- Static O-ring glands (cross section: gland depth / width / squeeze): 0.070: 0.050-0.052 / 0.093-0.098 / 22-32%;
  0.103: 0.081-0.083 / 0.140-0.145 / 17-24%; 0.139: 0.111-0.113 / 0.187-0.192 / 16-23% [T28].

**Bores, holes, threads on lathes**
- Bored depth up to about 4x the bore (steel bars vibrate past 4-5x overhang); deeper needs carbide or damped bars
  [T27] (est for the 4x design rule).
- On-axis holes 0.040 min to 6x deep; cross holes 0.080 min (0.040 in aluminum and brass) [M11].
- Live-tool internal threads #4-40 to 1/2-20 [T4]. Odd-angle holes only in soft metals [T1].

**Other features**
- Knurl: 96 DP default; blank dia = teeth / DP; form knurls grow about 0.010 to 0.015 (est), so turn under; straight
  knurl for press fits; band no wider than the part dia [T32][T10].
- Centre drills (body / pilot): #1 1/8 / 3/64; #2 3/16 / 5/64; #3 1/4 / 7/64; #4 5/16 / 1/8 [T33].
- Keys: square keys for 0.25 to 1.0 shafts, Woodruff 0.25 to 2.5; hubs are broached [T29]. Blind broached keyways
  need a relief groove the tool runs 0.010 to 0.060 into [T30].
- Hex bores: rotary broach with a pre-drill about 3% over across-flats (0.520 for 1/2 hex) [T31].

**Runout and setups**
- Re-chucked parts lose concentricity: 3-jaw flip about 0.003, dialled 4-jaw about 0.001, collet or between
  centres better (forum, est) [T14]; 5C collets 0.001 TIR or better, special-accuracy 0.0002 [T47].
- Turn every precision diameter that must run true (bearing journals, pilots) in one chucking [T17].
- "Stock finish OK" on non-critical diameters can cut cost a lot [T16].

## 5. Stock sizes and allowances

- **Round bar 6061**: 1/16 steps to 1-1/2 (0.125 ... 1.5), then 1.625, 1.75, 1.875, 2, 2.125, 2.25, 2.5, 2.75, 3,
  3.5, 4 [T37]. **7075 rod** 3/32 to 1-1/2 in 1/16 steps (no 13/16) [T43].
- **Bar tolerance**: aluminum cold finish +/-0.0015 to 0.5, 0.002 to 1, 0.0025 to 1.5, 0.004 to 2; extruded
  +/-0.008 to 0.010 at 0.25 to 1 (turn it all over) [T36]. 1018/12L14 cold drawn +/-0.002 to 1.5 [T38]. Drill rod
  +/-0.0005 under 0.5 [T39]. 303 rotary shaft 1/16 to 13/16, ground -0.0002/+0 [T44][T45].
- **Plate and sheet**: 6061 sheet 0.032, 0.040, 0.050, 0.063, 0.080, 0.090, 0.100, 0.125, 0.160, 0.190 [T42]; 7075
  plate 1/4, 3/8, 1/2, 5/8, 3/4, 1, 1-1/4, 1-1/2, 2 [T43].
- **Thickness tolerance**: sheet +/-0.003 at 0.063, 0.0045 at 0.125, 0.007 at 0.190; plate +/-0.012 at 1/4,
  0.015 to 0.394, 0.023 to 0.630 [T36]. Never let a fit or slot depend on a plate being exactly 0.250. MIC-6 holds
  +/-0.005 and 0.005 to 0.015 flatness [T36]. Oversize plate comes plus-only (1/4: +0/+0.015) for facing to size
  [T41]. Plugin already says: design to the measured stock thickness.
- **Tube** (6061 drawn): 0.375 x 0.035/0.058, 0.5 x 0.035/0.058, 0.75 x 0.035, 1.0 x 0.065/0.125; OD +/-0.003 to
  0.5, 0.004 to 1; wall +/-0.002 at 0.035 [T40][T36].
- **Hex**: 7075 cold finish +/-0.002 across flats; extruded 6061 +/-0.009 [T36]. FRC 1/2 hex is 0.496 to 0.499
  across flats [T51]; rounded hex is 0.541 (13.75 mm) across corners and spins in a 13.75 mm round bearing [T48];
  ThunderHex runs about 0.0003 over and presses into round bearings [T49].
- **Allowance**: largest toleranced diameter at least 0.016 under the bar [T10]; plan 0.030 to 0.060 under stock
  on diameter (est); a part near 1/2 comes from 5/8 or 3/4 bar [T16]. Or design the largest diameter as the
  cold-finish stock size and mark it "stock finish OK" when its tolerance is at least the bar tolerance.
- Bar costs about half of plate per pound for the same alloy [M5][T17].

## 6. Router and limited-shop rules (FRC)

**CNC router (Omio, Avid, Shapeoko class)**
- Single-flute carbide upcut, 1/8, 4 mm, 6 mm common [F37][M28]. Inside radius = bit radius (0.0625 for 1/8,
  0.079 for 4 mm); smallest hole = bit dia [M8]. Use larger radii where you can (stress and faster tools) [F23].
  Plugin router inside_r 0.0625 matches a 1/8 bit.
- Machine accuracy: Avid PRO +/-0.002 repeatability, +/-0.005 accuracy [F11]; Omio X8 about 0.002 [M28]. Collet
  runout 0.002 to 0.007 is common [F26]; re-homing can be off over 0.02 on a poorly set machine and flips double it
  [F22]. Design to +/-0.005 on a hobby router (est).
- **Webs**: absolute min 0.5x thickness, prefer 1 to 1.5x (0.125 to 0.19 in 1/8 plate) [F4]. Thin partial-depth
  floors down to about 0.060 have been used [F35].
- **Bearing bores**: never trust a plain router contour. Cut a test plate per machine and end mill; teams have
  needed anything from +0.004 to -0.007 CAM offset [F21][F26]. Best: cut undersize and hand-ream in a drill press,
  power off (1678 bores 1.100 and reams 1.125) [F27][F25]. Helical ramp, 2 full-depth finish passes on bearing
  contours [F12][F1].
- Reamer targets for a 1.125 flanged bearing in aluminum: 1.1235 firm press (thin walls too), 1.1252 near slip,
  1678 reports 1.122 to 1.124 [F25][F27]. Waterjet CAD sizes reported: 1.126 press, 1.127 normal [F27].
- Tabs 0.1875 wide, half thickness deep, 0.400 between nodes [M8]. Cut 0.030 to 0.050 into the spoilboard (0.070 to
  0.100 on big jobs) [F1]. Order: small holes and hold-down screws, then pockets and bearing bores, profile last
  [F41]. Leave 1 in of stock round the sheet; hold-down screws only in internal pieces over about 4 in [F1].
- Tube on a router: hard stop, zero on the tube centreline (edge-find both sides), separate CAM setup per face,
  real tube can be 0.003 over [F22][F40][F2].

**Manual mill with DRO** [F19][F24][F20]
- Fast: through holes, slots, steps, facing, standard tool sizes, cone-bottom holes, one clamping. Slow: pockets,
  arcs and curves, flat-bottom holes, tools under 1/8, threading, boring, deep holes, fine finish.
- One datum for all holes, Cartesian (not polar) coordinates, all holes on one face, design around stock so faces
  need no machining, nominal sizes (2.000 not 2.019), loosen where you can (+/-0.020 is far easier than +/-0.005).
- Holds a couple of thousandths [F24]; plan +/-0.002 to 0.005 on hole position (est).
- Achievable hole size: drilled 1/4-1/2 +0.006/-0.001, 1/2-1 +0.008/-0.002; reamed 1/4-1 +/-0.001 [F19].
- Hybrid: mill holes on the DRO, bandsaw the outline to a glued paper print, file to the line [F24].

**Manual lathe** [F30][F31]
- FRC lathe parts: spacers, standoffs, hex shaft to length with round journals, ring grooves (0.040 insert for 1/2
  rings), shoulders that replace collars, tapped shaft ends (rounded hex 0.160 bore takes #10-32).
- A journal turned on 1/2 hex is about 0.4995 (slight clearance in a 0.500 bearing). Plain 1/2 hex can't make a
  full round 0.500 journal (flats stay): use rounded hex, round bar or oversize stock (derived from T51).
- Cut long, face, measure, remove the rest. Turning takes about 0.010 off bar OD; spec the turned OD under stock
  (1.980 +/-0.005 from 2 bar) [F19].

**Drill press, bandsaw, COTS tube** [F15][F16][F14][F24][F29]
- FRC hole grid: 0.50 pitch, #10 holes 0.196 or 0.201, 1.125 bearing OD. Design to it and parts come from punched
  tube with no machining.
- Glue a 1:1 print, centre-punch, centre-drill, pilot, then full size: holds a couple of thousandths [F29]. Match-drill
  mating plates clamped together, especially bearing pairs.
- Bearing holes without CNC: 1.125 hole saw after layout, or 28 mm carbide hole saw plus hand reamer; bearing blocks
  that clamp onto tube avoid precision bores [F27].

**Outsourcing**
- SendCutSend laser 6061 0.040 to 0.750, +/-0.005; holes at least the thickness (50% minimum in general); nothing
  under 0.015; hole centre 1x dia from edges, slots 1.5x [F7][F5][F4]. Waterjet +/-0.009, 0.040 to 2.25 thick
  [F9]. Tube +/-0.005 on cut features, +/-0.015 cut to uncut face [F8]. No press-fit tolerance: cut under and bore
  [G46].
- Keep iteration parts in-house; outsource big, steel and bent parts and order weeks ahead [F44][F43].

## 7. Materials and coatings for machined parts

- **6061-T6**: default; best machinability, weldable, cheap [M9][M34]. **7075-T6**: about 2x the strength, 2 to 3x
  the bar price, poor weldability, stress-corrosion risk, dull grey cut finish [M9][M5][M35]. Plugin default 7075 for
  machined aluminum: keep for loaded parts; 6061 for brackets, spacers and anything welded or bent.
- **2024**: high fatigue strength, poor corrosion and anodize [M35][G26]. **MIC-6**: flat and stable, low
  strength; fixtures and base plates only [M36].
- **Steel** machinability (B1112 = 100): 12L14 170, 1018 78, 303 78, 4140 annealed 66, 17-4 48, 304 45 [M41].
  Stainless takes about 2x carbon steel's time [M42]; aluminum cuts about 4x faster than carbon steel [M4][M5].
- **Plastics**: Delrin machines best; PC is tough but gummy; nylon absorbs water and moves [M34]. Plastics default
  +/-0.010 [M5]. PC: sharp inside corners crack, don't over-clamp, careful with coolants [M32].
- **Anodize**: Type II 0.00007 to 0.001, typically 0.0002 to 0.0005 [G52][G26]; Type III default 0.002 +/-0.0004
  [G27]. Hardcoat grows about half outward per face, so a diameter changes by the full coat; Type II on 6061 may grow
  only about 20% outward [G26][G27]. Mask threads, bearing bores and dowel holes, or ream after anodize; blind holes
  only coat to about 1 dia deep [M38][G27][F48]. Don't mix alloys in one batch; 6061 and 7075 won't colour-match
  [M37][M40]. Type II adds about 0.0002 to 0.0008 by FRC report [F48].
- **Powder coat** is thicker (0.002 to 0.005 per face, plugin) and has broken bearings when left in bores [F43].
- **Bead blast** hides tool marks and gives an even matte look before anodize [M12].

## 8. Cost drivers

Ranked: machining time (tool size, depth, material) > setups and fixturing > tolerances > material > finishing >
small or awkward features (text, deep pockets, small tools, thin walls) [M4][M5][M7][M12].
- +/-0.001 can double or triple machining cost [M7]; tiers: +/-0.010 baseline, +/-0.002-0.005 +50-100%,
  +/-0.0005-0.001 +200-400%, under +/-0.0002 +500% [G49].
- Quantity 1 -> 5 roughly halves unit price [M4]. Complex geometry 3 to 10x longer [M7]. Mirror finish +50 to 200%
  [M7]. Material change can swing machining time 2 to 5x [M7].

## 9. What processes really hold

| Process | Default | Premium / best | Notes |
|---|---|---|---|
| CNC mill (job shop) | +/-0.005 | +/-0.001 to 0.0005 | features in one setup +/-0.002 to each other [M2][G14] |
| CNC lathe | +/-0.005 | +/-0.001, ground +/-0.0002 | Swiss +/-0.0005 production [T7][T8] |
| Reamed hole | +/-0.0005 (H7) | | [G14][M18] |
| Drilled hole | +0.004 to +0.012 / -0.001 | | about IT9-10 [M17][G33] |
| Wire EDM | about grinding level | | [G49] |
| CNC router (hobby) | +/-0.005 | +/-0.002 repeat | [F11][F26] |
| Manual mill / lathe (students) | +/-0.005 | +/-0.002 / +/-0.001 | [F24][F19] (est) |
| Laser (SendCutSend) | +/-0.005 | | holes under 0.100 may cut oversize [F7][G15] |
| Waterjet | +/-0.005 to 0.009 | +/-0.001 to 0.003 on precision machines | taper in thick stock [F9][G48] |
| Plastics machined | +/-0.010 | | [M5] |

IT grade where each process starts [G33]: lapping/honing IT4, grinding IT5, reaming IT6, turning IT7, boring IT8,
milling and drilling IT10. Drilled/milled holes are about grade 9, reamed grade 7; H7 needs reaming or boring [G14].
Plugin PROCESS tols (cnc_mill 0.002, cnc_lathe 0.001) are premium values: note them as "best", with 0.005 default.

## 10. Fits (inch values, thousandths = 0.001)

**Pick the fit by what it does** [G17][G40]: H11/c11 loose running; H9/d9 free running; H8/f7 close running;
H7/g6 sliding; H7/h6 locational clearance; H7/k6 transition; H7/n6 tighter transition; H7/p6 light press (can be
taken apart); H7/s6 medium drive; H7/u6 force or shrink. Hole basis: ream or bore the hole to H, size the shaft.

**ISO limits, thousandths** [G39] (est = recalled from ISO 286, check before use)
| Range (sizes) | H7 | g6 | h6 | k5 | k6 | m5 | n6 | p6 |
|---|---|---|---|---|---|---|---|---|
| 6-10 mm (.250 .375, 10 mm) | +.59/0 | -.20/-.55 | 0/-.35 | +.28/+.04 (est) | +.39/+.04 | | +.75/+.39 | +.94/+.59 |
| 10-18 mm (.500, 12 mm) | +.71/0 | -.24/-.67 | 0/-.43 | +.35/+.04 | +.47/+.04 | +.59/+.28 (est) | +.91/+.47 | +1.14/+.71 |
| 18-30 mm (.750 1.0 1.125, 20 mm) | +.83/0 | -.28/-.79 | 0/-.51 | +.43/+.08 | +.59/+.08 | +.67/+.31 | +1.10/+.59 | +1.38/+.87 |

**Housing bores for bearing ODs, thousandths**
| OD range | H7 | J7 | K7 | M7 | N7 | P7 |
|---|---|---|---|---|---|---|
| 18-30 mm (0.875, 1.125, 28 mm) | +.83/0 | +.47/-.35 (est) | +.24/-.59 (est) | 0/-.83 (est) | -.28/-1.10 (est) | -.55/-1.38 (est) |
| 30-50 mm (1.375, 32 mm) | +.98/0 | +.55/-.43 | +.28/-.71 | 0/-.98 (est) | -.31/-1.30 | -.67/-1.65 |

Normal-class bearing rings (ISO 492, est): bore 0/-0.0003 to 18 mm, 0/-0.0004 to 30 mm; OD 0/-0.00035 to 30 mm,
0/-0.00043 to 50 mm. Worked example: 1.125 OD in N7 = 0.0001 loose to 0.0011 tight (derived).

**ANSI B4.1 inch classes, thousandths (hole / shaft, fit)** [G3]
| Class | 0.24-0.40 | 0.40-0.71 | 0.71-1.19 |
|---|---|---|---|
| RC2 sliding (H6/g5) | +.4/0, -.2/-.45; .2 to .85 clr | +.4/0, -.25/-.55; .25 to .95 | +.5/0, -.3/-.7; .3 to 1.2 |
| RC4 close running (H8/f7) | +.9/0, -.5/-1.1; .5 to 2.0 | +1.0/0, -.6/-1.3; .6 to 2.3 | +1.2/0, -.8/-1.6; .8 to 2.8 |
| LC2 locational (H7/h6) | +.6/0, 0/-.4; 0 to 1.0 | +.7/0, 0/-.4; 0 to 1.1 | +.8/0, 0/-.5; 0 to 1.3 |
| LN2 locational press (H7/p6) | +.6/0, +1.0/+.6; 0 to 1.0 int | +.7/0, +1.1/+.7; 0 to 1.1 | +.8/0, +1.3/+.8; 0 to 1.3 |
| FN2 medium drive (H7/s6) | +.6/0, +1.4/+1.0; .4 to 1.4 int | +.7/0, +1.6/+1.2; .5 to 1.6 | +.8/0, +1.9/+1.4; .6 to 1.9 |
Example: 0.500 pin pressed FN2: hole 0.5000-0.5007, pin 0.5012-0.5016 [G3].

**Bearing fits by load** [G8][G6][G7][G1]
- Inner ring turns with the load (driven shaft): interference on the shaft (j5 to 18 mm, k5 18-100 mm; j6 for light
  or variable load), clearance housing H7/H8 so the floating bearing can slide.
- Outer ring turns relative to the load (idler gear or wheel on a dead stud): interference in the
  housing (N7 normal-heavy, P7 heavy shock, M7 light/indeterminate, K7 where it must not slide), clearance on the
  stud (g6/h6).
- Aluminum and thin-wall housings need about one grade tighter than iron; aluminum grows about 2x iron with heat;
  consider an O-ring in the bore against creep and C3 clearance when fits are tight [G8][G42]. Keep interference
  under about D/1000 [G8]. Tight fits can cut radial play 50-80% [G36].
- Seat form: housing cylindricity IT4-IT5 (about 0.00025 to 0.00035 at 1 in, est), shaft IT3-IT4; shoulder runout
  IT3-IT4; Ra 32 shaft, 63 housing for small bearings [G9].
- **Against the plugin's FITS**: press_al_housing (-0.0005/-0.0002) is about an M7 to light N7 at 1.125; slip_al_housing
  (0/+0.0005) about H6/H7; press_shaft (0/+0.0003) about k5; slip_shaft (-0.0005/-0.0002) about g6. These agree with
  the industry bands. FRC teams press flanged bearings harder in thin plate (1.1235 reamer = 0.0015 tight) [F25];
  that is P7-and-beyond and only safe with retained flanged bearings in aluminum.

**Dowel pins** [G10][G11][G30][G28]
- ANSI dowels are nominal +0.0002 (+/-0.0001); hardened pins for press fits.
- Press hole about nominal -0.0001 to +0.0002, slip hole +0.0003 to +0.0008, both reamed (est; Engineers Edge's
  +/-0.0005 table is a ceiling, not a target).
- One round pin + one diamond pin or slot; two round pins over-constrain. Space pins as far apart as the part allows.
  Press 1.5 to 2x dia deep, slip about 1x (est). Vent blind press holes. Pattern that only assembles one way.

## 11. GD&T (ASME Y14.5-2018)

**Datums** [G5][G38][G41]
- Pick datums the part is located by in the assembly: A = mounting face (3 points), B = main bore or pin (2), C =
  second pin, slot or flat for clocking (1). On thin plates and discs the face is primary.
- Two coaxial bearing bores that locate together become one common datum A-B. Labels skip I, O, Q, X, Y, Z.
- Use RFS on centring datums (bearing bores, pilots); MMC on clearance features; LMC to protect a wall or
  engagement [G5][G41].
- Don't pick datums for inspection convenience; don't put orientation or runout on a feature with no datum [G41].

**Core rules** [G19][G21][G41][G50]
- Rule 1 (envelope): size limits also control form at MMC. State "ASME Y14.5-2018" on every drawing.
- Bonus: tolerance at MMC grows by how far the feature is from MMC. Virtual condition: hole = MMC - tol, pin = MMC +
  tol; that is the gauge pin size.
- **Concentricity and symmetry are gone in 2018**: use runout (rotating diameters and faces) or position RFS for
  coaxial features, position or profile for symmetric ones. Gate: fail a concentricity callout.
- Form controls (flatness, circularity, cylindricity) take no datum; orientation and runout need one.
- Profile of a surface for curves and complex shapes, bilateral by default (0.010 = +/-0.005), "U" for unequal;
  with datums it controls location too. Profile plus position cover most drawings. Prefer profile over +/- on radii.
- Basic dimensions are boxed and exact; they override the title block.

**Hole patterns** [G4][G2][G43][G18][G37]
- Floating fastener (clearance in both parts): T = H - F. #10 (0.190) in 0.201: dia 0.011 at MMC; 1/4 in 0.266:
  dia 0.016.
- Fixed fastener (tapped or pressed in one part): T1 + T2 = H - F, usually split so the tapped hole gets the larger
  share. #10 in 0.201: about dia 0.005 each. The plugin's position_callout default 0.005 fits this.
- Design to 80-90% of the calculated T [G4].
- Projected tolerance zone on tapped holes and press-fit studs when the mating part is thicker than the bolt dia
  or the tapped part: project at least the mating part's thickness [G18][G43].
- Composite position when a pattern must match a mating part tightly but its location on the part can be loose
  (motor face, cover): big upper zone to A|B|C, small lower zone hole to hole [G37].
- True position from measurement = 2 x sqrt(dx^2 + dy^2); a round zone gives about 57% more area than +/- boxes
  [G41].

## 12. Tolerance stack-ups [G16]

- Build the loop: define the gap's min and max need, trace head to tail, + grows the gap, - shrinks it. Make each
  tolerance equal-bilateral first (10.0 +0.3/-0 -> 10.15 +/-0.15). Position dia 0.004 adds +/-0.002.
- **Worst case** (sum of tolerances) for 3-4 contributors, safety-critical interfaces and low volume. This is the
  FRC and prototype default: few parts are built.
- **RSS** (root sum square) above about 4 contributors at volume, only if processes are centred; multiply by 1.5 if
  the shop runs near +/-2 sigma; parts from one machine or lot don't cancel.
- Shrink a stack by tightening the 1-2 biggest contributors and loosening the rest. Include title-block tolerances,
  press-fit deformation and heat (aluminum grows about 0.004 per 8 in over 20 C).
- Shaft stacks: plan 0.010 to 0.020 axial float or shim space; put bearing width tolerance (often 0/-0.005) and
  ring-groove tolerance in the loop (est). Plugin rule "+0.01 per shaft section" is consistent.

## 13. Surface finish, inspection, drawings

**Finish** [M5][M7][G14][G23][G9][G24]
| Ra (uin) | Use |
|---|---|
| 125 | default machined (curved faces) |
| 63 | flat milled faces, housing bearing bores, static O-ring glands (64-128 ok) |
| 32 | shaft bearing seats, press-fit bores, mating faces, O-ring gland preferred |
| 16 | ground fits, rotary seal shafts (needs a finishing process) |
| 4-8 | lapped, polished seal and bearing journals |
- Call finish only on functional faces; everything else default [M5][M7]. Symbol with a bar = machine it; circle =
  as cast or as stock [G23].

**Inspection** [G22][G32][G44]
- Gauge resolves 1/10 of the tolerance. Calipers are good to about 0.001 per inch of reading, so a calipers-only
  shop can't check +/-0.001: bearing bores need pin gauges, a bore gauge or a go/no-go plug.
- Go/no-go plugs check size, not form; GD&T callouts cost inspection time, so put them on critical features only.

**Drawing minimum** [G31][G29][G35][G34]
- Title block: part number, name, material, finish/coating, quantity, units, standard (ASME Y14.5-2018), general
  tolerances, revision. "n X" not "TYP". No leading zero under 1 in inch (.250). Don't dimension to hidden lines.
- General tolerance block common in US shops: .X +/-.030, .XX +/-.010, .XXX +/-.005, angles +/-0.5 deg (est; sources
  show variants like .X +/-.1 / .XX +/-.03 / .XXX +/-.008). Set it to the shop's capability. ISO 2768-m alternative:
  +/-0.004 to 0.24, +/-0.008 to 1.18, +/-0.012 to 4.72; 2768-f half that [M7][G45].
- With a STEP-only (model-based) handoff, still send one page listing fits, GD&T, finish and coating (est).
- Coated fits: give both the machine-to size and the after-coat size, or "MASK dia ___ BEFORE ANODIZE" [G27].

## 14. Product polish: industry habits that FRC parts usually lack

These are habits pro shops and product teams use that make a part read as engineered. Use them on product
parts unless they cost a fit or a deadline.
1. **Datum-first parts.** Every made part has A/B/C from its function, tolerances only where a stack needs them,
   and a one-page drawing (sections 11-13). Most FRC parts have none.
2. **One-setup thinking.** Put precision features in one clamping (bearing bore pairs, gear centres, motor pilot
   and bolt circle) and say so on the drawing. Use 3+2 for angled motor faces instead of a second fixture.
3. **Consistent radii.** One inside radius per part (sized to depth/3 and a stock tool), one edge break note,
   floor radius under the wall radius. Pocket shapes follow load paths (struts between bolts and bearings, large
   radii) rather than ornamental triangles [F23][F36].
4. **Turned parts look turned.** Bearing shoulders at catalog heights, DIN 509 reliefs, chamfered thread starts,
   ring grooves to the ring maker's table, centre holes only where allowed.
5. **Finish where it works.** Ra 32 on seats, 63 on faces, bead blast plus Type II on the rest; bearing bores and
   threads masked; part numbers engraved 0.018 x 0.012 in sans-serif [M2][M12].
6. **Material by job.** 7075 for loaded parts, 6061 where welded or bent, MIC-6 for fixtures, 303 or 4140 for small
   steel shafts, ground stock where a journal can stay stock size.
7. **Thread choices that last.** Inserts in aluminum where a thread is reused, projected-zone position on tapped
   holes that locate thick parts, thread-milled large threads.
8. **Stacks on paper.** A worst-case stack for every shaft and every running gap before the part is cut.
