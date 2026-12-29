---
description: Geometry check specs for cut plate, bent sheet, tube and weldments, ready for the ai-gineer DFM gate (process codes, thresholds, pass/review/fail, data block for dfm.py)
---
# Check specs for the DFM gate (sheet, plate, tube)

For the plugin thread to merge into `lib/aigineer/dfm.py` and `standards.PROCESS`. Inches; t = thickness; source keys
in sources.md. "Fail" = the shop refuses it or the part breaks; "review" = it can be made but costs more, needs a
note, or a human should look. Today `plate_issues()` treats waterjet, router, laser and sheet_metal alike (hole >= t,
edge 2t). These specs split them by process.

## A. Process codes (suggested additions)
| code | what | tol (typ) | note |
|---|---|---|---|
| laser | fiber laser, metal sheet/plate <= 1/2 | table by t (OSH) | exists; refine numbers |
| laser_co2 | CO2 laser, acrylic/wood | +/-0.005 | fail on PC, PVC |
| waterjet | abrasive waterjet | +/-0.005 (Q5) to 0.010 (Q3) | exists; add taper rule |
| plasma | plasma table (HD or air) | +/-0.010 HD, +/-0.030 conv | new; steel only, drill precise holes |
| router | CNC router plate (Al, PC, HDPE) | +/-0.005 shop, 0.010 team | exists; inside_r from bit |
| punch | turret punch | +/-0.005 | new; hole/t by alloy |
| sheet_metal | laser or punch + press brake | +/-0.010-0.015 bends | exists; add `vendor` lookup |
| tube_laser | tube laser (box/round tube) | +/-0.005 cut-cut, 0.015 cut-uncut | new |
| tube_grid | hand or router drilled box tube on the 0.5 grid | +/-0.010 | only with the `grid_tube` profile (`../../profiles.md`) |
| weldment | welded assembly of cut parts | +/-0.030 unless machined after | new; HAZ checks |

Suggested new optional Part fields: `vendor` ("scs", "oshcut", "protolabs", "team"), `bit` (router bit dia, default
0.125), `finish` ("none", "ano2", "ano3", "powder", "chem"), `alloy` ("5052", "6061-T6", "7075", "mild", "304", "pc").

## B. Cut-plate checks (laser, laser_co2, waterjet, plasma, router, punch)
| check | measure | pass | review | fail |
|---|---|---|---|---|
| hole_min | smallest through-hole dia D vs t and abs min | D >= rec | min <= D < rec | D < min |
| bridge_min | narrowest web between two cut edges (2D slice min distance) | >= rec x t | min to rec | < min |
| hole_edge | hole edge to part edge | >= 2t (structural) | edge_min to 2t | < edge_min |
| inside_r | concave corner radius in the cut profile | >= proc inside_r | 0 to inside_r on laser/WJ (sharp) | router: < bit/2 |
| fit_hole | holes tagged fit/bearing in gdt | process tol <= fit tol | otherwise: "cut under 0.010-0.020, ream" | |
| slot_tab | slot width minus tab width per side | in clearance band | 0.5x to 1x band | interference or > 2x band |
| text_cut | cut-through text stroke | >= bridge min, cap >= 5x stroke | | below |
| mat_proc | alloy vs process | ok | plasma on Al; waterjet on acrylic | laser_co2 on PC/PVC; laser on PC |
| thick_proc | t vs process max | in range | near limit | laser > 1.0, router Al > 0.375, punch > 0.25 |

Numbers per process (`PLATE_CUT`):
| process | hole min / rec (x t, abs) | bridge min / rec (x t) | edge min (x t) | inside_r | max t |
|---|---|---|---|---|---|
| laser | 0.3t / 0.5t, abs 0.020 | 0.35t / 0.5t | 0.3t | 0 (rec 0.5t loaded) | 1.0 |
| laser_co2 | 0.5t, abs 0.040 | 1t | 1t | 0 | 0.5 (acrylic) |
| waterjet | abs 0.065 / max(0.125, 1t) | 1t / 2t | 1t | 0.020 (rec 0.030) | 6.0 |
| plasma | 1t (HD True Hole) / 1.5t, abs 0.25 air | 1.5t / 2t | 1.5t | 0.06 | 2.0 |
| router | abs = bit dia / bit + 0.010 | max(bit, 1t) / 1.5t | 1t | bit/2 | 0.375 Al, 0.5 plastic |
| punch | Al 0.75t, steel 1t, SS 2t / 1.2t | 2t / 2t (SS 3t) | 2t | 0.5t | 0.25 |

