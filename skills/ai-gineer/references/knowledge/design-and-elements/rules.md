# Design and machine elements: rules for ai-gineer (Dec 17 2026 research pass)

Inches, lb, in-lb. Tags point to sources.md (ID design, BR bearings, FA fasteners, PT power transmission, FC FRC COTS
and assembly). (gen) = common engineering practice no fetched source confirmed: a starting value, not a hard limit.
(house) = an example value, not a default. Use it only if the project CONSTRAINTS.md names it. Lookup tables live in selection.md, geometry check
specs in checks.md. A project's own constraints, in that module's CONSTRAINTS.md, win over anything here.
The plugin carries no team defaults.

## 0. What this adds to the plugin, and where it disagrees with it
The plugin already covers process DFM (CNC, plate, sheet metal, die cast), basic fasteners and bearings, GD&T and
the checks in the gate. This pass adds: industrial design and CMF, bearing selection and real ISO fits,
fastener torque, preload, head pressure, inserts and locking, gear strength and gear body proportions, belt ratings and
geometry, chain, shafts, keys and splines, springs, seals, design for assembly and service, and FRC COTS interfaces.

Corrections other sources disagree on (do not invent a team rule to settle them):
1. **Bearing fit bands (standards.FITS)**: housing press -0.0005/-0.0002 is right only for a *stationary* outer ring.
   A *rotating* outer ring (wheel, pulley or idler on a dead axle) in Al needs -0.0010/-0.0004 (OD up to 1.2) or
   -0.0012/-0.0005 (OD 1.2 to 2.0), plus a shoulder and retainer. Shaft slip becomes -0.0006/-0.0002; shaft press
   +0.0001/+0.0004 at 0.7 to 1.2 in (m5 +0.0003/+0.0006 for shock). Housing slip 0/+0.0005 (H6) stays. [BR1-BR5]
2. **Thin-section (3.5 in azimuth) bearings in Al or Mg**: a 50 F rise loses about 0.0012 of interference, more than a
   whole fit band. Use line-to-line plus an axial clamp, or a steel/Ti liner, never interference alone. [BR2][BR9]
3. **Thread engagement in aluminum**: published tables are about 2 d for steel screws in Al [FA5]. 1.5 d is a
   common shop practice in 7075. The project picks one. Mg is 2 to 2.5 d or a coil insert.
4. **Gear pressure angle**: WCP and VEXpro 20 DP lines are 14.5 deg; 32 DP COTS is 20 deg [FC5]. Never mesh 14.5 with 20.
5. **Running centre distance**: WCP calls +0.0015 to +0.003 standard at 20 DP [FC5]. The SPEC names the extra. It is not a plugin default.
6. **Head bearing pressure**: a #10 SHCS at full clamp (about 2,100 lb) puts about 47 ksi under its head, over AZ91's
   41 ksi limit; a 1/4-20 puts about 61 ksi, over 6061's 52 ksi. Use hardened washers there. [FA20]
7. **Kraken face holes**: WCP lists "11 holes, 30 deg apart" on the 2.000 (X60) and 1.375 (X44) bolt circles [FC3][FC4].
   Model from the vendor STEP, never from this text.

---------------------------------------------------------------------------------------------------
## 1. Industrial design: a product, not a plate with holes
Apply in this order: form, edges, splits, fasteners, CMF, markings, then the polish checks (checks.md ID-*).

### 1.1 Principles (Rams, for mechanisms) [ID5][ID39]
- Every feature has a job or goes. Ornament only where it costs nothing.
- The structure explains itself: load path, service points and removal directions are visible.
- Honest materials and finishes: no fake carbon, no chrome paint on plastic.
- Nothing arbitrary: every radius, web, pitch and angle comes from a short chosen list. Fewer parts, fastener types,
  colors and radii.
- Show functional elements (handles, batteries, serviced parts) instead of hiding them. No sci-fi costume cues.

