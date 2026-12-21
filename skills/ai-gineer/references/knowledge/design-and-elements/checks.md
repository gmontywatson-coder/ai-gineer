# Geometry check specs: design-and-elements (Dec 17 2026)

Each row is a check the plugin can run on a built part or assembly. Gate: FAIL blocks export, REVIEW prints a warning
for a human. Host = suggested plugin module (quality.py for part checks, dfm.py for process checks, a new
assembly.py for multi-part checks). Thresholds are inches. Tags in sources.md. (gen) = starting value to tune.
Inputs the spec needs: part material, process, finish, and for bearings/gears/belts the library part number.

## Industrial design (host: quality.py)
| ID | Rule | Geometry test | Threshold | Gate | Source |
|---|---|---|---|---|---|
| ID-01 | One radius family per part | count distinct fillet radii on non-functional edges | <= 3 | REVIEW | ID10 |
| ID-02 | Every exterior edge broken | sharp convex edges not on a mating/datum face | 0 | REVIEW | ID13 |
| ID-03 | Chamfers from house set | chamfer sizes in {0.010-0.015 hidden, 0.02, 0.03} | all match | REVIEW | ID12 |
| ID-04 | Machined pocket corners match a stock cutter | inside corner R vs cutter list, R >= depth/3 | match | FAIL | ID35 |
| ID-05 | One web thickness per lightened part | std-dev of rib/web thickness | <= 0.005 | REVIEW | ID35 |
| ID-06 | Exterior fastener heads one type and size per face | count head types/sizes per visible face | 1 | REVIEW | ID17 |
| ID-07 | Fastener patterns symmetric or on a grid | hole centres on a 0.25 grid or mirror-symmetric | yes | REVIEW | ID18 |
| ID-08 | Counterbored heads sit just below surface | head top to face | 0.010-0.020 below | REVIEW | ID17 |
| ID-09 | No almost-flush faces | adjacent coplanar-ish faces offset 0.001-0.015 | none | REVIEW | ID14 |
| ID-10 | No almost-aligned edges or angles | edge angles within 0.5-3 deg of 0/90 or of each other | none | REVIEW | ID14 |
| ID-11 | Reveal at every visible split | gap or step at mating visible faces | 0.020-0.040 gap or 0.010-0.020 step | REVIEW | ID15 |
| ID-12 | Marking text legible for process | text stroke and depth vs S1.3 | meets table | FAIL | ID29-ID34 |
| ID-13 | Every part has a finish callout | finish attribute present and in S1.1 | yes | FAIL | ID21 |
| ID-14 | Coating growth taken out of fits | fit features sized for finish growth (S1.1) | yes | FAIL | ID22-ID24 |
| ID-15 | Colour count per assembly | distinct finish colours on exterior | <= 3 (house) | REVIEW | ID19 |

## Bearings (host: quality.py; seat features tagged by the builder)
| ID | Rule | Geometry test | Threshold | Gate | Source |
|---|---|---|---|---|---|
| BR-01 | Static safety on peak load | C0 / P0 from library and load case | >= 1.5 | FAIL | BR14 |
| BR-02 | Seat diameter in the right band | bore/shaft vs selection S2.3 by load case and material | in band | FAIL | BR3-BR6 |
| BR-03 | Interference not too big | interference / d | <= 0.001 | FAIL | BR4 |
| BR-04 | Shoulder heights | shaft and housing shoulder vs S2.4 or estimate | within | FAIL | BR9-BR13 |
| BR-05 | Seat fillet under bearing corner | seat fillet R | <= ra_max | FAIL | BR9 |
| BR-06 | Seat length | seat length / bearing width | >= 1.0 | REVIEW | BR9 |
| BR-07 | Thin-section in Al/Mg has clamp or liner | KA/KB/KC/X bearing in Al/Mg seat without clamp ring | none | FAIL | BR15 |
| BR-08 | One locating bearing per shaft | count bearings axially fixed both ways | 1 | REVIEW | BR9 |
| BR-09 | Ring groove clears edge | groove to shaft end / step | >= 3x groove depth | REVIEW | PT17 |
| BR-10 | Pressed bearing has lead-in | bore entry chamfer | S9.2 | REVIEW | FC36 |

## Fasteners (host: quality.py)
| ID | Rule | Geometry test | Threshold | Gate | Source |
|---|---|---|---|---|---|
| FA-01 | Thread engagement | tapped depth vs material table S3.2 | >= value | FAIL | FA5 |
| FA-02 | Screw doesn't bottom | screw tip to hole bottom | >= 0.06 (gen) | FAIL | FA6 |
| FA-03 | Blind tap drill depth | drill depth past thread | >= 3 pitches | REVIEW | FA6 |
| FA-04 | Wall around tapped/clear hole | edge to hole wall | >= 0.5 d (1.0 d cast/printed, gen) | FAIL | FA5 |
| FA-05 | Hole sizes from table | hole dia vs S3.1 tap/close/free | match | FAIL | FA1 |
| FA-06 | Head pressure | clamp load / head bearing area vs p_G | <= p_G | REVIEW | FA20 |
| FA-07 | Hardened washer in Mg / cast Al | SHCS into or on Mg or cast Al without washer | none | FAIL | FA20 |
| FA-08 | Heat-set boss | boss OD and depth vs S3.5 | >= value | FAIL | FA10-FA12 |
| FA-09 | Heli-Coil depth | tapped depth vs coil length + 1 pitch | >= | FAIL | FA13 |
| FA-10 | PEM sheet thickness, edge, hardness | sheet t, edge distance, alloy vs S3.5 | meets | FAIL | FA14-FA16 |
| FA-11 | Dowel engagement | engagement each side | >= 1.5 d | REVIEW | FA17 |
| FA-12 | Spring pin ratio | pin dia / shaft dia, hub wall | <= 1/3, >= 1.5x pin | FAIL | FA19 |
| FA-13 | No split lock washers | BOM contains split lock washer | 0 | FAIL | FA8 |
| FA-14 | Screw count per joint size | distinct screw sizes in assembly | <= 3 (house) | REVIEW | FC29 |

