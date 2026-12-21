# Machining check specs (for the ai-gineer gate)

Each check: what to measure on the part, the threshold, the result (FAIL, REVIEW, PASS), which processes it applies
to, the source tag (sources.md), and whether lib/aigineer/dfm.py already does it. Process keys follow the plugin's
PROCESS table; new keys proposed here are marked NEW-KEY. Thresholds in inches.

Proposed process keys to add to standards.PROCESS (NEW-KEY): `cnc_mill_3p2` (indexed 5-axis), `mill_turn` (lathe with
live tools), `swiss`, `manual_mill`, `manual_lathe`, `drill_press` (COTS tube or plate plus drilled holes).
Suggested PROCESS values: cnc_lathe inside_r 0.016 (insert nose 1/64, was 0.005) [T26]; manual_mill tol 0.005,
inside_r 0.125; manual_lathe tol 0.002, inside_r 0.016; drill_press tol 0.010 (hole position, punched layout).
Add a `tol_default` beside `tol`: cnc_mill and cnc_lathe 0.005 default, 0.002/0.001 premium [M2][T7][G14].

## A. Milled geometry (cnc_mill, cnc_mill_3p2, cnc_mill_5ax, router, manual_mill)

| ID | Measure | Threshold and result | Source | In plugin? |
|---|---|---|---|---|
| MILL-01 | Concave edge between two planar faces along a tool axis | any: FAIL (sharp inside corner) | [M3] | yes (sharp_inside_corners) |
| MILL-02 | Inside vertical corner radius r | r < 0.005 FAIL; r < 0.030 REVIEW (router: r < bit radius 0.0625 FAIL) | [M2][M8] | yes (small_inside_radii); router value NEW |
| MILL-03 | r vs depth d of the pocket wall it bounds (cylindrical face height along the tool axis) | r < d/5 FAIL; r < d/3 REVIEW | [M1][M3][F10] | NEW |
| MILL-04 | Corner radius equals a stock tool radius exactly (1/16, 3/32, 1/8, 3/16 ...) | r == tool radius: REVIEW "make r 8-30% over the tool radius" | [M1][M6] | NEW |
| MILL-05 | Number of distinct inside radii on the part | > 3: REVIEW (each is a tool change) | [M4] (est threshold) | NEW |
| MILL-06 | Pocket depth / narrowest pocket width | > 4: REVIEW; > 6: FAIL unless `long_reach` declared | [M1][M4][M11] | NEW |
| MILL-07 | Pocket depth / (2 x corner radius) (= depth / tool dia) | > 4: REVIEW; > 6: FAIL | [M5][M7][M1] | partly (note only) NEW |
| MILL-08 | Floor fillet radius vs wall corner radius | floor r >= wall r: REVIEW ("floor r under wall r: 0, 0.020 or 0.040") | [M1][M5] | NEW |
| MILL-09 | Wall thickness t (wall_probe) | metal t < 0.020 FAIL, < 0.031 REVIEW; plastic < 0.039 FAIL, < 0.059 REVIEW | [M1][M4][M12] | yes (quality.MIN_WALL; add plastic split) |
| MILL-10 | Wall height h / thickness t | > 10 REVIEW; > 25 FAIL (8 for SendCutSend machining) | [M24][F10] | NEW |
| MILL-11 | Boss or pin height / width | > 4 REVIEW | [M4] | NEW |
| MILL-12 | Slot depth / slot width | > 6 REVIEW | [M11] | NEW |
| MILL-13 | Undercut faces (normal facing away from every declared tool axis) | any: REVIEW "T-slot/dovetail/lollipop: standard widths, 45/60 deg, +15-45 min program" | [M1][M7][M14] | NEW (reuse cast undercut probe) |
| MILL-14 | Distinct tool directions (face normals + hole axes) | >= 2 off-axis: REVIEW (have); > 4 directions total on 3-axis: REVIEW "use cnc_mill_3p2 or split" | [M1][M7][M15] | partly (angled_features) |
| MILL-15 | Part bounding box vs process envelope | 3-axis Al > 22 x 14 x 3.75, 5-axis Al > 10 x 7 x 3.75, steel/Ti 5-axis > 10 x 7 x 1.75: REVIEW (outsource limits) | [M2] | NEW |
| MILL-16 | Part bounding box + 0.125 per side vs standard bar/plate sizes (rules.md 5) | no stock fits: REVIEW; report the stock picked in the BOM | [M4][M5][T37][T43] | NEW |
| MILL-17 | Engraved text stroke width x depth | < 0.018 x 0.012 (plastic, Al) or < 0.033 wide (steel, Ti): FAIL; raised text: REVIEW | [M2][M11] | NEW (needs a `text=` tag) |
| MILL-18 | Outside edges with dihedral < 25 deg (knife edges) | FAIL | (plugin) | yes |
| MILL-19 | Router: web between two cutouts or cutout and edge | < 0.5 t FAIL; < 1.0 t REVIEW (t = stock thickness) | [F4] | NEW (plate_issues covers holes only) |
| MILL-20 | Router/waterjet/laser: bore declared as bearing or dowel fit with no "ream" or "bore" in gdt | FAIL "cut under 0.010-0.030 and ream or bore" | [F21][F27][G46] | partly (dfm.md text, no gate) |