### 1.2 Form language [ID1-ID3]
- Two levels of form: major (silhouette, main surfaces) and minor (radii, splits, reveals). Minor details agree with
  each other and with the major form. [ID2]
- One design language for the whole module and the next one: signature geometry, radius family, material hierarchy,
  color strategy, marks. [ID3]
- Hierarchy (gen): primary = the module envelope (one clear plan shape: rounded rectangle or D); secondary = motor pod,
  gearbox, fork; tertiary = bosses, pockets, text. Tertiary features never break the primary silhouette.
- One gesture (gen): pick one dominant line (the fork side profile or a constant-width band round the module) and make
  other edges parallel, concentric or tangent to it. Snap angles to 0/15/30/45/60/90; 17 deg here and 23 there reads
  accidental.
- Repeat 2 or 3 key dimensions (plate thickness, band width, boss wall) across parts so the eye finds the rhythm (gen).
- Visual weight (gen): mass low and centred reads stable; dark colours low and on structure, accent up top or small.
- Edge meaning: sharp edges read precise, uniform fillets read generic and utilitarian, curvature (G2) blends read
  refined. A soft overall form with a few crisp "bone lines" reads mature and expensive; fillets everywhere read cheap.
  [ID1] Pair one large soft radius family on the outer shell with crisp chamfers at machined interfaces (gen).

### 1.3 Radius families and edges
- At most 3 exterior radii per module, stepped 2 to 3x apart (house: R0.03 edge, R0.125 secondary, R0.375 to 0.5
  shell). Never two radii within 30% of each other on one part: near-equal radii look like mistakes (gen).
- Where an outer corner wraps a hole or boss, outer R = boss R + constant wall, so the wall band reads even (gen).
- Fillet order: large before small, concave before convex; a secondary fillet is smaller than the primary it runs over
  [ID9][ID10]. Each radius its own feature so it can be suppressed for CAM [ID9].
- No sharp exterior edge ships: 0.010 x 45 is the shop minimum [ID11]; anodize wants 0.010 to 0.020 [ID22].
  House: 0.03 chamfer on visible exterior edges, 0.02 on hidden and machined interfaces.
- On 7075, chamfer by default: one chamfer tool does every size at no extra cycle time; exterior fillets need a
  corner-rounding cutter per radius or slow 3D passes [ID11][ID12]. Fillet only handled or hero edges, at stock
  corner-rounder radii (1/32, 1/16, 1/8, 3/16, 1/4) (gen). Cosmetic fillets go in last, once geometry is frozen [ID12].

### 1.4 Surfacing and continuity [ID1][ID6-ID8]
- G0 touches, G1 tangent (circular fillet), G2 curvature-continuous, G3 rate-of-curvature continuous (car body).
- A G1 fillet shows a break line in reflections where the arc meets the flat; G2 keeps highlights continuous [ID1].
  Zebra test: kink at G0, sharp bend at G1, smooth flow at G2 (gen).
- Onshape fillet sections: Distance (circular), Conic with Rho (<0.5 elliptical, 0.5 parabolic, >0.5 hyperbolic),
  Curvature with Magnitude 0 to 0.999; also Width (constant chord), Variable with smooth transition, Partial [ID7].
  Conic and curvature fillets are splines: they can't be called out as a radius on a drawing [ID6].
- Spend G2 where the tooling is already paid: printed (Ti, SLS, resin, FDM) and cast parts, big covers, hubs, grips.
  Keep circular G1 or chamfers on 3-axis 7075 plate, hidden faces and anything inspected by radius [ID6][ID11].
  Under about R0.06 the difference can't be seen (gen). Conic Rho 0.4 to 0.5 gives a crisper shoulder on printed
  covers next to chamfered metal (gen).
- build123d fillet() is circular only (gen): make G2 in Onshape (Curvature fillet) or a lofted/swept profile.

### 1.5 Parting lines, split lines, reveals
- Put splits where a line is wanted anyway (horizontal bands, fillet tangent lines), never across the middle of a flat
  face. Feature the split deliberately rather than hide it [ID16][ID18].