Notes: the plugin's current rule "hole < t fails on sheet_metal" stays for punch only; on laser it becomes review at
0.3t-0.5t and fail under 0.3t. [SCS-SPEC] [OSH-6061] [MATE] [OMAX-B] [HYP-HOLE] [SCS-LC]

Tolerance by thickness for `laser` (OSH Cut 6061, +/-): t <= 0.040: 0.005; <= 0.080: 0.007; 0.125: 0.008; 0.188-0.25:
0.010; 0.375: 0.017; 0.5: 0.020; 0.625-0.75: 0.045/0.020. Use it as `tol(t)` for the fit_hole check. [OSH-6061]

## C. Bent sheet checks (sheet_metal, with `vendor`)
| check | measure | pass | review | fail |
|---|---|---|---|---|
| bend_r | modeled inside r vs vendor's real r for (alloy, t) | within +/-25% | other r with no vendor | vendor has no tool for it |
| bend_alloy | alloy + r/t | 5052, steel, SS | 6061-T6 with r >= 6t | 6061-T6 r < 6t; 7075 any; 6061/7075 with vendor scs |
| flange_min | shortest flange (bend line to edge) | >= vendor min (else max(0.7V, 2t + r, 4t)) | | below |
| bend_keepout | hole/slot/csk/tap edge to bend centerline | >= max(0.5 x die, 2.5t + r) holes; 4t + r slots | 2t + r to rec | < 2t + r (distorts) |
| relief | relief at bend ends that meet an edge or cut | width >= max(t,0.030), depth >= r + t + 0.020 | smaller | none where flange meets a cut |
| bend_angle | bend angle | <= 130 (scs) / <= 135 | | > vendor max |
| hem | hem type | open, ID >= t, return >= 4t | closed hem on steel t < 0.080 | closed hem on Al; any hem at scs |
| offset | jog height | >= 2t | | < 2t |
| u_channel | U-channel base vs flange | base >= 2x flange (scs) | base >= flange | base < flange |
| csk_thin | countersink depth / t | <= 0.6 | | > 0.6 or t < 0.125 (use dimple/PEM) |
| chain_dims | dims chained across >= 2 bends | | review: datum from one flange | |
| grain | bends parallel to grain in 6061 or with r < 1t | across grain | along grain | |

`SHEET_VENDOR` data (SendCutSend, 5052-H32; t: (K, r, min_flange, die)):
```
0.040: (0.45, 0.024, 0.255, 0.472)   0.063: (0.42, 0.035, 0.255, 0.472)
0.080: (0.48, 0.038, 0.255, 0.630)   0.090: (0.37, 0.032, 0.255, 0.630)
0.100: (None, 0.125, 0.368, 0.630)   0.125: (None, 0.125, 0.368, 0.630)
0.187: (None, 0.250, 0.620, 0.984)   0.250: (None, 0.250, 1.150, 1.575)
0.375+: not bendable
```
K values where marked None: use 0.44 (plugin default) until read from the vendor calculator. Die per thickness is
inferred from SCS's listed dies and the 1/2-die keep-out example (0.125 -> 0.630); verify. [SCS-BCALC] [SCS-MINMAX] [SCS-BEND]

