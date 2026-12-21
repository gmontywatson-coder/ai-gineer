# Selection tables: design-and-elements (Dec 17 2026)

Pick-the-right-thing tables for rules.md. Inches unless a part is metric. Tags in sources.md; (gen) = unconfirmed
starting value; (house) = an example house style. Store vendor-specific values (insert holes, bearing lands) per part
number in the library, not as one global number.

---------------------------------------------------------------------------------------------------
## S1. Finish, colour and marking (industrial design)

### S1.1 Finish by material [ID21-ID28][ID41][ID43]
| Material / process | Default finish (house) | Thickness | Mask or size for it |
|---|---|---|---|
| 7075 / 6061 machined | glass bead #70-100, then Type II anodize black or clear | 0.0002-0.0012, ~half growth | threads, bearing seats, O-ring grooves, datum faces; faces needing < 32 Ra not blasted |
| Al wear faces | Type III hard anodize | 0.0005-0.002, darker, poor dye | size fits after coat |
| Mg AZ91D die cast | degrease, deburr, powder coat dark grey/black | 0.002-0.003 (to 0.006) | bores, threads, datum and mating faces; machined fits after coat |
| Ti LPBF | bead blast, leave grey (hero); PVD TiAlN if dark wanted | PVD 0.000004-0.0004 | machined seats |
| PA12 SLS (Fuse 1) | media blast, tumble, dye black; vapor smooth for gloss | negligible | bearing seats sized after tumble |
| Printed or plastic, hard wear | Cerakote | 0.0002-0.002 (sources differ) | threads optional |
| Steel shafts, pins | black oxide or as ground (gen) | ~0 | |

### S1.2 Choosing an edge treatment [ID1][ID6][ID11][ID12]
| Situation | Use |
|---|---|
| 3-axis machined edge, any | chamfer (house 0.03 visible, 0.02 hidden) |
| Handled or hero machined edge | fillet at a stock corner-rounder radius (1/32, 1/16, 1/8, 3/16, 1/4) |
| Printed or cast exterior blend, visible | Onshape Curvature fillet (G2) or Conic Rho 0.4-0.5 |
| Under R0.06 | circular, G2 not visible |
| Part inspected by radius / drawing callout | circular only (conic and curvature are splines) |

### S1.3 Marking method [ID29-ID34]
| Method | Minimums | Best for |
|---|---|---|
| Laser mark after anodize | flat face, no depth | part numbers, zero marks, cheapest |
| CNC engrave (recessed) | stroke 0.018 soft / 0.033 hard, 0.012 deep | logos on hero parts |
| Engrave and fill | 0.015 deep, stroke 0.030, spacing 0.025 | high-contrast labels |
| Cast / molded raised | 0.02 high, bold sans, not on rib tops | Mg housings |
| SLS | stroke 0.017, depth 0.016-0.020, up-facing | printed covers |
| FDM | stroke 0.033, height 0.06 (0.07-0.08 vertical) | prototypes |

### S1.4 Lightening pattern [ID35][ID36] (house values for 7075)
| Load | Pattern | Web | Corner R | Floor |
|---|---|---|---|---|
| Plate, loads in several directions | isogrid (triangles) | one value 0.080-0.125 | one value, >= depth/3 (0.0625 or 0.125) | 0.040 min or through |
| Beam, one load direction | orthogrid / rectangles | same | same | same |
| Around bores and holes | constant boss ring, pockets offset from it | ring >= web | | |
| Outer border | band 1.5x web | | | |

---------------------------------------------------------------------------------------------------
## S2. Bearings