- Seam chamfer 0.008 to 0.016 on each half so small mismatch can't show a ledge [ID16].
- Lip (shadow-line) joint beats a butt joint: self-aligns, hides gaps and flatness error. For 0.063 walls: lip
  0.008 to 0.071 inboard of the inner edge, 0.063 tall, 0.016 chamfer on both outside edges [ID13][ID14].
- Deliberate step: when outlines can't match exactly, size one side so a 0 to 0.004 step always exists on one
  consistent side, never a hook; keep 0.010 of straight wall before a split on a rounded edge [ID15].
  Over about 0.004 a step is visible and felt [ID17].
- Reveal groove (gen, no standard exists [ID15]): 0.030 to 0.060 wide, depth at least the width; one reveal width per
  module, run continuously, never stopped mid-face.
- Plates and covers: proud or shy by 0.020 to 0.030, never almost flush (gen). Pins or stepped lips locate halves
  before screws [ID17].

### 1.6 CMF (colour, material, finish) [ID4][ID21-ID28][ID41-ID43]
- Three colours at most: base, secondary neutral, one accent. Use colour to separate touch points [ID4].
  House palette: bead-blast black or clear anodize on 7075; black dyed SLS for printed structure; Ti left bead-blast
  grey as the hero material; one team accent colour only on touch points (latches, quick releases, encoder caps).
- Don't try to colour-match different materials; give each its own colour on purpose [ID4]. 6061 and 7075 drift apart
  at thick coats (tan-black vs blue-grey) [ID23]; black and clear match best (gen). Dye one batch at one vendor [ID22].
- Texture separates parts and hides marks for free; gloss vs matte on one dark colour is a tonal accent [ID4].
- Anodize II: 0.0002 to 0.0012 thick; III (hard): 0.0005 to 0.002, darker, dyes poorly; about half is growth, so
  holes shrink and ODs grow [ID21][ID22]. Bead blast before anodize hides tool marks and doesn't change size; mask
  threads, O-ring grooves and seal faces; call the media ("#70-100 glass bead") [ID24].
- Powder coat 0.002 to 0.003 (to 0.006), line of sight only, never on bores or bearing seats [ID25]. Cerakote 0.001
  to 0.002 (Formlabs reports 0.0002 to 0.001 on resin and PA12), alumina blast prep [ID26][ID27]. PVD 0.000004 to
  0.0004, dark (TiAlN), grey (CrN), gold (TiN), fine on Ti prints [ID28].
- SLS PA12: media blast, then tumble (cuts roughness about 80%), dye black, vapor smooth for gloss [ID41].
- Mg die cast must be coated: degrease, vibratory deburr, powder coat (cure over 356 F) [ID43]; plan dark grey or black.
- Put the finish on the drawing and BOM (spec, type, class, colour, mask list) or it gets lost [ID42].