## D. Hardware checks
| check | measure | pass | review | fail |
|---|---|---|---|---|
| pem_hole | hole dia for a PEM-tagged hole | = catalog hole +0.003/-0 | | other |
| pem_edge | hole center to edge | >= catalog edge dist | | below |
| pem_sheet | sheet t and hardness vs fastener | t >= min, sheet softer | | Al nut in steel; t < min |
| rivet_hole | rivet hole dia | in catalog range | | other |
| rivet_edge | center to edge / pitch | >= 2D / >= 3D | 1.5D-2D | < 1.5D |
| rivet_grip | stack thickness vs rivet grip code | in range | | out of range |
| tap_thin | tapped hole in wall | >= 4 threads (plugin) | 2-4 threads: suggest rivnut/PEM | < 2 threads (1/16 wall) |
| tap_edge | tapped hole to edge (cut parts) | >= tap drill/2 + edge_min | | below |

`HARDWARE` data:
```
PEM_S nut  (hole, edge):  "4-40": (0.166, 0.19), "6-32": (0.188, 0.22), "8-32": (0.213, 0.27),
                          "10-32": (0.250, 0.28), "1/4-20": (0.344, 0.34)          # verify vs catalog
POP rivet  (hole_lo, hole_hi, shear_lb, tensile_lb):  "1/8": (0.129, 0.133, 155, 235),
                          "5/32": (0.160, 0.164, 225, 350), "3/16": (0.192, 0.196, 315, 500)
RIVET_EDGE_D = 2.0 ; RIVET_PITCH_D = 3.0
```
[PEM] [POP] [HANSON] [SCS-TAP]

