---
description: Geometry check specs for cast, molded and formed parts, ready for the ai-gineer DFM gate (process codes, thresholds, pass/review/fail)
---
# Check specs for the DFM gate

For the plugin thread to merge into `lib/aigineer/dfm.py`. Thresholds in inches and degrees; source keys in
sources.md. "Fail" = a shop would refuse or the part breaks; "review" = possible at extra cost or needs a look.

## A. New process codes (suggested, for `standards.PROCESS` and `dfm.PULLED`)
| code | what | tol (typ) | note |
|---|---|---|---|
| inj_mold | plastic injection molded | resin table below | pull + slides; default draft 1 deg |
| printed_mold | IM in an SLA printed mold | +/-0.004 to 0.008 | draft 3-5 deg; PP/TPU/POM/ABS only |
| urethane_cast | vacuum / urethane cast in silicone | +/-0.015 or 0.003/in | no draft, undercuts ok |
| sand_cast | sand casting (pattern) | CT10 band | draft 1-1.5; machine fits |
| sand_print | sand casting in a printed mold | CT9 band | no draft needed |
| investment_cast | lost wax / printed pattern | +/-0.010 + 0.005/in | no draft |
| perm_mold | gravity permanent mold / LPDC | +/-0.015 + 0.003/in | draft by depth table |
| mim | metal injection molding | +/-0.4% | small parts only |
| pm_sinter | press-and-sinter powder metal | +/-0.002 ID/OD | press axis only |
| forged | closed-die forging | +/-0.031 to 0.094 closure | Al 3 deg, steel 5-7 |
| extrusion | custom profile (Al) | +/-0.008/in, wall +/-10% | 2D profile checks |
| impact_ext | impact extruded cup/can | +/-0.015 to 0.025 OD | round shells |

Keep `molded` as an alias of `inj_mold` so old parts still pass through.

## B. Shared pulled-part checks (all of PULLED)
Most already exist for die_cast (`cast_issues`): reuse them with a per-process table instead of `CAST`.

| check | measure | pass | review | fail |
|---|---|---|---|---|
| draft | angle of every face nearly parallel to each pull dir | >= rec | min to rec | < fail value |
| undercut | faces with no line of sight along any declared pull or slide | none | declared slide, pass-through slot | otherwise |
| inside_fillet | concave edge radius (abs, or R/t for plastics) | >= rec | min to rec | sharp or < min |
| wall_range | wall_probe samples vs table | in range | within 20% outside | beyond |
| wall_ratio | thinnest / thickest neighbouring wall | >= limit | | below (see table) |
| thick_spot | max inscribed sphere dia / nominal t | <= 1.5 | 1.5-2.5 | > 2.5 (core it out) |
| machined_note | tight tol (below process tol) without "machined" in gdt | | review | |

Per-process numbers for these:
| process | draft fail / min ext / min int (deg) | inside R min / rec | wall ratio limit | wall range |
|---|---|---|---|---|
| inj_mold | 0.5 / 1.0 / 1.0 (+1.5 per 0.001 texture) | 0.25t / 0.5t (1.0t loaded) | 0.4 fail, 0.6 review | resin table |
| printed_mold | 2 / 3 / 3 | 0.25t / 0.5t | 0.5 | resin table |
| urethane_cast | none | 0.040 / 0.125 | none | 0.020 fail, 0.040-0.160 |
| sand_cast | 0.5 / 1.0 / 2.0 (1.5 rec) | 0.06 / 0.5x thinner wall (mine) | 0.5 (2:1), 0.33 fail | Al >= 0.10, steel 0.13, iron 0.16 |
| sand_print | none | as sand_cast | as sand_cast | as sand_cast |
| investment_cast | none | 0.010 / 0.030 | 0.25 (4:1), 0.17 fail | 0.030 fail, 0.060 rec |
| perm_mold | depth table: 10/7/5/3/2 deg at 0.125/0.5/1/5/12 in | 0.030 / 0.06 | 0.5 | 0.12 fail, 0.180 rec |
| mim | 0 / 0.5 on cores over 0.25 deep / 0.5 | 0.010 / 0.015-0.030 | 0.5 | 0.040-0.25; > 0.5 fail |
| forged | 1 / Al 3, steel 5 / +2 over outside | by rib height (C) | 0.25 | Al 0.090 precision, 0.19 normal; steel 0.20 |
| die_cast | (exists: dfm.CAST) | (exists) | (exists) | (exists) |