### 1.7 Fasteners as a design element [ID37][ID38][FC28]
- One head style per module, at most 2 thread sizes (house: #10-32 structure, #6-32 or M3 covers), at most 3 lengths.
- Counterbore socket heads 0.010 to 0.020 below the face; proud by 0.01 looks like an error (gen).
- Patterns on one pitch circle or grid, symmetric about the part's main axis, equal edge distance; clock a bolt circle
  so a hole sits on a centreline; align screw rows with reveals and plate edges (gen).
- Show what is serviced, hide what isn't [ID39]. Captive screws, in the accent colour, on pit-removable covers (gen).

### 1.8 Markings [ID29-ID34]
- CNC text recessed: stroke 0.018 (soft) / 0.033 (hard metal), 0.012 deep, rounded sans [ID32]. Engrave-and-fill
  0.015 deep, stroke 0.030, spacing 0.025 [ID30]. Laser mark after anodize: white mark, no depth, cheapest [ID31].
- Cast or molded raised text 0.02, bold sans, not on rib tops [ID33]. SLS stroke 0.017, depth 0.016 to 0.020, up-facing
  best; FDM stroke 0.033, height 0.06 (0.07 to 0.08 on vertical faces) [ID34].
- House: one marking face per part, aligned with equal margins, one font, part number 0.10 cap height, logo 0.20.
  Alignment marks (azimuth zero, gear timing) are 0.010 deep V-lines on both mating parts, not text.

### 1.9 Lightening that looks designed [ID35][ID36]
- Isogrid (triangles) for plates loaded in several directions; orthogrid only for one-direction beams [ID35].
- One web width and one corner radius per pattern; pocket corner R at least depth/3; blend ribs into walls [ID36].
  House for 7075: web 0.080 to 0.125 (pick one), corner R 0.0625 or 0.125, floor 0.040 minimum, border band 1.5x web.
- Build pockets as inward offsets of the outline and of a constant boss ring round every hole, so every web is
  parallel-sided; densest webs on the load path between bores and mount holes (gen).
- No swiss cheese: random circles, mixed pocket shapes, varying webs, pockets clipping edges. A few big shaped windows
  beat many small holes in looks and cycle time (gen).

### 1.10 Product polish moves, cheap first [ID11][ID14][ID24][ID31][ID37][ID40][ID41]
1. One edge rule (0.03 visible / 0.02 hidden chamfer), one radius family, one pocket corner radius per module.
2. Bead blast plus black or clear anodize on all 7075; accent colour only on touch points.
3. Lip joints or seam chamfers on every printed cover; covers proud or shy 0.020 to 0.030.
4. One head style, counterbored, on symmetric pitch circles.
5. Wire channels printed into covers (house: 0.25 wide, 0.040 retaining lip), grommet-edged pass-throughs, no cable
   across a visible face, service slack left [ID40].
6. Laser-marked part numbers and azimuth zero marks after anodize.
7. Same plate thickness and band width repeated; black dyed and tumbled SLS so prints read as molded parts.
8. Ti printed parts shown, bead-blast grey, with G2 blends where the print allows.
- Cost traps: 3D-contoured fillets on CNC parts, Type III colour matching, mixed-alloy dyed colours, powder coat on
  bores, tight cosmetic Ra callouts, engraving many faces, G2 on machined parts, many small pockets, polishing,
  specialty fasteners.

---------------------------------------------------------------------------------------------------
## 2. Bearings (tables: selection.md S2)
- Type by load (selection.md S2.1): deep groove for shafts, gearboxes, idlers; angular contact only in opposed pairs or
  with steady thrust; four-point X thin-section for one bearing taking radial + thrust + moment (azimuth), never two on
  one shaft; needles only on hardened (58 HRC+) ground shafts or with an inner ring; bushings for slow pivots and dirt.
  [BR9][BR10][BR15][BR17]
- Shaft layout: one bearing fixed axially on both rings, the other floating, so heat can't preload the pair (gen).
- The ring that turns relative to the load gets the interference fit [BR1][BR2]. ABEC bores are always at or under
  nominal, so a shaft cut to nominal is already a light press [BR6].
- Light-alloy housings need more interference than steel tables; split and thin housings less; max interference
  0.001 x d; if both rings press or interference is over about 0.0005, specify C3 clearance [BR1][BR7][BR8].
- Life L10 = (C/P)^3 x 1e6 rev (ball). Static: s0 = C0/P0 at least 1.5 on FRC peak loads, never under 1 [BR14].
  A thin-section rating assumes rigid support; a thin printed or Mg housing lowers it [BR9].
- Shoulders: shaft shoulder between da_min and da_max (or d to land L1 on thin-section), housing shoulder within
  Da_max (or above land L2), seat fillet at most ra_max (or F) so the ring sits flat; shoulder at least 0.020 tall;
  seat at least as long as the bearing [BR9][BR12][BR13]. Without a table: shaft shoulder d + 0.15 to 0.27 (D - d).
- Retention, cheapest first: shoulder + retaining ring (square-cornered part or a flat washer against the ring; a
  chamfered bearing cut one ring's rating from 5,950 to 1,650 lb [BR20]); clamp plate over the outer ring (default for
  Al, Mg, plastic and thin-section); flanged bearing clamped between plates; retaining compound (641 for parts that come
  out, 609/648 for never) [BR18][BR19]. Do not add a separate case whose only job is to hold one bearing.
- Preload: back-to-back pairs for moment stiffness (short wheel axle); spring (wave) preload holds as parts grow,
  position preload is stiffer but drifts with heat; light preload is the FRC default [BR15][PT20]. X bearings can be
  bought with internal preload [BR9].
- Seals: 2RS lip seals drag and limit lip speed to about 8 to 10 m/s (about 8,000 rpm at 0.75 in); ZZ shields add no
  drag. House: 2RS on wheel, azimuth and pivot bearings near the carpet, ZZ inside covers on fast first stages [BR16].
- Housings: Mg castings crack under interference unless stress stays under about 7 ksi: use a pressed steel sleeve or
  slip + 641 + clamp plate [FA21]. Printed housings creep: slip or light fit plus a clamp or flange, or a pressed Al
  sleeve; FDM bores printed 0.004 to 0.008 under and reamed (gen). Ti print: machine the seat (gen).
- Bushings (iglidur): press into H7, bore reaches size only after pressing; shaft h9; housing wall 0.06 min in Al
  [BR17].

## 3. Fasteners, inserts, pins (tables: selection.md S3)
- Default UNC; UNF (#10-32) for thin walls and vendor faces. Fine threads strip more easily in Al and Mg (gen).
- Hole classes: close where the bolt locates or head area matters; free for router/waterjet multi-bolt patterns
  (about +/-0.005 position error) (gen). Edge distance at least 1.5x hole dia in plate (gen).
- Tapped depth: engagement per material (section 0 item 3); screw length at most tapped depth minus 1 pitch; drill
  depth = thread + 3 to 4 pitches + point (0.3 x drill dia); 0.030 wall to the far side or go through [FA6] (gen).
  Threads past about 2.5 d add nothing [FA6].
- Torque = K x D x F, K 0.20 dry, 0.15 lubricated; about 90% of torque goes to friction, so preload scatters about
  +/-25% [FA3][FA4][FA9]. Button and flat heads take about half SHCS torque and cam out: not for critical joints [FA4].
- Preload is what stops loosening; loosening starts with slip under the head. Long grip (at least 2 d), few
  interfaces; short stiff plate sandwiches loosen first, so threadlock them or lengthen with spacers [FA9] (gen).
- Never clamp directly on printed plastic: put a metal compression sleeve in the load path (gen).
- Locking (selection.md S3.4): 243 on steel into Al/Mg, 222 at #6 and under, 262 only for never-serviced studs, 425
  on plastic (never 2xx on plastic); nylon lock nuts on through-bolt pivots; Nord-Lock needs a harder surface (hardened
  washer on Al); split washers don't work [FA7][FA8][FA9].
- Inserts: heat-set in plastic sized per the chosen insert's datasheet (brands differ by 0.03), hole 0.04 deeper than
  the insert, boss OD per table [FA10][FA11]; Heli-Coil for reused or loaded threads in Al and Mg (coated Al inserts in
  Mg) [FA12][FA13]; PEM nuts in sheet with min thickness, edge distance and hardness limits (7075-T6 is too hard for
  type S) [FA14-FA16].
- Dowels: press in one part (0.0005 under nominal), slip in the other (0.0015 to 0.002 over), drilled then reamed,
  chamfered both ends, vented if blind; one round + one diamond pin as far apart as possible [FA17][FA18] (gen).
- Spring pins in drilled holes: pin dia at most d/3, hub wall at least 1.5x pin [FA19].
- Shoulder bolts: thread is one size down; clamp the shoulder, not the part; shoulder 0.002 to 0.005 longer than the
  part it carries for a free pivot (gen).
- Galvanic: Mg is most anodic. Steel screws on Mg get 5000/6000 Al washers or coatings extended 0.125 to 0.25 past the
  joint, no water traps, through-bolts so the casting is in compression [FA21].

## 4. Gears (tables: selection.md S4)
- Never mix DP with module (20 DP is m 1.27, not 1.25) or 14.5 with 20 deg [PT2] [FC5].
- Pressure angle: 20 default; 14.5 smoother, weaker root (COTS 20 DP); 25 for very low tooth count custom pinions
  (stronger root, more bearing load) (gen). Contact ratio at least 1.2 [PT2].
- Undercut below 32 T (14.5), 17 T (20), 12 T (25); 14 to 16 T usable at 20 deg after a strength check; to avoid
  undercut shift x = 1 - (N/2) sin^2(PA) (12 T: 0.30) and give the mate -x or open C [PT1][PT2].
- Face width 3p to 5p (20 DP: 0.47 to 0.79; 32 DP: 0.29 to 0.49) and at most about the pinion pitch dia [PT3] (gen).
  FRC runs 0.375 to 0.5 at 20 DP on hardened steel (gen).
- Size by Lewis first (sigma = Wt Kv P / (F Y)), then AGMA with overload Ko 1.5 to 1.75 for wheel impacts, rim
  factor and load distribution [PT3]. Worked: 14 T 20 DP, 0.5 face, 80 in-lb gives about 33 ksi Lewis. Allowables
  in selection.md S4.2; SF under 1 never, 1 to 2 is listed for review.
- Al gears run against a hardened steel pinion, never Al on Al at load; anodize doesn't help root bending; wire EDM
  recast lowers fatigue, so ask for skim passes (gen).
- Gear body: rim under the root at least 1.2x whole depth (1.5x when lightened); web at least 0.5 F and 2/P; hub
  length 1 to 1.5x bore; lightening stays inside root dia minus 2 rims, spokes at least rim thick, 4+ spokes, R0.03
  spoke roots; no lightening when root-to-bore is under 2 whole depths; plastic or printed gears keep 2 whole depths
  from root to any flat or keyway [PT3][PT6] (gen).
- Internal gears: ring over 34 T and ring minus pinion over 9 T [PT2]. Planetary: Zr = Zs + 2Zp, (Zs + Zr)/N integer,
  adjacency (Zs + Zp) sin(180/N) > Zp + 2, ratio 1 + Zr/Zs (ring fixed) [PT7].
- Helical thrust Wa = Wt tan(helix); worm self-locking only under about 3 deg lead and unreliable under vibration;
  bevels need a shim to set backlash [PT2] (gen).
- Uncrowned spur gears tolerate about 0.0005 rad slope; crown when the shaft slope is larger [PT17].
- Backlash: AGMA coarse pitch 0.005 to 0.015 at C under 5; fine pitch 0.002 to 0.006 (gen) [PT4]. Opening C by dC
  adds about 0.73 dC of backlash at 20 deg (gen). The SPEC mesh mode, running or precise, decides which is used.
- Open steel gears: light lithium or PTFE grease; shield meshes near the carpet (dust sticks to grease) (gen).

## 5. Belts and chain (tables: selection.md S5)
- Belts: HTD 5 mm (9/15 wide) is the FRC standard; GT2/GT3 carry more and slop less in a small package [FC9] (gen).
  Never mix profiles. Use 15 mm for any belt that sees stall torque: an 18 T 5 mm 9 mm belt is over rating at Kraken
  stall [PT10] (gen).
- Teeth in mesh on the small pulley at least 6 (derate below); small pulley pitch dia at least the belt width; small
  pulley minimums in S5.1 [PT8][PT10]. FRC guides avoid HTD under 24 T for belt life where room allows [FC11].
- Flange at least one pulley; both when C is at least 8x the small pulley dia or the shafts are vertical [PT8].
  (Team pulley flange geometry stays as in standards.PULLEY_RULES.)
- Idlers only when needed, slack side, backside idler OD at least the small pulley PD, minimum wrap [PT8].
- Centre distance from the stock belt length; leave install and tension take-up (slot or eccentric) or set fixed C
  from the calculator plus the vendor offset (WCP: first stage 0 to 0.003 under, conveyors 0.015 to 0.020 under) [FC9].
- Chain: #25 default, #35 for heavy load [FC11]. Small sprocket 17 T general (12 T low speed, FRC drives accept 9 to 12
  with wear), ratio at most 7:1 (5:1 ideal), wrap at least 120 deg, C 30 to 50 pitches (under 20 only with a
  tensioner), even link count, no half links, tensioner on the slack side [PT11]. Check stall chain pull: 80 in-lb
  after 10:1 on a 16 T #25 is about 1,250 lb, past its break load (gen arithmetic).

## 6. Shafts and torque transfer (tables: selection.md S6)
- FRC hex: size torsion on the inscribed round (conservative); hex bores 0.501 to 0.505 AF for 1/2 hex [FC18] (gen).
  Rounded hex rides in a 13.75 mm round bearing bore [FC1][FC10].
- Retain on SplineXS and hex ends with a #10-32 end screw and washer rather than a clip (clips can deform motor
  shafts) [FC2]. Never cut or modify a bought part.
