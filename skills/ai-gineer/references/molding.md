# Injection molded parts

Read this before you shape a part with `process="inj_mold"` (or `printed_mold` for short runs off a printed tool).
The checks are `dfm.pull_issues(part, proc)`, which `dfm_issues` runs for every molded, cast, forged or sintered part.
Numbers live in `dfm.PULL`, `dfm.MOLD` and `dfm.MOLD_RESIN`; tune them there.

Sourced rules (with tags) are in `knowledge/cast-mold-form/rules.md`; this page is the short version. Where the two
differ, the knowledge file wins. Known gaps (unknown, ask the resin maker or a quote): allowable snap-fit strain for
POM, PA and PP; tool costs for MIM, powder metal and forging.

## When molding is the right call
- Quantity: a steel or aluminum tool pays back from hundreds to thousands of parts. For one robot, print it (SLS PA12,
  FDM) or machine it, but you can still shape it like a molded part so the design scales (for example 2,000 units a year).
- Shapes: thin-walled housings, covers, fans, clips, gears under light load, cable strain reliefs, knobs, triggers.
- Not for: bearing seats that carry real load without an insert, parts that need +/-0.001, parts thicker than about
  0.15 in everywhere (they sink and take forever to cool).

## Resin and wall
| Code | Resin | Wall range (in, est) | Use |
|---|---|---|---|
| ABS | ABS | 0.045 to 0.140 | covers, cases, low cost |
| PCABS | PC/ABS | 0.040 to 0.140 | tough housings (power tools, enclosures) |
| PC | polycarbonate | 0.040 to 0.150 | clear parts, impact |
| PA66 | nylon 66, 30% glass | 0.030 to 0.115 | gears, fans, brackets, motor end caps; dries and swells with water |
| POM | acetal | 0.030 to 0.120 | gears, cams, snap parts, low friction |
| PP | polypropylene | 0.025 to 0.150 | living hinges, lids |
| PBT | PBT, 30% glass | 0.030 to 0.125 | connectors, switch bodies |

- One nominal wall for the whole part. Keep neighbouring walls within about 25% of each other; where a change is
  needed, taper it over 3x the wall length. The gate flags flat spots thicker than 1.5x the nominal (sink and voids).
- Thick features are cored out: a solid boss becomes a ring with ribs, a thick rim becomes a U section.

## Draft
- Outside walls 1 deg minimum, 1.5 to 2 rec. Inside walls and cores 1 deg minimum, 1.5 to 2 rec (the part shrinks
  onto the core). Textured faces add about 1 to 1.5 deg per 0.001 in of texture depth.
- Under 0.5 deg fails unless a slide or lifter forms that wall (declare it in `pull=`, main draw first).
- Pins and holes: 0.25 to 0.5 deg; bosses 0.5 to 1 deg outside.

## Corners
- Inside radius at least half the wall; outside radius = inside radius + wall, so the wall stays even around the
  corner. Sharp inside corners raise stress about 3x at the root and stop flow.

## Ribs, bosses, gussets
- Rib thickness 0.5 to 0.6x the wall where it meets the wall (more sinks the far face), height up to 3x the wall,
  0.5 deg draft a side, spacing at least 2x the wall, root radius 0.25 to 0.5x the wall.
- Boss OD about 2x the hole; boss wall no more than 0.6x the nominal wall; tie tall bosses to the nearest wall with
  ribs or gussets instead of standing them alone. Screw bosses for thread-forming screws follow the screw maker's
  hole table; heat-set inserts need the insert maker's hole and a boss wall 0.5x the insert OD or more.
- Large flats (over about 16 sq in) warp: ribs, a slight crown, or texture.

## Undercuts and how to avoid them
- Every face must be seen from one mold half along the pull. Side holes, clips and grooves need a slide or lifter
  (each costs a lot and adds a witness line), so first try: a pass-through core (a window in the floor so the hook
  is formed from below), moving the feature to the parting line, or splitting the part.
- Snap fits: cantilever hooks formed by a pass-through core; strain at the root under the resin's limit (about 2%
  for PC, 5% for nylon, est); root radius 0.5x the beam thickness.

## Gates, knit lines, ejection
- Gate into the thickest section, away from cosmetic faces and load-bearing ribs. Knit lines form where flow fronts
  meet (around holes): keep them off hooks and high-stress spots.
- Leave flat land for ejector pins on the core side (about 0.12 dia or more) and say where cosmetic faces are.

## Tolerances
- Commercial about +/-0.003 to 0.005 on small dimensions plus about 0.002 per inch; fine +/-0.001 to 0.002 costs
  tool rework. Fits and bearing seats in plastic get an insert, or are machined, or the bearing floats in a loose fit
  with a retainer.

## What the jackhammer reference shows (public industrial STEP, 289 solids)
Measured from the model (est, from the solid): the handle housing (largest clamshell) has walls about 0.08 to 0.12,
ribs reading about 0.6 of the wall, 1 to 2 deg draft along its pull, and outside edges rounded R0.012 to 0.04.
The cooling fan has a 0.09 even wall with 1 deg draft on every blade. The brush holder cage uses R0.031 and R0.079
fillets throughout. Not every part in that model carries draft: the motor cover and end cap read as no draft on
most side walls, so take shapes and wall sizes from it, not draft numbers.

Patterns worth copying:
- Clamshell housings split on a plane through the motor axis, with screw bosses tied to the outer wall by ribs.
- Cooling built into the part: fan blades molded on, vent slots in the end cap lined up with the fan.
- Motor and gear housings carry the bearings in the housing itself; no extra brackets.
- Covers that close a cast gear case are molded; the load path (crank, gears, barrel) is metal.