## C. Process-specific checks

### inj_mold
Resin wall table (`MOLD_RESIN`, nominal range, shrink, notes) [PL-wall], [FV-guide], [RJC-shrink]:
```
ABS (0.045, 0.140) shrink .005-.007 | POM (0.030, 0.120) .019-.023 | PA (0.030, 0.115) .005-.025
PA_GF (0.040, 0.115) .003-.015 (mine: thick end) | PC (0.040, 0.150) .008 | PP (0.025, 0.150) .010-.025
PBT (0.080, 0.250) .015-.025 | PEEK (0.039, 0.118) .010-.018 | TPU/TPE (0.025, 0.125) | PE (0.030, 0.200)
```
| check | measure | pass | review | fail |
|---|---|---|---|---|
| wall_transition | taper length / thickness step | >= 3 | 1-3 | < 1 (a step) |
| rib_thick | rib thickness / adjoining wall | 0.4-0.6 | 0.6-0.7 | > 0.7 (sink) |
| rib_height | rib height / rib thickness | <= 3 | 3-5 | > 5 |
| rib_gap | gap between parallel ribs / t | >= 2.5 | 2-2.5 | < 2 |
| rib_root | root R / t | 0.25-0.5 | > 0.5 (sink node) | |
| boss_wall | boss wall / t | <= 0.6 | 0.6-0.7 | > 0.7 |
| boss_od | boss OD / hole (or insert) dia | 2-3 | > 3 | < 2 |
| boss_height | boss height / OD | <= 3 | > 3 | |
| insert_hole | hole depth - insert length | >= 2 pitches | | less |
| blind_hole | depth / dia | <= 2 | 2-4 | > 4 |
| through_hole | length / dia (mine) | <= 4 | 4-10 | > 10 |
| hole_gap | gap / dia | >= 1 | | < 1 |
| bumpoff | undercut depth / dia on a declared bump-off | <= 0.05 PP/PE/PA, <= 0.02 GF | POM | PC, PA_GF > 0.02 |
| shutoff | angle of steel-on-steel faces | >= 5 | 3-5 | < 3 |
| text | raised text height / size | 0.020, >= 20 pt | smaller | |
| hinge | living hinge thickness, PP/PE | 0.008-0.014 | other | any other resin |
| snap | 1.5 t y / L^2 vs allowable (PC .04, PC/ABS .025, PC-GF .02; x0.6 if reused) | under | no data for resin | over |
| knit_load | knit line (from gate list) crossing a loaded face, GF resin | none | unfilled resin | GF resin |
| bearing_bore | bearing seat with no metal sleeve or "ream" in gdt | | review | |

### urethane_cast, printed_mold
| check | measure | pass | review | fail |
|---|---|---|---|---|
| ure_tol | callout vs max(0.015, 0.003 x size) | looser | tighter | |
| pm_resin | resin on a printed mold | PP, PE, TPU, POM, ABS | PA6 | PA66, PC, PEEK |
| pm_mold_wall | thinnest printed mold section (if modeled) | >= 0.08 | 0.04-0.08 | < 0.04 |

### sand_cast / investment_cast / perm_mold
| check | measure | pass | review | fail |
|---|---|---|---|---|
| cast_stock | stock on faces marked machined | sand Al 0.06-0.12; invest 0.016-0.03; perm 0.045 to 6 in | < range | < half range |
| inv_hole | cast through hole: dia 0.06 -> L/D <= 2; dia 0.25 -> <= 5 (interpolate) | within | over: drill or ceramic core | |
| cast_tol | callout tighter than: sand CT10 band, invest 0.003/in, perm 0.015 + 0.003/in | looser | tighter without "machined" | |