- Torque paths, strongest first (gen): integral / spline / hex / key / clamp hub / cross pin / set screw. Set screws
  locate only and slip under FRC shock: never the only drive path [PT15][PT16].
- Keys per ANSI B17.1 (S6.1); key length 1 to 1.5x shaft dia; end-mill keyseat Kt 2.2 bending, 3.0 torsion [PT14][PT17].
- Deflection limits: deep-groove bearing slope 0.001 to 0.003 rad (target under 0.001), mesh deflection 0.003 at 20 to
  50 DP, aim for half where stiffness is cheap; first critical speed at least 2x running speed [PT17].
- Stress raisers: retaining ring groove Kt about 5 bending, sharp shoulder 2.7, well-rounded (r/d 0.1) 1.7. Put ring
  grooves in low-moment zones; shoulder fillet r/d 0.02 to 0.06 and smaller than the bearing corner [PT17].
- Ring grooves: edge margin at least 3x groove depth; flat bottom, sharp corners; shock load at most 50% of rating;
  catalog ratings assume 45 ksi steel, so derate in Al [PT18][PT19][BR20]. No grooves in printed plastic (gen).
- Axial stacks: worst-case every bearing stack; end play 0.005 to 0.030; one faceable spacer or shim instead of tight
  tolerances everywhere [FC37] (gen).

