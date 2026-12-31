# DFM and GD&T: what Claude checks and why

Sources, restated in our own words:
- [DFM] "Design for Manufacturability Pillar" guide: CNC machining, tolerances, GD&T, inspection.
- [HCL] HCL "Definitive Guide to DFM Success: Sheet Metal Design Guidelines".
- [NASA x.y] NASA Robotics Alliance Project Robotics Design Guide v1.01, section x.y (written for FRC teams).
- (gen) general process knowledge, not from these guides.
Numbers live in `lib/aigineer/dfm.py` (DFM dict) and `standards.py` (PROCESS, FITS). Change them there, never per
part. When the team's shop gives its own limits, they replace these.

## The idea in one paragraph
Most of a part's cost and lead time is fixed when it is designed. A part is manufacturable when every feature can
be made with standard tools, in as few setups as possible, to the loosest tolerance that still does the job, and
can be measured simply. So every feature has to answer three questions: what tool makes it, from which direction,
and how will someone check it?

## Machined parts (cnc_mill, router, cnc_lathe)
- **Inside corners always have a radius.** An end mill is round, so a pocket corner along the cutter axis can't be
  sharp. Minimum 0.005 (tiny tool, slow, special order); use 0.030 or more (standard tools); 0.060 in deep
  pockets so a stiffer tool can reach. Use one radius size across a part where you can: each size is a tool change.
  (Gate: sharp inside corner = fail; under 0.005 = fail; under 0.030 = review.)
- **A wall that meets a slope needs the cutter's whole radius.** A bull nose leaves its small corner radius only where the floor is about
  square to the tool. On a steep floor (a dome, a ramp, a drafted wall seen from the end) it leaves close to its full radius, so a small
  fillet there needs a tiny ball, and that ball has to reach the bottom. Draw the web a stiff cutter leaves, make the pocket shallower, or
  give the tool a direction that sees the corner square. (Gate, `toolfit.py`: the biggest tool that gets to within 0.005 of the drawn corner
  against how deep it sits: over 5x its radius = fail, over 3x = review. Each corner is judged from the best direction in `tool_axes=`.)
- **List every direction a tool comes from** (`tool_axes=`). A flat floor cut from the side may meet its wall in a sharp corner: that is what
  an end mill leaves. The gate lets it off only when that side is listed and nothing stands in the tool's way.
- **Outside edges get a small break.** Knife edges chip in handling. Add 0.005 to 0.015 outside fillets or
  chamfers; shops add them anyway, so model them. (Gate: knife edges under 25 deg fail.)
- **Walls**: 0.020 is the floor in machining, 0.080 is comfortable; thin walls chatter and move. (Gate: process
  minimum in quality.MIN_WALL.)
- **Pockets**: keep depth to about 4x the tool diameter (standards PROCESS cnc_mill note); deep, narrow pockets
  and enclosed cavities need long tools or can't be reached at all.
- **Tool access and setups.** Put features on the part's main faces, aligned to X, Y or Z. Every new direction is
  another setup; compound angles and undercuts need 5-axis. Group angled features on one face, turn undercuts into
  through features, or split the part. (Gate: features on 2 or more off-axis directions = review.)
- **Curves**: use constant radii and plain arcs. Ornamental or varying-radius curves cost programming time and add
  nothing. Keep complex freeform shapes for printed or cast parts.
- **Holes and threads**: drilled depth over about 6x diameter needs peck drilling, over 12x a special drill (gate:
  review / fail). Leave thread lead-in: blind tapped holes need drill depth past the last full thread (bottoming tap
  1 to 1.5 threads, plug tap 3 to 5). Keep tapped holes away from thin walls so they don't break through into a
  pocket. Leave room for the driver and the screw head.

## Plates: waterjet, router, laser [NASA 2.1, 2.2, 3.7]
- Router/mill inside corners at least half the end mill diameter (1/4 end mill: R 1/8 or a little more). Waterjet
  can reach about R 0.015; use R 1/8 on most pockets, R 1/16 on small ones.
- Waterjet holes taper and come out undersize (more in thick plate); laser cuts on the line so holes come out
  oversize. Never cut a bearing or dowel hole to nominal: cut it under and ream it, and drill bolt holes to size.
  Note it on the part (`gdt=`: "B: 1.1250 bore, waterjet 0.020 under, ream to ...").