### S2.1 Type [BR9][BR10][BR15][BR17][FC11]
| Type | Use for | Avoid when |
|---|---|---|
| Deep groove (R8, 6800, FR8 flanged) | radial + light thrust both ways; default | big moment on one bearing |
| Angular contact | combined load, stiffness; opposed pairs | no way to set preload |
| 4-point X thin-section (Kaydon KA..XP0, TTB 4 x 3.5 x 0.25) | one bearing for radial + thrust + moment (azimuth) | two on one shaft; mostly radial at speed |
| Radial thin-section C-type | radial, some thrust | moment from one bearing |
| Tapered roller | heavy adjustable combined load | light FRC loads (bulky) |
| Needle (HK drawn cup) | high radial in small radial space | soft shafts without an inner ring |
| Bushing (iglidur, SAE 841 bronze, PTFE) | slow pivots, oscillation, dirt | continuous speed (check PV) |
| Thrust washer/bearing + radial bearing | FRC axial load (instead of tapered) [FC11] | |

### S2.2 Fit by load case [BR1][BR3][BR4]
| Case | Example | Shaft | Housing |
|---|---|---|---|
| Inner turns with load | gearbox shaft, driven axle | j5 light / k5 normal / m5 shock | H7, J7 or K7 |
| Outer turns, inner fixed | wheel, pulley or idler on dead axle, planet on pin | g6 or h6 | M7 light / N7 normal / P7 shock |
| Indeterminate load, heavy vibration | swerve wheel taking impacts | interference | interference, C3 clearance |
| Precision, light | encoder shaft | h5 / j5 | J6 / K6 |
| Pure thrust | thrust collar | j6 | H8 |
| Thin-section in Al or Mg | azimuth ring | line-to-line + clamp | line-to-line + clamp, or steel/Ti liner |
| Printed housing | SLS, FDM | as above | slip +0.001 to +0.003 (SLS after coupon), clamp or flange |