## 7. Springs (tables: selection.md S7)
- Index D/d 5 to 10 (4 to 12 usable); rod clearance on ID, OD under 0.96x the hole (OD grows 3 to 4% compressed)
  [PT21][PT22].
- Min working force at least 1/3 of max; never load to solid; stress at solid over 40% of tensile needs set removal,
  over 60% redesign [PT21][PT22]. Working deflection at most 85% of free-to-solid (gen).
- Unguided free length / mean dia under 4 (ground ends, parallel plates) or put it on a rod or in a bore (gen).
- Music wire default (rusts, to 250 F); 302 stainless 10 to 15% weaker; chrome silicon for shock (gen).
- Torsion springs wind closed; arbor at most 90% of wound ID (gen). Avoid extension hooks for repeated cycles (gen).
- Wave springs preload deep-groove pairs and soak up stack and heat growth; push on the slip-fit outer ring; C3/C4
  clearance works best [PT20][PT23].
- Detents: ball or spring plungers by end force, 90 to 120 deg notch, hardened insert in Al (gen).

## 8. Seals and enclosures (tables: selection.md S8)
- FRC threats are carpet fuzz, rubber crumbs, chips and dust, not water (gen). Enough: 2RS bearings, covers on belts
  and gears within about 1 in of the carpet, a labyrinth (2 to 3 turns, 0.010 to 0.030 gaps, zero drag) or brush at
  the wheel hub: about IP5X [PT27] (gen). O-rings only for grease-holding printed/cast housings or pneumatics; lip
  seals only for oil or grease filled gearboxes (they add drag).
