# Picking the machining process (and when not to machine)

Use with rules.md (how to shape the part) and checks.md (what the gate flags). Tags point to sources.md. Inches.
Estimates marked (est).

## 1. Fast decision path

1. Is it mostly round, about one axis (shafts, spacers, hubs, pins, bushings)?
   - Yes, under 1.25 in dia, long and slender (L/D > 4) or high volume: **Swiss turning** [T8][T12].
   - Yes, with flats, cross holes, keyseats or bolt patterns: **mill-turn** (one setup keeps runout under 0.001) or
     lathe + mill second op (runout +0.001-0.003) [T14][T17].
   - Yes, plain: **CNC lathe**; FRC shop: **manual lathe** or buy COTS (shaft, spacer, hex) [F14][F34].
2. Is it a flat profile of constant thickness (plates, gussets, sprockets, brackets before bending)?
   - Under about 0.375 Al with no fits: **laser or waterjet** outsourced, or **CNC router** in house [F2][F21].
   - Needs bearing bores or dowel fits: cut undersize, then **ream or bore** (or make it on the mill) [F21][F27].
   - Thicker than 0.5, or needs pockets with floors, chamfers or tapped faces: **CNC mill** [M1].
   - Many parts, bent flanges: see sheet-plate-tube notes (other knowledge folder).
3. Is it a prismatic block with features on several faces (gearbox plates with bosses, housings, mounts)?
   - Features on 1-2 faces: **3-axis mill**.
   - Features on 3-5 faces, or angled holes: **3+2 (indexed 5-axis)**: one setup, better feature-to-feature
     accuracy, often cheaper than 3 setups on a 3-axis [M1][M15].
   - Freeform or blended surfaces (impellers, ergonomic covers, organic housings): **5-axis continuous** [M15][M16].
4. Is it a tiny or hard feature (sharp inside corner, internal spline, thin slot, hardened part)?
   - **Wire EDM** (0.008 inside R, +/-0.0005) or **sinker EDM**; broach for a single internal hex or keyway [M36][T44].
5. Would casting, molding or printing beat machining at this quantity? See section 4.

## 2. Process compare (one line each)

| Process | Best for | Typical tol (default / best) | Cost and lead | Watch out |
|---|---|---|---|---|
| 3-axis CNC mill | prismatic parts, pockets, 1-2 faces | +/-0.005 / +/-0.001 | $$, 1-3 wk outsourced; setup heavy at qty 1 | each extra face = extra setup [M2][M6] |
| 3+2 mill | many faces, angled holes | +/-0.005 / +/-0.001 | $$-$$$; fewer setups | envelope smaller (10 x 7 x 3.75 Protolabs) [M2] |
| 5-axis continuous | freeform, blends | +/-0.005 / +/-0.002 | $$$ | CAM time; probing [M16] |
| CNC lathe | round parts | +/-0.005 / +/-0.0005 | $, fast | L/D > 4 needs support [T11] |
| Mill-turn | round with milled features | +/-0.002 / +/-0.0005 | $$ | fewer shops [T14] |
| Swiss | small, long, high qty | +/-0.0005 | $ per part at volume, $$$ setup | dia limit about 1.25 [T8] |
| CNC router (FRC) | Al plate profiles 0.090-0.25 | +/-0.005 / +/-0.003 | $ in house, hours | 1/8 bit corners 0.0625 min, tabs, bearing bores need finish [F2][F4] |
| Waterjet | thick plate, any material | +/-0.005 / +/-0.003, taper | $ | taper on thick parts, holes > thickness [M35] |
| Laser (outsourced) | thin plate and sheet | +/-0.005 | $, days (SendCutSend) | HAZ, min hole about 50% t [F22] |
| Wire EDM | sharp, hard, precise | +/-0.0005 / +/-0.0002 | $$$, slow | through features only [M36] |
| Manual mill (FRC) | one-off blocks, cleanup of COTS | +/-0.005 practical | labour heavy | DRO helps; avoid curves [F32] |
| Manual lathe (FRC) | spacers, shafts, bushings | +/-0.002 practical | labour | threads slow; part off issues [F34] |
| Drill press + COTS tube (FRC) | frames, standoffs, simple mounts | +/-0.010 hole position | cheapest | use punched layout or grid tube [F14][F16] |