## B. Holes and threads (all machined processes)

| ID | Measure | Threshold and result | Source | In plugin? |
|---|---|---|---|---|
| HOLE-01 | Drilled depth / dia | > 6 REVIEW, > 12 FAIL (keep); manual_mill and drill_press: > 3 REVIEW | [M1][M22][F19] | yes; manual values NEW |
| HOLE-02 | Hole dia vs standard drill list (fractional, number, letter, metric) for non-fit holes | not a stock drill: REVIEW | [M1] | NEW |
| HOLE-03 | Hole dia < 0.125 (milled) / < 0.040 axial or < 0.080 cross (turned) | REVIEW | [M22][M11] | NEW |
| HOLE-04 | Flat-bottom blind hole (planar floor, no cone) | REVIEW "model a 118 deg cone unless the flat is needed" | [M21][M22] | NEW |
| HOLE-05 | Blind tapped hole: drill depth - thread depth | < 1.0 x dia REVIEW (default); < 0.5 x dia FAIL | [M1][M4][M26] | partly (text in dfm.md) NEW gate |
| HOLE-06 | Thread engagement length L_e vs dia d by mating material | Al < 1.5 d REVIEW, < 1.0 d FAIL; Mg < 2 d REVIEW; steel < 1 d REVIEW; and < 5 threads FAIL | [M25][M26][F20] | partly (screw length picker) |
| HOLE-07 | Tapped hole in wall thickness t (plate) | t < 3 thread pitches + 1: FAIL; t < 6 pitches in Al: REVIEW "PEM, rivnut, through bolt or insert" | [F33] | NEW |
| HOLE-08 | Tapped hole size < #6 (dia < 0.138) on a student-shop process (manual_mill, drill_press) | REVIEW (taps break) | [F20] | NEW |
| HOLE-09 | Wall between a tapped hole's major dia and any other surface | < 0.020 FAIL; < 0.5 x d REVIEW (est) | [M11][M23] | NEW |
| HOLE-10 | Hole centre to edge, plate parts | < 1.0 x dia REVIEW (have 2 t rule); measured from counterbore/countersink OD | [F4][M23] | partly |
| HOLE-11 | Thread > 0.75 dia, or thread in a wall < 2 x d | REVIEW "thread-mill" (note for drawing) | [M19] | NEW |
| HOLE-12 | Bearing, dowel or press bore with process tolerance worse than the fit band | drilled: FAIL; milled without "ream/bore/finish": REVIEW | [M17][G14][G33] | NEW |

## C. Turned parts (cnc_lathe, mill_turn, swiss, manual_lathe)