## E. Tube checks (tube_laser, and tube_grid with its profile)
| check | measure | pass | review | fail |
|---|---|---|---|---|
| grid | hole centers vs 0.5 in grid from 0.25 at the end (tube_grid) | on grid +/-0.005 | off grid (note why) | |
| grid_hole | hole dia | 0.196 or 0.201 (#10), 0.159/0.166 (#8) | other | |
| pocket_end | solid length from tube end or support to first pocket | >= 1.0 | 0.5-1.0 | < 0.5 |
| pocket_web | web between pockets / around holes | >= max(2 x wall, 0.125); 0.5 around holes | 1-2x wall | < wall |
| pocket_face | pockets on the face that carries bending (height direction) | none | | (review only) |
| tl_hole | tube laser hole dia vs wall | >= wall | | < wall |
| tl_corner | inside corner radius | >= 0.5 x wall (Al), 3 x wall (steel) | | below |
| tl_cut | cut type | through | | partial-depth (tube laser can't) |
| tele_overlap | telescoping overlap at full extension / stage length | >= 0.25 | 0.20-0.25 | < 0.20 |

[AM-STD] [SCS-TUBE] [CD-TUBEPKT] [CD-TELE]

## F. Weldment and finish checks
| check | measure | pass | review | fail |
|---|---|---|---|---|
| haz_keepout | weld bead to nearest bore/thread/tight-fit face | >= 1.0, or face marked "machine after weld" | 0.5-1.0 | < 0.5 and not machined after |
| weld_strength | stress check uses welded allowable for 6061 | 24 ksi tensile, ~15 ksi yield (unconfirmed) | | T6 values used across a weld |
| filler_finish | filler vs finish | 5356 with anodize | 4043 with anodize (dark seams) | |
| tab_slot_weld | slot clearance per side | 0.003 (< 0.125), 0.005 (0.125-0.25), 0.010-0.020 (> 0.25) | | interference |
| finish_fit | fit tighter than 2x coating growth on a coated part | masked or sized for growth | | not masked, not sized |
| finish_hole | hole under 0.040 with powder coat | masked | | unmasked |
| ano_edge | sharp outside edges on anodized parts | edge break >= 0.015 | | (review only) |
| ano_hang | anodized part has a hole >= 0.063 or a marked rack point | yes | no | |
| powder_temp | powder coat on heat-treated Al | cure <= 300 F metal | | unknown cure on 7075/6061 structural |

`FINISH` growth per side (in): ano2 0.0002-0.0009 (50% outward), ano3 0.001-0.002 (50% out), powder 0.002-0.005,
chem 0, bead blast -0.0001 to -0.0005. [SCS-ANO] [OMW] [SCS-PC] [PCI] [FIC-CHEM] [ESAB-T6] [FAB-FILLER] [ADM]

## G. Paste-ready data block
```python
# sheet/plate/tube data for dfm.py (inches). Ratios are x t unless marked abs.
PLATE_CUT = {
    "laser":     dict(hole_min_t=0.3, hole_rec_t=0.5, hole_abs=0.020, bridge_min_t=0.35, bridge_rec_t=0.5,
                      edge_min_t=0.3, inside_r=0.0, max_t=1.0),
    "laser_co2": dict(hole_min_t=0.5, hole_rec_t=1.0, hole_abs=0.040, bridge_min_t=1.0, bridge_rec_t=1.0,
                      edge_min_t=1.0, inside_r=0.0, max_t=0.5, bad_mat=("pc", "pvc")),
    "waterjet":  dict(hole_min_t=0.0, hole_rec_t=1.0, hole_abs=0.065, bridge_min_t=1.0, bridge_rec_t=2.0,
                      edge_min_t=1.0, inside_r=0.020, max_t=6.0),
    "plasma":    dict(hole_min_t=1.0, hole_rec_t=1.5, hole_abs=0.25, bridge_min_t=1.5, bridge_rec_t=2.0,
                      edge_min_t=1.5, inside_r=0.06, max_t=2.0, review_mat=("6061", "5052", "7075")),
    "router":    dict(hole_min_t=0.0, hole_rec_t=1.0, hole_abs=None, bridge_min_t=1.0, bridge_rec_t=1.5,
                      edge_min_t=1.0, inside_r=None, max_t=0.375),   # hole_abs and inside_r from Part.bit
    "punch":     dict(hole_min_t={"al": 0.75, "steel": 1.0, "ss": 2.0}, hole_rec_t=1.2, hole_abs=0.030,
                      bridge_min_t=2.0, bridge_rec_t=2.0, edge_min_t=2.0, inside_r_t=0.5, max_t=0.25),
}
LASER_TOL = [(0.040, 0.005), (0.080, 0.007), (0.125, 0.008), (0.250, 0.010), (0.375, 0.017),
             (0.500, 0.020), (0.750, 0.045)]           # OSH Cut 6061, upper bound
SLOT_TAB_CLEAR = {"laser": (0.004, 0.008), "waterjet": (0.006, 0.012), "router": (0.005, 0.010)}  # per side
SHEET_VENDOR = {"scs": {"5052": {0.040: (0.45, 0.024, 0.255, 0.472), 0.063: (0.42, 0.035, 0.255, 0.472),
                                 0.080: (0.48, 0.038, 0.255, 0.630), 0.090: (0.37, 0.032, 0.255, 0.630),
                                 0.100: (None, 0.125, 0.368, 0.630), 0.125: (None, 0.125, 0.368, 0.630),
                                 0.187: (None, 0.250, 0.620, 0.984), 0.250: (None, 0.250, 1.150, 1.575)},
                        "no_bend": ("6061", "7075"), "max_angle": 130, "hems": False}}
BEND_ALLOY = {"5052": 1.0, "mild": 1.0, "304": 1.0, "6061-T6": 6.0, "6061-T4": 2.0, "7075": None}  # min r/t
BEND_KEEPOUT = dict(hole_t=2.5, slot_t=4.0, fail_t=2.0)       # x t, plus r
RELIEF = dict(w_min=0.030, w_t=1.0, depth_extra=0.020)        # depth = r + t + extra
TUBE = dict(grid=0.5, first=0.25, holes=(0.196, 0.201, 0.159, 0.166), pocket_end=1.0, pocket_end_fail=0.5,
            pocket_web_wall=2.0, pocket_web_abs=0.125, hole_ring=0.5, tele_overlap=(0.20, 0.25))
WELD = dict(haz=1.0, haz_fail=0.5, ksi_6061_welded=24.0)
FINISH = {"ano2": 0.0009, "ano3": 0.002, "powder": 0.005, "chem": 0.0}  # max growth per side
```