## 3. Quantity and cost guide (machined parts)
- Qty 1-5: setup and programming dominate; cut setups first, then features. A 2-setup part can cost 1.5-2x a
  1-setup part [M6][M7].
- Qty 10-100: CNC from a job shop or SendCutSend machining; stock material choice (6061 vs 7075) is a cost lever [M27].
- Qty 1,000+ (a 2,000-unit product): ask whether the part should be die cast, extruded, molded, MIM or
  stamped then finish-machined only on the fit faces. Machined-from-billet at 2,000 is usually the last pick for
  housings and the right pick for shafts and precision pins (Swiss or bar-fed lathe) [M42][T8].
- Tolerance and finish drive cost faster than size: each step from +/-0.005 to +/-0.001 to +/-0.0005 is about
  1.5-4x (est from tiers) [G14][G33].

## 4. Machine it, or use another process?
- **Cast then machine** (die cast, investment, sand) when qty > about 500 (die cast) or the shape is hollow,
  ribbed or organic; machine only bores, seats and tapped holes. Pull the cast DFM rules from cast-mold-form
  notes [M42].
- **Mold** plastic covers, clips and housings at qty > about 500-1,000; machine plastic (Delrin, UHMW, PEEK)
  for qty under about 100 [M12].
- **Extrude then machine** when a constant section runs the part's length (rails, heat sinks, side plates);
  custom Al extrusion dies are cheap ($1-3k est) and pay back fast at 2,000 units.
- **Print** (SLS, MJF, LPBF) for low qty complex shapes or where internal channels matter; then ream bores.
- **Sheet or plate + bend** beats a machined bracket when walls are uniform: see sheet-plate-tube notes.

## 5. FRC limited-shop version
Ask what the team can actually run this week, then pick in this order [F1][F2][F14][F34]:
1. **Buy COTS first**: hex shaft, spacers, standoffs, tube with hole pattern, versa/max blocks, bearing blocks.
   Design the part around 0.5 pitch hole grids and #10 hardware (0.196 tight / 0.201 free).
2. **Router plate** (if the team has one): profiles in 0.090, 0.125, 0.1875, 0.25 Al; bearing bores cut for a
   1.1235 reamer pass; webs >= 1 t; corners 0.0625+.
3. **Outsource plate** to a laser/waterjet service when no router: same rules, 1-2 week lead.
4. **Manual lathe**: spacers, shaft ends, retaining-ring grooves (cut with a grooving tool to table width),
   bushings. Keep turned parts simple: one chucking where you can.
5. **Manual mill**: squaring blocks, slotting tube, cleaning bearing bores, hex broach pockets. Avoid parts that
   need contoured profiles.
6. **Drill press**: holes in tube and angle against a fence or with a printed template; keep hole-position needs
   at +/-0.010 or use a punched-grid tube.
Avoid in limited shops: tolerances under +/-0.002 without a reamer or gauge, tapped holes under #6, blind tapped
holes deeper than 1.5 d, and anything needing two precise setups.

## 6. Industry polish picks
These habits make parts read as designed products, not only FRC parts:
- **Housings**: design for die cast or 3+2 machining with one primary datum face, consistent 0.060/0.125 inside
  radii, and load-path pocketing (ribs follow the bolt-to-bearing lines) [M1][M5].
- **Shafts and pins**: turned on a lathe or Swiss with DIN 509 undercuts at bearing shoulders, 45 deg x 0.015
  chamfers, ground or Ra 16-32 bearing seats [T25][T28].
- **Bearing seats**: N7/M7 bores for outer-ring-rotating idlers, k5/j5 shafts for inner-rotating; mask before
  anodize [G7][G8][G27].
- **Hole patterns**: position callouts from the floating/fixed formula; projected zone on locating taps; diamond
  pin on the second dowel [G4][G18][G30].
- **Visible faces**: bead blast + clear or black anodize, consistent edge breaks (0.010-0.020), no tool-mark
  floors on outer faces (finish pass or 3+2 surfacing) [M30][M31].