## Power transmission (host: gears.py, quality.py)
| ID | Rule | Geometry test | Threshold | Gate | Source |
|---|---|---|---|---|---|
| PT-01 | No undercut | teeth vs min for PA, or profile shift set | >= 17 (20 deg), 32 (14.5) | FAIL | PT1 |
| PT-02 | Face width | face / circular pitch | 3-5 (FRC Al light 2.5 ok) | REVIEW | PT2 |
| PT-03 | Rim under root | rim thickness / whole depth | >= 1.2 | FAIL | PT2 |
| PT-04 | Centre distance | CD vs (N1+N2)/(2 DP) + running offset | +0.0015 to +0.003 | FAIL | FC5 |
| PT-05 | Mesh pair matches | DP and PA equal on both gears | equal | FAIL | FC5 |
| PT-06 | Planetary assembles | (Zs + Zr) / n integer; Zr = Zs + 2Zp; neighbour clearance | yes | FAIL | PT6 |
| PT-07 | Lewis/AGMA bending margin | sigma vs St with Ko 1.5-1.75 | SF >= 1.2 | REVIEW | PT3 |
| PT-08 | Belt teeth in mesh | floor(N x wrap / 360) small pulley | >= 6 | FAIL | PT8 |
| PT-09 | Pulley minimum teeth | small pulley teeth vs S5.1 | >= min | FAIL | PT10 |
| PT-10 | Flanges | C >= 8 x small PD and no flange on both | flange both pulleys | REVIEW | PT9 |
| PT-11 | Idler size | flat idler OD vs small pulley PD | >= | REVIEW | PT9 |
| PT-12 | Chain wrap and length | wrap on small sprocket, link count even, C 30-50 pitches | >= 120 deg, even | FAIL | PT12 |
| PT-13 | Shaft slope at bearings and gears | slope from strength.py | S6.2 limits | REVIEW | PT17 |
| PT-14 | Shaft shoulder fillet | shoulder fillet r / d | >= 0.02 (and <= bearing ra_max) | REVIEW | PT17 |
| PT-15 | Torque path not set screw only | hub torque path = set screw only | none | FAIL | PT16 |
| PT-16 | Key size | key vs shaft size table S6.1 | match | FAIL | PT14 |
| PT-17 | Spring index, solid height, arbor | index 4-12, travel <= 80% to solid, arbor <= 90% wound ID | within | REVIEW | PT20-PT22 |
| PT-18 | O-ring gland | squeeze, fill, stretch vs S8.1 | within | FAIL | PT24-PT26 |

## Assembly, service and FRC interfaces (host: new assembly.py; dfm.py for hole grid)
| ID | Rule | Geometry test | Threshold | Gate | Source |
|---|---|---|---|---|---|
| FC-01 | #10 holes on the 0.5 grid where it mounts to tube | hole centres vs 0.5 grid from tube end/edge | on grid | REVIEW | FC1 |
| FC-02 | Stock spacer lengths | spacer length in 1/8 steps (hex 1/16) | stock | REVIEW | FC3 |
| FC-03 | Hex bore size | hex AF bore | 0.501-0.505 (1/2), 0.376-0.380 (3/8) | FAIL | FC2 |
| FC-04 | COTS bearing bores | bore matches FR8 1.125 / FR6 0.875 / X 4.0 with S2.3 band | match | FAIL | FC2b |
| FC-05 | Motor face | pilot 0.750 + clearance, #10-32 on 2.000 (X60, NEO) or 1.375 (X44), counterbore clears shaft | match vendor STEP | FAIL | FC7 |
| FC-06 | Tool access | sweep S9.1 volume from each screw head along its axis | no collision | FAIL | FC31 |
| FC-07 | Flip test | count assembly direction changes in insertion order | <= 1 per subassembly (gen) | REVIEW | FC33 |
| FC-08 | Insertion vector clear | each part's insertion path free of other parts | clear | FAIL | FC34 |
| FC-09 | Lead-in chamfers | entry chamfer on pressed and slip mates vs S9.2 | present | REVIEW | FC36 |
| FC-10 | Wear items removable | belt, wheel, tread, bearing removed along a clear path without removing more than 2 other parts | <= 2 parts | FAIL | FC28 |
| FC-11 | Axial end play | sum of axial stack (worst-case) at each shaft | 0.005-0.030 | FAIL | FC35 |
| FC-12 | Poka-yoke | symmetric-looking part that only fits one way has a key or is truly symmetric | yes | REVIEW | FC33 |
| FC-13 | Finger room for hand-placed nuts | opening around nut | >= 1.25 | REVIEW | FC28b |

## Not geometry (print as advice, no check)
Loctite grade by joint (S3.4); torque value by screw (S3.3); bearing grease and seal choice (S8.2); CMF choice (S1.1).
