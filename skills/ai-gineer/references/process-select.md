# Pick the process for each part, then shape the part for it

Do this for every made part before you draw it (SKILL.md step 3). Write the answer on the part as
`route="<process> <material>, <why it suits the quantity and the shop>"` and build the shape for that route (`process=`).
The gate lists a made part with no route for review.

## 1. Say what the part needs
Load path and loads (SPEC LOADS), fits and bearing seats, size, wall or plate thickness, how many (SPEC QUANTITY: one,
ten, 2,000 a year), weight target, finish (seen by users or hidden), heat, wear, cost, and lead time.

## 2. Pick the route it will be made by
One answer: the process that suits this quantity in the shop, or at the vendor, that will make it. Use the intake's shop
list. Compare a second route only when
- the person asks for one,
- the choice is open: the shop isn't settled, the quantity sits near a crossover, or the first pick misses a want,
- the first ones are made differently from the later ones. Then write both (`route="sls PA12 for the first ten; inj_mold PA66
  after"`), and say in the note what the later part looks like if its shape differs, so the design can move to it.
If the shop has its own standard, a drilling grid or its own prices, pick its fabrication profile (`profiles.md`).

## 3. Quick chooser (est; the sourced picker is `knowledge/additive-and-selection/selection.md`, with each area's
`selection.md` behind it: use those for cost by quantity, crossover quantities and lead times)
| Need | At volume, or from a vendor | A few, in a small shop | Read |
|---|---|---|---|
| Flat profile, 0.06 to 0.5 in, pockets | laser / waterjet / punch | router, waterjet service | dfm.md (plates) |
| Bent bracket or enclosure from sheet | sheet metal (laser + brake) | cut and bent by an online sheet vendor, hand brake | dfm.md (sheet) |
| Prismatic block with bores and faces | CNC mill (3 axis first) | manual or small CNC mill | dfm.md (milled) |
| Round part: shaft, hub, spacer, standoff | CNC lathe / Swiss | lathe, or a bought spacer | dfm.md |
| Thin-walled metal housing at volume | die cast (AL, MG, ZN) + machined fits | machined from plate or printed PA12 | dfm.md (die cast) |
| Metal housing, 10 to 1,000 a year | sand, printed sand or permanent mold + machining | machined or LPBF | knowledge/cast-mold-form/ |
| Small complex steel part at volume | MIM or powder metal | wire EDM, machined | knowledge/cast-mold-form/ |
| Plastic part, 10 to 200 copies | printed mold or urethane cast | SLS / FDM | knowledge/cast-mold-form/ |
| Plastic housing, cover, fan, clip at volume | injection mold | SLS PA12 or FDM, shaped for molding | molding.md |
| Low-volume complex metal | investment cast, LPBF | LPBF service or machined | dfm.md |
| Gear | hobbed / molded (light load) | bought stock gear, or wire EDM / waterjet + ream | standards.md |
| Tube frame | extrusion + CNC, tube laser, weldment | bought box tube, drilled from a pattern | knowledge/sheet-plate-tube/ |

## 4. Shape it for the process, then run its checks
- Role first (`references/decisions.md`). A barrier is not a casting because the structure beside it is. Closeouts are sheet, a molding, or a thin ribbed shell. Structure is the load path, shelled, not the bounding box.
- Milled: features on the main axes, inside radii a standard tool cuts, no deep narrow pockets.
- Plate / sheet: thickness rules for holes, edges and bends; R0.125 inside pockets on a router.
- Die cast / molded: even walls, draft along the pull, fillets, ribs instead of mass, no undercuts without a slide.
- Printed: walls and holes for the printer, loose fits plus retainers on bearings.
The gate runs the checks for `process=` (`dfm.dfm_issues`). Each process's rules live in the file the table names,
and in `references/knowledge/` (`references/knowledge/INDEX.md` lists which checks are automated). Give the part
`volume=` (units a year) so the gate can say when a process is outside its economic band.