- O-ring glands: squeeze, fill and finish per S8.1; chamfer groove entries; 0 to 5% stretch [PT24][PT25].
- Lip seals need a plunge-ground shaft (Ra 8 to 31 uin, no lead) [PT26].

## 9. Design for assembly and service [FC25-FC37]
- A part earns its place only if it moves relative to its neighbours, must be another material, or must come apart for
  assembly or service; otherwise merge it. Fasteners never earn a place on their own [FC25][FC26].
- One head size and drive per module; preference for service items: quick release, latch, captive screw, screw, nut and
  bolt; under 10 turns to seat; at most 4 fasteners to remove one unit [FC28]. No loose washers or nuts where a tapped
  hole or captured nut works [FC26].
- Build from a base, insert along one axis (top-down) [FC25]. Parts locate before screws engage: pilots, dowels, tabs
  [FC33].
- Poka-yoke: fully symmetric or plainly one-way, never almost symmetric; offset holes, unequal tabs, offset dowel,
  keyed connectors; machine-in labels, not stickers [FC33][FC35].
- Lead-ins on every press or slip fit, pilot, dowel and hex bore (selection.md S9.2) [FC36].
- Tool access: a straight tool path from outside to every service fastener, none behind a gear, belt or motor; access
  volumes in S9.1 [FC31][FC32] (gen).