- Design to the measured stock thickness, not the nominal (1/8 polycarbonate is usually 0.118).
- Slots and tabs: slot +0.005 and/or tab -0.005 in both directions; cut a test piece.
- Pocket last. Prefer thinner unpocketed stock (or thin stock with a flange) to thick pocketed plate. Use
  triangular webs, tie bearing bores and bolt holes together with struts, and leave a ring of material round every
  bore, hole and the outer edge (plates over 3/16 most of all).
- Smallest hole and hole-to-edge depend on the process: laser 0.3 t, waterjet 0.065 absolute, plasma 1 t,
  router the bit, punch 0.75 t in aluminum (the old "hole >= t" is a punch rule). Edges 2x thickness from an edge
  or cutout is the safe default. Full tables: knowledge/sheet-plate-tube/ (gate: `sheet.sheet_issues`).

## Sheet metal (bent) [HCL, NASA 3.4]
- 5052 for bends (6061 cracks unless the radius is large). Inside bend radius at least 1x thickness, rounded to a
  standard die; K-factor 0.44 for 5052.
- Flange length at least 4x thickness; a C-channel's legs no longer than its base (or it hits the die).
- Holes: diameter at least 1x thickness, 2x thickness from a part edge and from the start of a bend; formed holes
  and lances 3x thickness plus the bend radius from a bend; burred (extruded) holes 4x thickness from bends, edges
  and each other.
- Bend reliefs: depth at least the bend radius, width at least the thickness. Notches at least 1.5x thickness wide,
  no deeper than 5x, corner radius 0.5x, and 3x thickness plus bend radius from a bend. Tabs wider than 2x thickness.
- Hems: open hem radius at least 0.5x thickness with a 4x return flange; avoid closed hems on aluminum. No knife
  edges. The flat pattern must not overlap itself, and should fit the shop's standard sheet sizes.