| ID | Measure | Threshold and result | Source | In plugin? |
|---|---|---|---|---|
| TURN-01 | Axisymmetry: share of face area on surfaces of revolution about one axis | < 60% REVIEW "maybe a milled part" (est) | [T2] | NEW |
| TURN-02 | Overhang L/D (length past the chuck / smallest diameter in it) | > 4 REVIEW "tailstock or Swiss"; > 10 FAIL unless swiss | [T11][T12][T13][T16] | NEW |
| TURN-03 | Concave turned corner radius | < 0.008 REVIEW; < nose 0.016 REVIEW unless relief groove present | [T16][T26] | NEW (PROCESS inside_r 0.005 too small) |
| TURN-04 | Bearing shoulder fillet r vs bearing min chamfer r_s (from BEARINGS) | r >= r_s FAIL (bearing won't seat) | [T25][G12] | NEW (needs chamfer in BEARINGS) |
| TURN-05 | Bearing shoulder height h vs table (0.006->0.024, 0.012->0.049, 0.024->0.089, 0.039->0.108) | below: FAIL; above OD - puller gap (shoulder covers whole ring face): REVIEW | [T24][T25] | NEW |
| TURN-06 | Threads ending at a shoulder with no relief groove | thread within 1.5 pitches of shoulder: REVIEW "add relief 0.015 below minor, 1.5 threads long" | [T20][T21] | NEW |
| TURN-07 | Retaining ring groove dims vs ring table (rules.md 4) | dia or width off table by > 0.002: FAIL; edge margin under table: FAIL | [T19][T18] | NEW |
| TURN-08 | OD groove width | < 0.047 steel / < 0.019 Al FAIL | [T1] | NEW |
| TURN-09 | ID groove in bore < 0.495 | REVIEW (manual_lathe FAIL) | [T46] | NEW |
| TURN-10 | Bored depth / bore dia | > 4 REVIEW | [T27] | NEW |
| TURN-11 | Features not parallel or square to the axis | any on cnc_lathe/mill_turn: REVIEW "adds a mill op" | [T1][T2] | NEW |
| TURN-12 | Precision diameters (gdt fit or runout) spread across both ends of the part | REVIEW "can't finish in one chucking: runout +0.001-0.003" | [T14][T17] | NEW |
| TURN-13 | Largest diameter vs bar list | finished OD > bar - 0.016: FAIL unless "stock finish"; pick bar >= OD + 0.030 (est) | [T10][T37][T43] | NEW |
| TURN-14 | Journal on plain 1/2 hex (0.496-0.499 AF) wanting a full 0.500 round | FAIL "use rounded hex 0.541, round bar or oversize stock" | [T51][T48] | NEW |
| TURN-15 | Swiss process on a part > 1.25 dia | REVIEW | [T8] | NEW |

## D. Stock and plate

| ID | Measure | Threshold and result | Source | In plugin? |
|---|---|---|---|---|
| STK-01 | Plate part thickness vs stock list (rules.md 5) | not a stock thickness: REVIEW | [T42][T43] | NEW |
| STK-02 | A fit, slot depth or mating gap that uses raw plate thickness as a toleranced value | REVIEW "plate is +/-0.012 at 1/4: face it, use MIC-6, or design to measured" | [T36] | partly (text only) |
| STK-03 | Tube OD/wall vs stock list | not stock: REVIEW | [T40][F14] | NEW |

## E. GD&T and tolerance callouts (check the part's `gdt=` strings)

| ID | Measure | Threshold and result | Source | In plugin? |
|---|---|---|---|---|
| GDT-01 | Locating part with no datums | REVIEW (keep) | [G5] | yes (needs_gdt) |
| GDT-02 | Callout uses "concentricity" or "symmetry" | FAIL "removed in Y14.5-2018: use runout or position RFS" | [G19] | NEW |
| GDT-03 | Orientation or runout callout with no datum reference | FAIL | [G41] | NEW |
| GDT-04 | Callout tighter than the process's achievable band (rules.md 9) and no "ream/bore/grind/EDM" step | FAIL | [G33][G14] | NEW |
| GDT-05 | Callout under +/-0.001 without "why:" | REVIEW (keep) | [M7][G49] | yes |
| GDT-06 | Hole pattern position tol vs fastener formula: floating T = H - F, fixed T1 + T2 = H - F (screw from SCREWS, H from the hole) | T over the formula: FAIL ("won't assemble at MMC"); T under 50% of it: REVIEW ("tighter than needed") | [G4][G2] | NEW |
| GDT-07 | Tapped hole that locates a mating part thicker than 1 x d with no projected zone (P) | REVIEW | [G18][G43] | NEW |
| GDT-08 | Bearing bore callout vs load case (part declares `load="inner_rotating"` or `"outer_rotating"`) | outer_rotating with clearance band (H/J): FAIL; inner_rotating with press housing band: REVIEW | [G8][G7][G6] | NEW (needs load tag) |
| GDT-09 | Two pins locating one part, both round with fit callouts | REVIEW "make the second a diamond pin or slot" | [G30][G28] | NEW |
| GDT-10 | Coated part (finish= anodize or powder) with fit bores or threads and no "mask" or "after coat" | FAIL | [G27][F48][F43] | NEW |
| GDT-11 | Fit or seat callout with no surface finish | REVIEW "Ra 32 shaft seat, 63 housing bore" | [G9] | NEW |
| GDT-12 | Callout the team can't measure (< +/-0.001 with no "gauge:" note) on manual_* or router parts | REVIEW "calipers read 0.001: add pin or bore gauge" | [G22][G32] | NEW |
| GDT-13 | Drawing notes missing standard, general tolerance block or units | REVIEW in drawing_notes() | [G31][G29] | NEW |

## F. Stacks (assembly level)

| ID | Measure | Threshold and result | Source | In plugin? |
|---|---|---|---|---|
| STACK-01 | Each running gap and shaft axial stack: worst-case sum of contributor tolerances (from part gdt or process default) | min gap < 0 FAIL; < declared min REVIEW | [G16] | NEW (geometry gaps exist, tolerance stacks don't) |
| STACK-02 | Shaft axial float after worst case | < 0.005 or > 0.030 REVIEW (est from 0.010-0.020 target) | [G16] (est) | NEW |

## Notes for whoever codes these
- MILL-03, MILL-06 and MILL-07 can share one pass: for each concave cylindrical face along a tool axis, its height is
  the pocket depth at that corner and 2r is the largest tool that fits.
- TURN-04/05 need the bearing's min chamfer in standards.BEARINGS (6800 and R-series about 0.012, R8 about 0.016 to
  0.024 (est); take from vendor sheets).
- GDT-06 can parse position_callout strings it already writes: "4x #10-32 position dia 0.005 |A|B|".
- GDT-08 and the stack checks need two new part fields: `load=` on bearing bores and `stack=` (gap id, sign).
