# Design and manufacturing knowledge (load on demand)

Read only the file the part needs, never all of them. Each area has `rules.md` (the rules, with source tags),
`checks.md` (the check specs the gate follows), `selection.md` (when to pick it, for a small shop and at volume; where a table says FRC shop, read a small shop with a
router, a drill press and printers) and
`sources.md` (the public pages behind the tags). Numbers marked (est) or (gen) are estimates: keep them marked.

The order of work for every part, before any of these files, is `references/decisions.md`: question the
requirement, delete, then size. An answer the user already has in Drive, Slack, or the repo is found
before it is asked (`references/investigate.md`). A principle that is not in this index is looked up,
not invented. These files say how to make the part that survived.

| Area | Folder | Status (Dec 17) | Gate code |
|---|---|---|---|
| Process pick across all processes: load, shape, quantity, cost, lead time, tolerance, finish, shop | additive-and-selection/selection.md | merged: the core of the per-part pick (../process-select.md) | `printed.volume_issues` |
| Additive: FDM, CF, SLA, SLS, MJF, LPBF, binder jet, metal FFF, continuous fiber | additive-and-selection/ | merged | `printed.printed_issues` (`PRINT`) |
| Casting, molding, forming: injection and printed molds, urethane, sand, printed sand, investment, permanent mold, MIM, forging, powder metal, extrusion | cast-mold-form/ | merged | `dfm.pull_issues` (`PULL`, `MOLD`, `MOLD_RESIN`, `PERM_DRAFT`); die cast stays `dfm.cast_issues` |
| Machining: mill, 3+2, lathe, mill-turn, Swiss, manual mill and lathe, drill press, holes, threads, fits, GD&T | machining/ | merged | `dfm.machining_issues` (`MACH`, `TOOL_R`), `dfm.gdt_issues`, `standards.FIT_BANDS` |
| Design and elements: industrial design, bearings, fasteners, gears, belts, chain, keys, seals, springs, service access, robot-shop stock parts | design-and-elements/ | merged | `dfm.element_issues`; fit bands in `standards.FIT_BANDS` |
| Sheet, plate and tube: fiber and CO2 laser, waterjet, plasma, router, punch, brake, tube, welds, hardware, finish | sheet-plate-tube/ | merged | `sheet.sheet_issues` and `sheetflat.flat_issues` (unfolds bent parts; `PLATE_CUT`, `SHEET_VENDOR`, `BEND_ALLOY`; tables `LASER_TOL`, `SLOT_TAB_CLEAR`, `RELIEF`, `WELD`, `FINISH`) |

## Checks the gate runs now
- Role and mass (Dec 20, `quality.role_issues`, `parts.py`): a made part with no `role=` is a review, and a fail on a heavy-metal process. A closeout in heavy metal with no `why=` fails. A structure with no `sf=` and no `governor` in the note is a review. A shell process filling more than about 45% of its bounding box is a review. A structure with safety factor above 4 is a review. A barrier function traced only to heavy metal fails. A redesigned part heavier than about 130% of the reference is a review; lighter with no `sf=` is a review, not a reason to put the mass back.
- Form (Dec 20, `quality.form_issues`, `references/form.md`): a made part that is not a gear or pulley fails when long exterior edges are still the raw 90-degree meeting of two flats. More than three fillet radii, or two within 30%, is a review. ID-02 through ID-12 besides that stay spec-only.
- Pulled parts: draft by process (by draw depth for permanent mold, by alloy for forging), undercuts and side holes,
  pressability for powder metal, walls by resin or alloy, thick spots, inside radii, tolerance vs as-made band,
  MIM size and weight, printed-mold resins, snaps in resins with no public strain.
- Machining: corner radius vs pocket depth (depth/3 review, depth/5 fail), radius equal to a stock tool, more than
  3 inside radii, lathe inside corners under the 1/64 insert nose; tolerances now default to +/-0.005 with premium
  values kept as `tol_premium`.
- GD&T and fits: concentricity and symmetry (removed in Y14.5-2018), orientation or runout with no datum, fits on
  coated parts with no mask, fits on plate-cut bores with no ream or bore step, bearing bore band vs `load=`
  (outer ring turning: press band `housing_rotating`), fit bands by size from `standards.fit_band`.
- Printed: build direction and support area (`build=`), walls (printability floor fails, structural least reviews),
  small holes and pins, sideways holes, closed cavities, build volume, tolerance vs printed band.
- Elements: set-screw-only torque path, split lock washers, missing finish, washers on magnesium, spur gear undercut
  (review under 17 teeth unless the note says shift or undercut ok).
- Sheet, plate and tube (by process: laser, laser_co2, waterjet, plasma, router, punch, sheet_metal, tube_laser):
  smallest clean hole by thickness and absolute floor (the old "hole >= t" now applies to punch only), hole to edge
  (fail under the process minimum, review under 2 t), router inside radius from the bit (`bit 0.xxx` in the note,
  default 1/8), thickness past what the process cuts, PC or PVC on a laser, aluminum on plasma, bent 6061-T6 under
  R 6 t, 6061 or 7075 sent to SendCutSend for bending, 7075 bends, SendCutSend bend radius and thickness by
  `vendor=`. With the `grid_tube` profile in force: box tube holes on the 0.5 grid and #10 or #8 sizes (`../profiles.md`).
- Process vs volume: `volume=` (units a year) outside a process's economic band.

## Spec only for now (Claude applies these from checks.md while designing; not automated yet)
Pocket depth / width, wall height / thickness, hole and thread rules (HOLE-02 to 12), turned-part rules (TURN-01,
02, 04 to 15), stock-size picks, fastener position formulas (GDT-06), assembly stacks and end play, industrial
design rules ID-02 to ID-12 and ID-14/15, bearing BR-01/04/05/06/07, fastener FA-01 to 12 and 14, power
transmission PT-02 to 14 and 16 to 18, assembly FC-01 to 13, printed P4, P8, P10 to P15, P17 to P19,
sheet and tube: bridges between cuts, laser fit hole tolerance (`LASER_TOL`), tab-and-slot clearance, bend relief and
hole-to-bend keepout, minimum flange, PEM and rivet holes and edges, tube pocket limits, weld heat zone and welded
6061 strength, finish growth per side (`standards.FINISH_GROWTH`), tube laser and weldment parts.

## Decisions and gaps
- Unknown (no public number; don't invent one): allowable snap-fit strain for POM, PA and PP; tool cost for MIM,
  powder metal and forging.
- Thread engagement in aluminum: published tables say about 2 x d; 1.5 x d is common shop practice in 7075. The project picks one.
- Motor hole patterns (Kraken hole count, NEO bolt circle): read them from the vendor STEP, never from a table.
- Heat-set insert hole sizes vary by vendor: name the vendor and PN on the part.
- Spur gear undercut is a review, not a fail: the research says 17 teeth at 20 deg; FRC pinions of 12 to 16 teeth
  run with some undercut, so the gate asks for a note instead of blocking.
- Extrusion and impact extrusion: rules only, no geometry checks yet.
- Sheet values to verify before relying on them: PEM hole and edge numbers (catalog rows read garbled), SendCutSend
  bend rows (pages partly cut off), welded 6061 yield (about 15 ksi, unconfirmed; 24 ksi tensile is confirmed),
  tube pocket limits (no vendor publishes them; our default from forum FEA), waterjet kerf (0.020 to 0.062 by source).