## Fasteners and threads [NASA 2.3]
- Few fastener sizes on one product. The size is a project constraint, not a plugin default.
- At least 4 threads engaged (#10-32: 1/8 deep minimum); don't tap material under 1/16. Thin parts under load get
  a through bolt and nut, a PEM nut, or a locking Heli-Coil in soft aluminum or plastic.
- Blind tapped holes: drill past the last full thread (bottoming tap 1 to 1.5 threads, plug tap 3 to 5) [DFM].
- Every bolt is retained: blue 242 for #8 and smaller, red 262 for #10 and up; never Loctite on nylon lock nuts;
  242/262 crack polycarbonate (use 425 there).
- Countersinks 82 deg for inch flat heads, 90 deg for metric. Set screws hold axial position only, never torque.
- Printed parts: heat-set inserts (vendor hole size), not tapped threads.

## Bearings, shafts, gears, belts [NASA 4.3 to 4.7, 5.1.5]
- Every bearing is retained: press fit, a screw head or washer over the race, or a shaft shoulder / ring.
  Loctite 648 can hold a bearing in a bore. A slewing bearing carries the weight above it as thrust: use a
  four-point (X), angular contact or tapered bearing for combined load.
- At most 2 bearings per shaft. Shoulder the hex down to round (ThunderHex) at the bearing so it stops axially;
  retaining-ring grooves (McMaster sizes) just outside the outer part and the inner bearing; add 0.01 to each shaft
  section for stack tolerance. 1/2 ThunderHex fits a 13.75 mm bearing bore; 3/8 a 10.25 mm one.
- Meshing gears share DP and pressure angle; C = (N1 + N2) / (2 DP). About +0.003 on centre distance at 20 DP
  for efficiency where slop is fine, nominal where precise control matters. The project SPEC sets the extra (`gears.mesh_extra`).
- Belts: lay out tangent to the pitch circles at a stock length. Shortening the centre distance only for fast,
  low-torque runs; never on drivetrains, arms or elevators.
- Rack and pinion: the rack runs on its own linear guide; the pinion only drives it.

## Die cast parts (die_cast) [DC-G], [CWM], [Hotean]
Sources: [DC-G] "Guidelines for die casting design" (19 rules, alloy tables); [CWM] Chicago White Metal die casting
design and specification guide 2017 (NADCA tolerances); [Hotean] Hotean die-casting design and manufacturing guide.
The gate runs `dfm.cast_issues` on every die_cast part; numbers live in `dfm.CAST` and `dfm.CAST_ALLOY`.

- **Pick the alloy first** [DC-G]: Al 380 (best value), 360 (corrosion), 383/384 (thin, better fill); AZ91D Mg
  (lightest, 0.065 lb/cu in, machines well, needs a coating: chromate or anodise); Zamak 3 / ZA-8 zinc (thinnest walls,
  best tolerance, longest die life, 3.7x Mg's weight). Material codes AL, MG, ZN.
- **Walls** (gate): even thickness, changes no more than about 30% and tapered at 15 deg or less, never a step
  [Hotean]. Least wall, small / large casting [DC-G]: Al 0.040 / 0.080, Mg 0.040 / 0.100, Zn 0.015 / 0.035
  (under the small value fails; under the large value on a part 6 in or longer is review). Good range [Hotean]: Al
  0.10 to 0.16, Mg and Zn 0.06 to 0.12. Thicker than Al 0.236, Mg 0.138, Zn 0.157 is review: thick spots shrink and
  hold porosity, so core them out or split them into thin walls and ribs. Flow length up to about 100x the wall.
- **Draft** (gate): outside walls 1 deg least (1.5 to 2 rec), inside walls and cores 2 deg least (3 to 5 rec), plus
  1 deg for pockets over 2 in deep, 0.5 to 1 more for texture [Hotean]. NADCA precision allows 0.75 deg on a 5 in
  inside wall, half that outside, more on short walls [CWM]. Under 0.5 deg fails; under the minimums is review.
  Give the part `pull=((0,0,1), (1,0,0))`: main draw first, then each slide.
- **Undercuts** (gate): every face must pull straight off one die half or a declared slide. Each slide costs 50 to
  100% more die and 20 to 30% more cycle time [Hotean]; a stepped parting line +15 to 25%, a 3D one +40 to 60%.
- **Fillets** (gate): every inside corner R 0.020 least (fail), 0.06 to 0.12 rec (about a third of the pocket depth),
  rib and boss roots R 0.3x their thickness or more; outside edges R 0.012 least, 0.02 to 0.06 rec. Sharp inside
  corners tear hot, crack and fill badly [DC-G 10, Hotean].
- **Ribs** [Hotean]: 50 to 70% of the wall thick, up to 3x the wall tall, spaced 3 to 5x the wall, balanced on both
  sides, cross-hatched on big faces. A flat face over about 4 x 4 in with no ribs warps (gate: review); a slight
  crown beats a big flat [DC-G 4].
- **Bosses** [Hotean]: wall around the hole (D-d)/2 about 0.06 to 0.10, or hollow; threads go in bosses, never in
  thin walls; boss thickness 60 to 70% of the main wall so it doesn't become a hot spot.
- **Holes and cores** [DC-G, Hotean]: smallest cored hole Al and Mg 0.080, Zn 0.050; cast through holes 0.20 and up,
  blind 0.24 and up and no deeper than 2x dia; smaller ones are drilled after (cast a dimple). Slots no deeper than
  4x their width. Cores must pull straight out and need 2 to 3 deg draft (gate: straight round walls along the pull
  are review on a machined casting, fail on an as-cast one). Tap after casting for M3 to M12 sizes (cheapest).
- **Parting line and ejector pins** [CWM, Hotean]: put the parting line on a flat or single-curve edge that isn't
  cosmetic and has the smallest projected area; ejector pins push on the die half with the most shrink grip, on
  hidden flat faces or bosses. Flash stays on the parting line (0.015 after trim) and is not part of the print
  tolerance unless the drawing says so [CWM table 4]. Show the parting line on the drawing.
- **Tolerances as cast** [CWM, Hotean]: NADCA standard +/-0.010 for the first inch plus +/-0.001 per added inch;
  precision +/-0.002 +0.001/in costs more and only goes on agreed features. Add +0.0035 to +0.0075 across the
  parting line and +0.006 to +0.019 for features made by a slide. Flatness 0.008 (+0.003/in). Hotean default
  +/-0.008 to 2 in, +/-0.012 to 4 in, +/-0.016 to 8 in. As-cast holes hold about +/-0.006; position about
  dia 0.006 at MMC; flatness about 0.004 per 4 in; concentricity about 0.008 TIR. (Gate: a callout tighter than
  +/-0.008 on a die_cast part without the word "machined" is review.)
- **Fits** [Hotean]: cast-only features use clearance fits (H9/d9, H8/e8, at least 0.004 to 0.006 clearance at worst
  stack). Bearing seats, press fits and sealing faces are machined (H7 after boring) or take a pressed insert.
- **Machining stock** [Hotean, CWM]: faces 0.03 to 0.05, bores 0.03 per side (cast 0.06 under), tapped holes cast
  at the tap drill; never 0.08 or more (wastes the dense skin and adds 60% machining). Locate the machining from
  datums in the same die half as the machined feature [CWM]. Keep machining to the few fits and faces that need it.
- **Finish and coating** [Hotean]: say whether a size is before or after coating ("dia 0.3937 +/-0.002 AFTER
  type II anodise"); powder coat adds about 0.002 to 0.005, mask threads and datum faces.
- **Porosity** [CWM]: zero porosity isn't possible; keep thick spots out of machined and sealing areas, and say on
  the drawing where porosity can't be (X-ray those zones).
- **Cost** [DC-G 16 to 18, Hotean]: loosen every dimension that isn't a fit, a mating face, a hole pattern or a gage
  surface; one hydraulic manifold halved its price by relaxing 39 of 47 tight dims.

## Other cast and molded parts (molded, sand_cast, investment_cast) (gen)
- Same ideas: draft on every wall along the pull (0.5 deg least, 1 to 2 typical; gate: fail without), even walls,
  fillets, ribs instead of mass, no undercuts without a slide, machine only fits and datum faces.

## Printed parts (lpbf_ti, sls_pa12, fdm) (gen)
- Respect minimum wall and hole sizes in PROCESS; leave machining stock (+0.010) on LPBF fits; loose fit plus a
  retainer on bearing seats in SLS / FDM; avoid unsupported overhangs and trapped powder.

## Tolerances: as loose as the job allows
| Machined tolerance | Effect |
|---|---|
| +/-0.005 | standard, baseline cost |
| +/-0.002 | +25 to 50% cost, more lead time |
| +/-0.0005 | special equipment: about 2 to 3x |
| +/-0.0002 | temperature control, stress relief: 5x or more |

- A tolerance tighter than the process can hold means scrapped parts (a waterjet that holds 0.005 asked for 0.004
  needs about 30% extra parts).
- The gauge must be about 10x finer than the tolerance it checks.
- Tight tolerances go only where a function needs them (bearing seats, mesh centres, dowels, sealing faces), and
  each one says why on the drawing. (Gate: any callout under +/-0.001 without "why:" = review.)

## GD&T in short (what Claude puts on each part)
- **Datums**: pick the faces and bores the part is located by in the assembly (mounting face = A, main bore or
  pin = B, a second hole or flat for rotation = C). Measure and fixture from the same datums.
- **Fits** for bearings, pins and shafts: limits from `standards.FITS` via `fit_callout(...)` (est bands: confirm
  with the bearing maker).
- **Hole patterns by position** (`position_callout`, e.g. "4x #10-32 position dia 0.005 |A|B|"): simpler for the
  shop and tighter where it counts than chained XY dimensions.
- **Form controls** (flatness, roundness, runout) only where the function needs them, like a bearing shoulder or a
  gear's runout to its bore. **Profile tolerances** need full-surface scans and take hours to inspect: avoid them
  unless the shape itself is the function.
- State that the model is the master for untoleranced shape, and give a general tolerance note.
- Every made part that locates another part gets `gdt=` callouts. Export writes them to DRAWINGS.md for the team to
  put on drawings. (Gate: missing on a locating part = review.)

## How Claude uses this
1. Choose the process first, and draw each feature with that process's tool in mind (milled: cutter axis and
   radius; cast: draw direction; printed: walls and stock).
2. The gate (dfm.py, run on every part at export) catches what slipped through.
3. Datums and fits are written as the part is made, not afterwards.