### S2.3 Ready-to-use inch bands vs nominal, on diameter (replace standards.FITS) [BR5][BR6]
| Fit | Size | Band |
|---|---|---|
| Housing, stationary outer, Al | OD <= 1.2 | -0.0005 / -0.0002 |
| Housing, stationary outer, Al | OD 1.2-2.0 | -0.0006 / -0.0002 |
| Housing, rotating outer, Al | OD <= 1.2 | -0.0010 / -0.0004 |
| Housing, rotating outer, Al | OD 1.2-2.0 | -0.0012 / -0.0005 |
| Housing slip (floating, H6) | 0.7-1.2 | 0 / +0.0005 (H7 0/+0.0008 if the shop can't hold H6) |
| Shaft slip (g6) | 0.4-1.2 | -0.0006 / -0.0002 |
| Shaft press (k5) | <= 0.7 | +0.00005 / +0.00035 |
| Shaft press (k5) | 0.7-1.2 | +0.0001 / +0.0004 |
| Shaft press, shock (m5) | 0.4-1.2 | +0.0003 / +0.0006 |
ABEC 1 rings: bore and OD 0 / -0.0003 up to 0.71, 0 / -0.0004 to 1.18 (OD -0.00035), 0 / -0.00045 to 1.97 [BR6].
Worked R8 (0.500 x 1.125): k5 shaft 0.00004-0.00065 tight; H7 housing 0-0.0012 loose; N7 housing 0.0011 tight to
0.00007 loose [BR5]. Thermal: Al vs steel ring loses about 0.00037 at 1.125 OD and 0.0012 at 3.5 OD per 50 F (gen).

### S2.4 Shoulders and lands [BR9][BR10][BR12][BR13]
| Bearing | Shaft shoulder | Housing shoulder | Max seat fillet |
|---|---|---|---|
| 608 (8x22x7 mm) | >= 0.394 | <= 0.787 | 0.012 |
| 6008 (40x68x15 mm) | 1.77-1.87 | <= 2.48 | 0.039 |
| KA030XP0 (3.000 x 3.500) | <= L1 3.188 | >= L2 3.313 | 0.025 |
| KB030 (3.000 x 3.625) | <= 3.234 | >= 3.391 | 0.032 |
| KA040 (4.000 x 4.500) | <= 4.188 | >= 4.313 | |
| KC040 (4.000 x 4.750) | <= 4.281 | >= 4.469 | 0.040 |
| No table (estimate) | d + 0.15 to 0.27 (D - d) | <= D - 0.15 (D - d) | 0.012 (bore < 0.5), 0.016 (R8-R12) |

### S2.5 Retaining compounds [BR18][BR19]
| Grade | Gap | Shear | Use |
|---|---|---|---|
| 641 | <= 0.006-0.008 | ~940-1,700 psi | slip outer ring in Al/Mg that must come out |
| 609 | <= 0.006 | ~2,300 psi | augment a press fit |
| 648 | <= 0.006 | ~3,600-3,900 psi | never removed (heat ~480 F to remove) |
| 638 | 0.006-0.010 | ~3,600-4,500 psi | larger gaps, slightly oily |
| 660 | 0.010-0.020 | | worn seats |

### S2.6 Static safety s0 = C0/P0 [BR14]
Smooth known load 0.5-2 (by allowed deformation); uncertain or peak load >= 1.5 (>= 2 quiet); FRC impact default
>= 1.5 on peak, never under 1.

---------------------------------------------------------------------------------------------------
## S3. Fasteners

### S3.1 Holes [FA1][FA2] (loose = gen)
| Size | Tap (75%) | Close | Free | Loose |
|---|---|---|---|---|
| #2-56 | 0.0700 | 0.0890 | 0.0960 | 0.104 |
| #4-40 | 0.0890 | 0.1160 | 0.1285 | 0.144 |
| #6-32 | 0.1065 | 0.1440 | 0.1495 | 0.170 |
| #8-32 | 0.1360 | 0.1695 | 0.1770 | 0.196 |
| #10-24 | 0.1495 | 0.1960 | 0.2010 | 0.221 |
| #10-32 | 0.1590 | 0.1960 | 0.2010 | 0.221 |
| 1/4-20 | 0.2010 | 0.2570 | 0.2660 | 0.281 |
| M3 | 2.5 mm | 3.2 | 3.4 | 3.6 |
| M4 | 3.3 | 4.3 | 4.5 | 4.8 |
| M5 | 4.2 | 5.3 | 5.5 | 5.8 |
| M6 | 5.0 | 6.4 | 6.6 | 7.0 |

### S3.2 Engagement and counterbores [FA5][FA6][FC29][FC30]
| Into | Engagement |
|---|---|
| Steel | 1 d |
| Aluminum | about 2 d per [FA5]; 1.5 d is common in 7075. The project picks one. |
| Magnesium | 2-2.5 d or Heli-Coil (gen) |
| Plastic | insert; direct thread-forming >= 2.5 d only if unavoidable (gen) |
| Nut | full nut + 1-2 threads out, >= 3-4 threads engaged |
| Counterbore #10 SHCS | 0.375 dia (0.40 with coating, gen) x 0.190 deep (+0.010-0.020 house so the head sits below) |
| Counterbore 1/4 SHCS | 0.438 x 0.250 |
| Counterbore #8 SHCS | 0.312 x 0.164 |

### S3.3 Torque, alloy steel SHCS (A574) at 75% proof [FA3][FA4]
| Size | Clamp lb | Dry in-lb | Lubed in-lb | BHCS/FHCS dry (~0.54x, derived) |
|---|---|---|---|---|
| #4-40 | 633 | 14 | 11 | 8 |
| #6-32 | 954 | 26 | 20 | 14 |
| #8-32 | 1,471 | 48 | 36 | 26 |
| #10-24 | 1,841 | 70 | 52 | 38 |
| #10-32 | 2,099 | 80 | 60 | 43 |
| 1/4-20 | 3,341 | 167 | 125 | 90 |
Metric 12.9 SHCS: M3 19, M4 41, M5 85, M6 140, M8 350 in-lb [FA4]. Into Al under 2 d or into Mg: about 25-30% less (gen).
Head pressure limit p_G (use 70% if no marking allowed) [FA20]: 6061 52 ksi, 7075 78, cast Al 43, AZ91 41, Ti64 194.

### S3.4 Locking [FA7][FA8][FA9]
| Need | Use |
|---|---|
| Steel screw into Al or Mg, serviced | Loctite 243 (no primer, oil tolerant) |
| #6 and smaller, adjusters | 222 |
| Never serviced studs, pressed pins | 262/263 |
| Already assembled / set screws | 290 wicking |
| Screw into or through plastic | 425 (never 2xx anaerobics) |
| Free-spinning pivot bolt | nylon insert lock nut |
| Hot or high vibration, reusable | Nord-Lock on a hardened washer |
| Critical, inspected | safety wire or cotter |
| Never | split lock washers |

### S3.5 Inserts [FA10-FA16] (always confirm against the chosen part number)
| Thread | Heat-set hole (Xometry / Albany) | Min boss OD | Heli-Coil tap | Min tapped depth, 2d coil |
|---|---|---|---|---|
| #4-40 | 0.156 / 0.129 | 0.250 | #31 | |
| #6-32 | 0.188 / 0.166 | 0.312 | #25 | |
| #8-32 | 0.219 / 0.196 | 0.375 | 11/64 | |
| #10-24 / #10-32 | 0.250 / 0.213 | 0.406 | 13/64 / #21 | 0.41 (#10-32) |
| 1/4-20 | 0.313 / 0.323 | 0.531 | 17/64 | 0.55 |
| M3 | 4.0 mm | 6.5 mm | 3.1 mm | |
| M4 | 5.6 / 5.3 mm | 8.5 mm | 4.1 mm | |
| M5 | 6.4 mm | 10.0 mm | 5.2 mm | 10.8 mm |
Heat-set hole depth = insert length + 0.04 (gen). FDM bosses 1.5-2x insert OD, 3+ perimeters (gen).
PEM nuts: S/CLS #4-40 to #8-32 need 0.030 sheet, CLA 0.040; hole +0.003/-0; edge distance 0.19-0.34 by size; sheet
hardness S <= HRB 80 (6061-T6 ~60 ok, 7075-T6 ~87 too hard: use SP or rivet nuts) [FA14-FA16].

### S3.6 Pins [FA17-FA19]
| Pin | Press hole | Slip hole |
|---|---|---|
| 1/8 dowel | 0.1245 | 0.1265 |
| 3/16 dowel | 0.1870 | 0.1895 |
| 1/4 dowel | 0.2495 | 0.2520 |
All +/-0.0005, reamed. Press interference in steel/Al 0.0005-0.002. Spring pins: drilled hole, pin <= d/3, hub wall
>= 1.5x pin, 3/32 standard duty about 775 lb double shear [PT28].

---------------------------------------------------------------------------------------------------
## S4. Gears

### S4.1 Pitch data [PT2]
| Pitch | Module | Circ. pitch | Addendum | Whole depth | Min rim (1.2 ht) | Face 3p-5p |
|---|---|---|---|---|---|---|
| 16 DP | 1.588 | 0.196 | 0.0625 | 0.141 | 0.169 | 0.59-0.98 |
| 20 DP | 1.270 | 0.157 | 0.050 | 0.1125 | 0.135 | 0.47-0.79 |
| 24 DP | 1.058 | 0.131 | 0.0417 | 0.094 | 0.113 | 0.39-0.65 |
| 32 DP | 0.794 | 0.098 | 0.031 | 0.070 | 0.084 | 0.29-0.49 |
| m 1.25 | 1.25 | 0.155 | 0.049 | 0.111 | 0.133 | 0.46-0.77 |
| m 1.0 | 1.00 | 0.124 | 0.039 | 0.089 | 0.106 | 0.37-0.62 |
Min teeth without undercut: 32 (14.5), 17 (20), 12 (25) [PT1]. Lewis Y (20 deg): 12 .245, 14 .277, 16 .296, 18 .309,
20 .322, 24 .337, 30 .359, 50 .409, 100 .447 [PT3].

### S4.2 Material allowables [PT3][PT5] (gen where marked)
| Material | Bending St (psi) | Contact Sc (psi) |
|---|---|---|
| 4140 through-hardened, grade 1 | 77.3 HB + 12,800 (~36k at 300 HB, ~44k at 400 HB) | 322 HB + 29,100 |
| Carburized grade 1/2/3 | 55k / 65k / 75k | 180k / 225k / 275k |
| 7075-T6 | ~15-20k, limited life (gen) | low, wears vs steel |
| Ti-6Al-4V LPBF | ~25-35k as built, ~2x HIP + machined root (gen) | galls on Ti |
| Nylon / glass-filled | 6k / 12k | |
| Acetal / glass-filled | 5k / 7k | |
| PA12 SLS | ~2-3k (gen) | |
Overload Ko: uniform 1.00, moderate shock 1.25, heavy 1.75; FRC wheel impacts 1.5-1.75 [PT3].

### S4.3 COTS gear lines [FC5]
| Line | PA | Face | Notes |
|---|---|---|---|
| WCP / VEXpro 20 DP | 14.5 | 3/8 (0.500 overall on hex bores) | Al 1/2 hex 18-84 T even, 3/8 hex 14-52, steel 18-38; pocketed web 0.090 |
| WCP SplineXS pinions | 14.5 | 3/4 (1/2 to 24 T) | 8-16 T |
| 32 DP | 20 | 7/16 (0.5 overall) | |
| 10 DP | | | heavy arm pinions, racks 35.5 long |
| WCP bevels | | | 12 DP 15/30/45 T; m 1.25 and 1.5 45 T on 1.125 round bore |

---------------------------------------------------------------------------------------------------
## S5. Belts and chain

### S5.1 Belt profile and size [PT8][PT10][FC9][FC11]
| Profile | Small pulley min | Notes |
|---|---|---|
| HTD 5 mm, 9/15 mm | ~14 T practical (gen); 24+ T for belt life [FC11] | FRC standard; 9 mm ~600 lbf, 15 mm ~1,100 lbf tensile [FC11] |
| GT2 3 mm | 16 T (Gates stock) | light first stages |
| GT2 2 mm | 12 T | |
| 5MGT | 18 T | rates above HTD 5 at the same width (HTD ~0.6-0.8x, gen) |
Gates rated torque at 10 rpm, base width, lb-in [PT10]: GT2 3 mm 6 mm: 18 T 16.3, 20 T 18.5, 24 T 22.9. GT3 3 mm 6 mm:
18 T 21.3, 24 T 29.8. GT3 5 mm 15 mm: 18 T 101.5, 20 T 120.8, 24 T 159.2. Width factors GT2 3 mm 6/9/12/15 mm =
1.0/1.5/2.0/2.5; 5 mm 9/15/20/25 mm = 0.60/1.00/1.33/1.67. Ratings fall with rpm.
Geometry: L = 2C + pi (D + d)/2 + (D - d)^2/(4C); wrap = 180 - 2 asin((D - d)/(2C)); teeth in mesh = floor(N x wrap/360).

### S5.2 Chain [PT11][PT12][PT13][FC11]
| Chain | Pitch | Roller | Avg tensile (brand varies) | Working load |
|---|---|---|---|---|
| #25 | 0.250 | 0.130 | 780-1,050 | ~137 |
| #35 | 0.375 | 0.200 | 1,760-2,100 | ~263 |
Sprocket PD = p / sin(180/N). Multi-strand 1.7x (2 rows), 2.5x (3). Links L = 2C/p + (N1+N2)/2 + p (N2-N1)^2/(4 pi^2 C),
rounded up to even.

### S5.3 Which drive (gen)
| Situation | Pick |
|---|---|
| Motor first stage, short C | spur gears, unless the project chooses a belt or chain |
| Long C, light-to-moderate torque, no slop allowed | GT/HTD belt, 15 mm if it sees stall torque |
| Long C, high torque after reduction, tensioner room | #25 or #35 chain |
| Right angle | bevel (shimmed) or face gear; worm only if self-locking wanted and verified |
| Large ratio in small volume | planetary |

---------------------------------------------------------------------------------------------------
## S6. Shafts and torque transfer

### S6.1 Torque path [PT14][PT15][PT16][PT28][FC2]
| Interface | Use | Notes |
|---|---|---|
| Integral (gear on shaft) | highest, fewest parts | WCP X2 does it |
| Involute spline (B92.1, SplineXS 8 mm 15 T 0.5 m) | motor shafts, high torque, self-centring | engagement 0.75-1.25x PD (gen) |
| Hex 1/2, 3/8; rounded hex | FRC standard | bore 0.501-0.505 AF |
| Square key | round shafts | 5/16-7/16 shaft: 3/32 key; 7/16-9/16: 1/8; 9/16-7/8: 3/16; 7/8-1 1/4: 1/4; 1 1/4-1 3/8: 5/16 |
| Clamp hub / two-piece collar | position + moderate torque | clamp on a round |
| Cross pin | light torque | pin <= 0.25-0.33 d; torque = double shear x r |
| Set screw (screw ~ d/2) | location only | 2 in line ~2x, 60 deg ~1.75x; never the only drive path |

### S6.2 Limits [PT17]
| Item | Limit |
|---|---|
| Deep-groove bearing slope | 0.001-0.003 rad (target < 0.001) |
| Uncrowned spur gear slope | 0.0005 rad |
| Mesh deflection P < 10 / 11-19 / 20-50 | 0.010 / 0.005 / 0.003 |
| First critical speed | >= 2x running (Nc ~ 187.7/sqrt(static deflection) rpm, gen) |
| Kt: sharp shoulder / rounded (r/d 0.1) / ring groove | 2.7 / 1.7 / 5.0 bending |
| Ring groove edge margin | >= 3x groove depth |

---------------------------------------------------------------------------------------------------
## S7. Springs [PT20-PT23] (gen where marked)
| Need | Pick |
|---|---|
| Push, short travel, guided | compression, music wire, index 5-10 |
| Corrosion | 302/17-7 PH stainless (10-15% weaker) |
| Shock, high stress | chrome silicon |
| Bearing preload, soak up stack | wave spring (single turn light, nested heavier) on the slip outer ring |
| Rotating return (latch, pawl) | torsion, winds closed, arbor <= 90% wound ID |
| Indexing | ball or spring plunger (0.5-2 lb light, 5-20 lb heavy), 90-120 deg notch, hard insert |
| Repeated pull | avoid extension hooks; constant force or compression-in-tension |
Ends: open Na, open ground Na+1, closed Na+2 coils; pitch <= OD; squareness 3 deg.

---------------------------------------------------------------------------------------------------
## S8. Seals [PT24-PT27]

### S8.1 O-ring
| Application | Squeeze | Finish (Ra uin) |
|---|---|---|
| Static face | 20-30% | <= 32 (liquid), <= 16 (gas) |
| Static radial | 18-25% | same |
| Reciprocating | 10-20% | 8-16 |
| Rotary | 0-10%, < 1,500 ft/min | 8-16 |
Fill ~75% (<= 85%), stretch 0-5%, 70-80 Shore A. AS568 cross-sections: -0xx 0.070, -1xx 0.103, -2xx 0.139, -3xx 0.210,
-4xx 0.275. Face gland starting values (gen, check Parker): 0.070 CS 0.050-0.054 deep x ~0.10 wide; 0.103 0.074-0.080 x
~0.14; 0.139 0.101-0.107 x ~0.18.

### S8.2 Protection level
| Threat | Use |
|---|---|
| Carpet fuzz, chips (FRC) | 2RS bearings, covers within 1 in of carpet, labyrinth 2-3 turns 0.010-0.030 gaps (~IP5X) |
| Grease to hold in printed/cast housing | O-ring at the split, V-ring at the shaft |
| Oil-filled gearbox | lip seals on plunge-ground shafts |
IP digits: solids 4 = 1 mm, 5 dust protected, 6 dust tight; water 4 splash, 5 jets, 6 strong jets, 7 immersion [PT27].

---------------------------------------------------------------------------------------------------
## S9. Assembly and service

### S9.1 Tool access volumes to model [FC31][FC32] (gen unless tagged)
| Tool | Clear volume |
|---|---|
| 5/32 key straight, #10 SHCS | cylinder 0.35 dia, 2.0 long above head, 1.5 radius swing at the top |
| 5/32 ball end | cone 25 deg half-angle, 3.0 long [FC31] |
| 1/8 key, #10 BHCS | cylinder 0.30 dia, 2.0 long |
| T-handle / driver | cylinder 1.0 dia, 4.0 long |
| 3/8 open end on #10 nut | nut centre to wall >= 0.42, 60 deg swing [FC32] |
| 1/4 drive socket on 3/8 nut | cylinder 0.55 dia, 1.0 long |
| Finger | 1.25 opening (1.5 gloved) [FC28b] |
Key sizes: #8 SHCS 9/64, #10 SHCS 5/32, #10 BHCS 1/8, 1/4 SHCS 3/16; long-arm keys 1/8 3.94, 5/32 4.44, 3/16 4.69 long.

### S9.2 Lead-ins [FC36] (gen where marked)
| Feature | Chamfer |
|---|---|
| Bore receiving a pressed bearing or bushing (Al) | 45 deg, 0.015-0.030 |
| Pressed shaft or part | 30-45 deg, 0.010-0.020, edge R 0.003-0.008 |
| Pilot step on pressed part | OD - 0.002 to 0.004, 0.125-0.156 long |
| Slip pilot, tab, dowel (gen) | 0.02-0.06 x 45 |
| Hex or spline bore (gen) | 0.02 x 45 |

### S9.3 Fastener choice for a service item [FC28]
quick release > latch > captive screw > screw into tapped hole or captured nut > loose nut and bolt.

---------------------------------------------------------------------------------------------------
## S10. FRC COTS interfaces [FC1-FC24]
| Interface | Numbers |
|---|---|
| Screw | #10-32 everywhere (REV ION all hardware; SDS, WCP, Kraken faces) |
| Hole grid | 0.5 pitch #10 clearance; REV MAX pattern every 2.0; tube hole centres >= 0.20 from edge |
| Tube | 1x1 and 2x1, 0.0625 (light) / 0.125 (module or bracket bearing on the wall) |
| Spacers | #10: 0.375 OD x 0.196 ID, 1/8 steps to 3; hex spacers 1/16, 1/8, 1/4, 1/2 |
| Standoffs | 3/8 hex 2-8; 1/2 rounded hex 2.5-4.5; both tapped #10-32 |
| Shafts | 1/2 hex (bore 0.501-0.505 AF); rounded hex 13.75 mm round bearing bore; 3/8 hex; SplineXS 8 mm 15 T 0.5 m, 1.250 long, #10-32 end tap |
| Bearings | FR8 1.125 OD x 1/2 (hex or round); FR6 0.875 x 3/8; FR6 hex in 1.125 OD; R188 0.250 x 0.500; X-contact 4.0 x 3.5 x 0.25 |
| Gears | 20 DP 14.5 deg; C = (N1 + N2)/(2 DP) + 0.0015 to 0.003. The SPEC names the extra. |
| Belts | HTD 5 mm 9/15 mm, GT2 3 mm 9 mm; named e.g. 1500-5M-09 |
| Chain | #25 default, #35 heavy |
| Kraken X60 | 60 mm body, #10-32 on 2.000 BC, 0.750 pilot 0.1875 proud, SplineXS |
| Kraken X44 | 44 mm body, #10-32 on 1.375 BC, same pilot |
| NEO | 4x #10-32, 2.00 BC (unlabelled drawing dim), 0.750 pilot, 8 mm keyed |
| Hub bolt circle | AndyMark/MotionX 1.875 BC (#8-32 on MotionX) and 2.0 BC (#10-32) |
| Swerve class | SDS MK4i 4 x 1.5 wheel, 2x1 rail mount; MK5i #10-32 on 0.5 grid, ~6.1 lb ready; WCP X2 4 x 2 wheel, 3.5 ID X-contact, 88 T steer gear; REV MAXSwerve 3 in wheel, 5.24 square |
| Wheels | 4.0 swerve default; 3.0 MAXSwerve |
Unverified (see sources.md): Kraken hole count, NEO BC label, MAXTube 2x1 standard wall, MK5i wheel width.