### mim
| check | measure | pass | review | fail |
|---|---|---|---|---|
| mim_size | longest dim; mass | <= 3.9 in, <= 3.5 oz | to 7 oz | > 7 oz |
| mim_blind | blind hole L/D | <= 4 | > 4 (make it through) | |
| mim_flat | a flat face of at least 30% of the footprint (mine) to sinter on | yes | no | |

### pm_sinter (press axis = pull[0])
| check | measure | pass | review | fail |
|---|---|---|---|---|
| pm_axis | any face not visible along +/- press axis | none | | any (machine after) |
| pm_ld | height / OD | <= 2.5 hollow, 4 solid | to 8 | > 8 |
| pm_wall | min wall | >= 0.060 | | < 0.060 |
| pm_edge | outer edges: chamfer 30-45 with 0.005-0.015 flat | yes | radius or knife edge | |
| pm_boss | boss height / part height; draft | <= 0.85, >= 12 deg | | over |
| pm_gear_root | hub edge to tooth root | >= 0.035 | | less |

### forged
| check | measure | pass | review | fail |
|---|---|---|---|---|
| fg_fillet | rib/web root R vs rib height h: h < 1.5 -> 0.13; 1.5-3 -> 0.19; > 3 -> 0.25 | >= value | >= half | less |
| fg_rib | rib height / thickness | <= 4 | 4-6 | > 6 |
| fg_parting | parting surfaces vs main plane | one plane | stepped, <= 75 deg | > 75 deg |
| fg_stock | machining stock on machined faces | 0.06 (0.05-0.10) | < 0.05 | 0 |

### extrusion (check the 2D profile: section at mid-length)
| check | measure | pass | review | fail |
|---|---|---|---|---|
| ex_ccd | circumscribing circle dia | <= 8 | 8-12 (review 12-18) | > 18 |
| ex_wall | thinnest wall vs 6061 CCD table (rules.md s10); 6063 x0.7 | >= table | | below |
| ex_ratio | neighbouring walls | <= 2 | 2-3 | > 3 |
| ex_tongue | tongue area / gap^2 | <= 3 | 3-4 | > 4 |
| ex_channel | channel depth / width | <= 3 | 3-4 | > 4 |
| ex_corner | inside / outside R | >= 0.015 / 0.020 | | less |
| ex_hollow | closed voids; nested voids | 0 | any hollow | nested |
| ex_weight | lb/ft | 0.10-3 | outside | |

### impact_ext
| check | measure | pass | review | fail |
|---|---|---|---|---|
| ie_ld | length / OD | <= 3 | 3-4 | > 4 |
| ie_wall | wall vs OD (6061: 1 in 0.015, 2 in 0.030, 4 in 0.059, 6 in 0.091) | >= | | below |
| ie_base | base / wall | 1.10-1.25 | | < 1.10 |
| ie_boss | inside boss dia / shell ID | <= 0.25 | | over |

## D. How to measure with what dfm.py already has
- Walls: `wall_probe` (rays from face points along the inward normal). For ribs, measure probe hits on faces whose
  normals are opposite and close: their spacing is the rib thickness; height = extent along the face.
- Draft: `zero_draft_walls` and the angle loop in `cast_issues` already take `pull`; give them the per-process
  table in B.
- Undercut: ray from each face sample along +pull and -pull and each declared slide; a face hit both ways is an
  undercut.
- Thick spots: largest wall_probe value vs the modal (most common) wall.
- Inside radii: `small_inside_radii(shape, None, r)` with r from the table (for plastics r = k x modal wall).
- Holes: `deep_holes` already gives L/D; split blind vs through by whether the cylinder exits both sides.
- Extrusion: slice with a plane normal to the long axis, then measure the 2D face (CCD = min enclosing circle of the
  outline; tongue = gap mouth width vs area behind it).
- Anything that needs the gate location, knit lines or slides: read it from part fields (`gates=`, `slides=`) and
  mark review if missing on an inj_mold part.