- Wear items (tread, belts, chain, bearings, motor, encoder magnet) come out along one axis after at most 2 screws,
  without disturbing a mesh or bearing preload (gen). How a particular part comes out is a project constraint, not a rule here.
- Module goals (gen): out with 4 to 6 frame bolts reachable from above; tread swap under 5 min; module swap under 10.
- Wiring: along the frame, strain relief at motor leads, connectors outside moving envelopes, keyed, labelled both
  ends; windows to see belt tension, mesh and tread wear (gen) [FC27][FC35]. Labels 0.10 tall read within 20 in [FC28b].
- Tolerance stacks: worst case for short chains (3 to 4 parts) and every FRC build; RSS only for long chains with
  process data, inflated 1.5x [FC37].

## 10. FRC COTS interfaces to snap to (tables: selection.md S10)
- #10-32 is the ecosystem screw; holes on a 0.5 in grid from a datum (REV MAX pattern repeats every 2.0); 1/2 hex or
  rounded hex shafts, 3/8 hex for light shafts; 1.125 OD bearings for 1/2 shafts; 20 DP 14.5 deg gears; HTD 5 mm
  belts; #25 chain [FC1][FC5][FC7][FC9][FC10][FC11].
- A custom part can expose one of these so a catalog part bolts on without an adapter (gen). Which screw a project uses is that project's constraint.
- Motor faces: X60 2.000 BC and X44 1.375 BC, #10-32, 0.750 pilot 0.1875 proud; give module motor plates both circles
  so X60 and X44 swap (WCP X2 does) [FC3][FC4][FC19].
- Swerve modules bolt to 2x1 rails on the 0.5 grid with #10-32 and keep frame-to-floor constant across versions; class
  references: SDS MK4i (4 x 1.5 wheel), WCP X2 (4 x 2 wheel, 3.5 ID X-contact azimuth, single-bolt wheel removal),
  REV MAXSwerve (3 in wheel, 5.24 square) [FC12][FC13][FC19][FC23].
- Beat the COTS fastener mess: the MK4i Rev2 guide shows six screw sizes (#2 to 1/4-20) in one module [FC12].
