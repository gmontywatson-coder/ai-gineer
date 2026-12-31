# PG23-5: build report

- Parts: 44; mass 1.1496 lb; CG [0.0, 0.0003, 1.0654]
- Extents x [-1.275, 1.275], y [-1.275, 1.275], z [-0.38, 3.22] (top 3.22)
- Check: clean (rule 0.10 moving, nominal and worst case; full check of every pair and part, as every export does)
- Part quality: clean
- Build: parts from cache: 6 loaded in 0.0 s, 19 built in 55.7 s; STEP files written 44 of 44 (unchanged parts keep their file)
- Changed since last drop: M-01 Motor body 23HS30-2804S space claim_SC, M-01s Motor shaft 1/4 D space claim_SC, H-01 Ribbed housing_AL, H-02 Motor pilot ring_AL, R-01 Ring gear 72T 36DP internal_FE, S-01 Sun pinion 18T 36DP_FE, P-01a Planet gear 27T 36DP_FE, P-02a1 R188-2RS outer race_FE, P-02a1-in R188-2RS inner race_FE, P-02a1-ring R188-2RS ball band_FE, P-02a2 R188-2RS outer race_FE, P-02a2-in R188-2RS inner race_FE, P-02a2-ring R188-2RS ball band_FE, P-01b Planet gear 27T 36DP_FE, P-02b1 R188-2RS outer race_FE, P-02b1-in R188-2RS inner race_FE, P-02b1-ring R188-2RS ball band_FE, P-02b2 R188-2RS outer race_FE, P-02b2-in R188-2RS inner race_FE, P-02b2-ring R188-2RS ball band_FE, P-01c Planet gear 27T 36DP_FE, P-02c1 R188-2RS outer race_FE, P-02c1-in R188-2RS inner race_FE, P-02c1-ring R188-2RS ball band_FE, P-02c2 R188-2RS outer race_FE, P-02c2-in R188-2RS inner race_FE, P-02c2-ring R188-2RS ball band_FE, C-01 Carrier and output shaft_FE, C-02a Planet pin_FE, C-02b Planet pin_FE, C-02c Planet pin_FE, C-04a R8-2RS lower outer race_FE, C-04a-in R8-2RS lower inner race_FE, C-04a-ring R8-2RS lower ball band_FE, C-04b R8-2RS upper outer race_FE, C-04b-in R8-2RS upper inner race_FE, C-04b-ring R8-2RS upper ball band_FE, C-05 Retaining ring SH-50_FE, C-06 Shim 1/2 x 3/4 x 0.012_FE, C-07 Key 1/8 x 1/8 x 3/4_FE, B-01a Screw #10-32 x 1/2 SHCS_FE, B-01b Screw #10-32 x 1/2 SHCS_FE, B-01c Screw #10-32 x 1/2 SHCS_FE, B-01d Screw #10-32 x 1/2 SHCS_FE
- Removed since last drop: none


For your review (not failures; you decide):
- ALLOWED PAIRS: these overlap in the model and are allowed to; each should be a press fit, a thread or a stand-in you meant: H-01 / B-01a 0.0025 in^3 (9% of the smaller); H-01 / B-01b 0.0025 in^3 (9% of the smaller); H-01 / B-01c 0.0025 in^3 (9% of the smaller); H-01 / B-01d 0.0025 in^3 (9% of the smaller); P-01a / P-02a1 5.6e-05 in^3 (1% of the smaller); P-01a / P-02a2 5.6e-05 in^3 (1% of the smaller); P-01b / P-02b1 5.6e-05 in^3 (1% of the smaller); P-01b / P-02b2 5.6e-05 in^3 (1% of the smaller); P-01c / P-02c1 5.6e-05 in^3 (1% of the smaller); P-01c / P-02c2 5.6e-05 in^3 (1% of the smaller); C-01 / C-02a 6.1e-05 in^3 (0% of the smaller); C-01 / C-02b 6.1e-05 in^3 (0% of the smaller); C-01 / C-02c 6.1e-05 in^3 (0% of the smaller); C-01 / C-04a-in 3.4e-05 in^3 (0% of the smaller)
- H-01: radii 0.085 and 0.120 are within 30% of each other: pick one
- S-01: safety factor 1.52 (between 1 and 2): sometimes fine, decide on the load case
- P-01a: safety factor 1.52 (between 1 and 2): sometimes fine, decide on the load case
- P-01b: safety factor 1.52 (between 1 and 2): sometimes fine, decide on the load case
- P-01c: safety factor 1.52 (between 1 and 2): sometimes fine, decide on the load case
- STACKS: gap left for the end-play shim: shaft shoulder to far wall of clip groove is held to +/-0.003 but the stack passes at the process's free +/-0.005. Loosen it
- JOINTS: output R8-2RS, upper: L10 200,195 h is 100x the need. A smaller, lighter bearing may do, unless the size is set by the shaft, stiffness or a static load; output R8-2RS, lower: L10 873,859 h is 437x the need. A smaller, lighter bearing may do, unless the size is set by the shaft, stiffness or a static load
- MESH: sun to planet a: tooth contact SF 1.52 (1 to 2); fine only if the load case is real; sun to planet b: tooth contact SF 1.52 (1 to 2); fine only if the load case is real; sun to planet c: tooth contact SF 1.52 (1 to 2); fine only if the load case is real
- ASSUMPTIONS: make_it_at_all: challenge, waiting on the user (STEPPERONLINE EG23-G5-D8: 5:1, 15 arcmin, 248 lbf-in, $34.09 each (their page, 2026-12-30). Differs: 14 mm output, 8 mm input, 1.89 lb); the build follows the given until then; turntable_load: open, waiting on the user (the real table weight and diameter; at 2x the side load the upper output bearing still has a static margin of 3.4; the teeth do not see it); the build follows the given until then

Functions (from the intake) and the parts that deliver them:
- F1 multiply the motor's torque 5:1 and drive the output shaft: S-01, P-01a, P-01b, P-01c, R-01, C-01: 18T sun, three 27T planets, fixed 72T ring: 1 + 72/18 = 5.000; the carrier is the output shaft
- F2 bolt to the face of a NEMA 23 motor and locate its shaft on the gear axis: H-01, H-02, B-01a, B-01b, B-01c, B-01d: 47.14 mm square of #10-32 threads; the pilot ring locates the motor's 1.500 register in the ring gear's own bore
- F3 carry the turntable's weight, side load and torque on the 1/2 in output shaft: C-01, C-04a, C-04b, C-05, H-01: two R8 bearings 0.713 apart carry side load and moment; weight goes clip, shim, upper bearing, housing rib
- F4 react the gear and motor torque into whatever the machine is bolted to: R-01, H-01: ring bond to barrel, sixteen ribs and the core to the output flange, which carries the NEMA 23 pattern again because the gearbox has used up the motor's
- F5 keep grease in and dust out of the gears: H-02, C-04b, C-04a: the pilot ring closes the motor end as a cover, the R8 rubber seals close the output end; no separate cover part
- F6 come apart for grease or a worn planet without cutting anything: B-01a, C-05, C-02a: four screws, one clip; the service steps below are swept

Service steps checked (sweep in 0.05 in steps):
- motor and sun off: M-01, M-01s, S-01 along [(0, 0, -1.2)] after removing B-01a, B-01b, B-01c, B-01d: clear (four screws, then the motor pulls straight back with the sun on its shaft)
- pilot ring out: H-02 along [(0, 0, -1.2)] after removing B-01a, B-01b, B-01c, B-01d, M-01, M-01s, S-01: clear (slip fit, comes out the motor side)
- carrier and planets out: C-01, C-02a, C-02b, C-02c, P-01a, P-01b, P-01c, C-04a, C-04a-in, C-04a-ring, P-02a1, P-02a1-in, P-02a1-ring, P-02a2, P-02a2-in, P-02a2-ring, P-02b1, P-02b1-in, P-02b1-ring, P-02b2, P-02b2-in, P-02b2-ring, P-02c1, P-02c1-in, P-02c1-ring, P-02c2, P-02c2-in, P-02c2-ring along [(0, 0, -3.4)] after removing B-01a, B-01b, B-01c, B-01d, M-01, M-01s, S-01, H-02, C-05, C-06, C-07: clear (key, clip and shim off the shaft, then the carrier drops out the motor side with its lower bearing)
- upper bearing out: C-04b, C-04b-in, C-04b-ring along [(0, 0, 1.2)] after removing C-05, C-06, C-07: clear (slides off the shaft to the output side)

Fixed interfaces checked: NEMA 23 motor face (4 holes in H-01); output face (same pattern as the motor's) (4 holes in H-01)

Bought parts modeled from catalog numbers, not the vendor STEP (ask for STEPs where fit matters): P-02a1, P-02a1-in, P-02a1-ring, P-02a2, P-02a2-in, P-02a2-ring, P-02b1, P-02b1-in, P-02b1-ring, P-02b2, P-02b2-in, P-02b2-ring, P-02c1, P-02c1-in, P-02c1-ring, P-02c2, P-02c2-in, P-02c2-ring, C-04a, C-04a-in, C-04a-ring, C-04b, C-04b-in, C-04b-ring, C-05, C-06, C-07, B-01a, B-01b, B-01c, B-01d

Declared designed gaps:
- P-02a1 vs P-02a2-in: [0.02] two bearings side by side on one pin: race lands stand apart as made
- P-02a2 vs P-02a1-in: [0.02] two bearings side by side on one pin: race lands stand apart as made
- P-02b1 vs P-02b2-in: [0.02] two bearings side by side on one pin: race lands stand apart as made
- P-02b2 vs P-02b1-in: [0.02] two bearings side by side on one pin: race lands stand apart as made
- P-02c1 vs P-02c2-in: [0.02] two bearings side by side on one pin: race lands stand apart as made
- P-02c2 vs P-02c1-in: [0.02] two bearings side by side on one pin: race lands stand apart as made
- P-01a, P-01b, P-01c, P-02a1, P-02a2, P-02b1, P-02b2, P-02c1, P-02c2 vs C-01, C-02a, C-02b, C-02c: [0.03] planets run beside the carrier on their own bearings: 0.040 to the plate, 0.055 round the pin head and boss
- P-01a, P-01b, P-01c vs P-02a1-in, P-02a2-in, P-02b1-in, P-02b2-in, P-02c1-in, P-02c2-in: [0.03] gear face to its own bearing's inner ring
- P-01a, P-01b, P-01c, C-02a, C-02b, C-02c, P-02a1, P-02a2, P-02b1, P-02b2, P-02c1, P-02c2 vs H-01, H-02, R-01, C-04a: [0.03] planet and pin-head faces over the pilot ring 0.055 and 0.090, planet faces under the housing shoulder 0.040, pin ends under the ceiling 0.070
- P-01a, P-01b, P-01c, P-02a1, P-02a2, P-02b1, P-02b2, P-02c1, P-02c2 vs S-01, M-01s: [0.03] planet hub and bearings beside the sun and the motor shaft, 0.097: set by the center distance
- C-01 vs H-01, C-04a, C-04b, S-01, M-01s, R-01: [0.03] carrier under the housing ceiling 0.060, over the sun 0.040, round the motor shaft tip 0.055: every one held by the R8 pair
- S-01, M-01s vs M-01, H-02, C-02a, C-02b, C-02c: [0.03] sun and shaft on the motor's own bearings
- C-04a-in, C-04b-in, C-05, C-06 vs H-01, C-04a, C-04b: [0.03] rings, shim and clip turn with the shaft inside the bearing seat

Stress runs on the real shape (FEA):
- H-01: fea: 6061-T6, body peak 678 psi at (0.924, 0.825, 1.659), SF 59.03 on yield 40,000, max deflection 0.0001 in, 89007 elements, mesh change 10%, support peak 1,448 psi
- C-01: fea: 4140 HT 28-32 HRC, body peak 33,084 psi at (0.059, 0.182, 2.512), SF 2.87 on yield 95,000, max deflection 0.0017 in, 127757 elements, mesh change 9%, hand calc 18,195 psi (FEA/hand 1.82)
- C-02a: fea: 4140 HT 28-32 HRC, body peak 6,464 psi at (0.618, -0.152, 0.66), SF 14.70 on yield 95,000, max deflection 0.0002 in, 15210 elements, mesh change 2%, hand calc 6,926 psi (FEA/hand 0.93), support peak 10,678 psi
- C-02b: fea: 4140 HT 28-32 HRC, body peak 6,464 psi at (0.618, -0.152, 0.66), SF 14.70 on yield 95,000, max deflection 0.0002 in, 15210 elements, mesh change 2%, hand calc 6,926 psi (FEA/hand 0.93), support peak 10,678 psi
- C-02c: fea: 4140 HT 28-32 HRC, body peak 6,464 psi at (0.618, -0.152, 0.66), SF 14.70 on yield 95,000, max deflection 0.0002 in, 15210 elements, mesh change 2%, hand calc 6,926 psi (FEA/hand 0.93), support peak 10,678 psi

Tolerance stacks:
- Stack: sun-planet center distance
    need 0.6190 to 0.6313 (low side: teeth bind when 0.0044 of backlash is used up; high side: backlash stays under 0.0090)
    mean 0.6250; worst case 0.6192 to 0.6308; RSS 0.6227 to 0.6273
    - motor pilot in the pilot ring: +0.0000 -0.0015/+0.0015 (43% of RSS; fixed) [pilot 38.10 +0/-0.05 mm (datasheet) in 1.5007 +/-0.0004]
    - carrier pin hole to journal axis: +0.6250 -0.0010/+0.0010 (18% of RSS; cnc_lathe holds +/-0.005 free) [journal and holes finished in one mill-turn setup]
    - motor shaft runout to its pilot: +0.0000 -0.0010/+0.0010 (18% of RSS; fixed) [(est) not on the datasheet]
    - bearing seat to ring seat, one boring setup: +0.0000 -0.0005/+0.0005 (5% of RSS; cnc_mill_3p2 holds +/-0.005 free)
    - pilot ring slip in the ring seat: +0.0000 -0.0005/+0.0005 (5% of RSS; cnc_lathe holds +/-0.005 free)
    - sun bore on the motor shaft: +0.0000 -0.0005/+0.0005 (5% of RSS; fixed) [bore 0.2501 to 0.2505 on 0.2495 to 0.2500]
    - output bearing play and fit: +0.0000 -0.0004/+0.0004 (3% of RSS; fixed) [R8 normal clearance, half (est)]
    - planet bearing play and pin fit: +0.0000 -0.0004/+0.0004 (3% of RSS; fixed) [R188 normal clearance, half (est)]
    loosest tolerances that still pass (worst): carrier pin hole to journal axis +/-0.0005 (now +/-0.001), bearing seat to ring seat, one boring setup +/-0.0005 (now +/-0.0005), pilot ring slip in the ring seat +/-0.001 (now +/-0.0005); relative cost 18.0 vs 18.0 now (est)
- Stack: planet-ring center distance
    need 0.6190 to 0.6313 (same band, the other way round)
    mean 0.6250; worst case 0.6217 to 0.6283; RSS 0.6234 to 0.6266
    - carrier pin hole to journal axis (ring mesh): +0.6250 -0.0010/+0.0010 (39% of RSS; cnc_lathe holds +/-0.005 free)
    - ring gear in its bond gap: +0.0000 -0.0010/+0.0010 (39% of RSS; wire_edm holds +/-0.0005 free) [0.0010 to 0.0020 diametral gap for the compound]
    - bearing seat to ring seat, one boring setup (ring mesh): +0.0000 -0.0005/+0.0005 (10% of RSS; cnc_mill_3p2 holds +/-0.005 free)
    - output bearing play and fit: +0.0000 -0.0004/+0.0004 (6% of RSS; fixed) [R8 normal clearance, half (est)]
    - planet bearing play and pin fit: +0.0000 -0.0004/+0.0004 (6% of RSS; fixed) [R188 normal clearance, half (est)]
    loosest tolerances that still pass (worst): carrier pin hole to journal axis (ring mesh) +/-0.002 (now +/-0.001), bearing seat to ring seat, one boring setup (ring mesh) +/-0.002 (now +/-0.0005), ring gear in its bond gap +/-0.0005 (now +/-0.001); relative cost 13.0 vs 15.0 now (est)
- Stack: gap left for the end-play shim
    need 0.0040 to 0.0400 (this is the gap the shim fills: stock 1/2 x 3/4 shims run from 0.001 up, so pick (gap - 0.003), one shim or two, for 0.002 to 0.005 of play)
    mean 0.0225; worst case 0.0075 to 0.0375; RSS 0.0154 to 0.0296
    - housing rib between the seats: -0.4000 -0.0050/+0.0050 (50% of RSS; cnc_mill_3p2 holds +/-0.005 free)
    - shaft shoulder to far wall of clip groove: +1.0775 -0.0030/+0.0030 (18% of RSS; cnc_lathe holds +/-0.005 free)
    - lower R8 width: -0.3125 -0.0050/+0.0000 (12% of RSS; fixed) [ABMA ring width tolerance]
    - upper R8 width: -0.3125 -0.0050/+0.0000 (12% of RSS; fixed) [ABMA ring width tolerance]
    - clip thickness: -0.0350 -0.0020/+0.0020 (8% of RSS; fixed) [Rotor Clip SH-50]
    loosest tolerances that still pass (worst): shaft shoulder to far wall of clip groove +/-0.005 (now +/-0.003), housing rib between the seats +/-0.005 (now +/-0.005); relative cost 4.0 vs 4.5 now (est)
- Stack: carrier to housing ceiling gap
    need 0.0300 to 0.0900 (moving parts keep 0.030)
    mean 0.0575; worst case 0.0400 to 0.0750; RSS 0.0485 to 0.0665
    - ceiling above the motor face: +0.9750 -0.0050/+0.0050 (31% of RSS; cnc_mill_3p2 holds +/-0.005 free)
    - lower rib face above the motor face: -1.2975 -0.0050/+0.0050 (31% of RSS; cnc_mill_3p2 holds +/-0.005 free)
    - shoulder height above the plate: +0.0700 -0.0050/+0.0050 (31% of RSS; cnc_lathe holds +/-0.005 free)
    - lower R8 width (gap): +0.3125 -0.0050/+0.0000 (8% of RSS; fixed) [ABMA]
    loosest tolerances that still pass (worst): ceiling above the motor face +/-0.005 (now +/-0.005), lower rib face above the motor face +/-0.005 (now +/-0.005), shoulder height above the plate +/-0.005 (now +/-0.005); relative cost 6.0 vs 6.0 now (est)
- Stack: motor shaft tip to carrier pocket
    need 0.0200 to 0.1900 (the shaft never touches bottom on the carrier)
    mean 0.1057; worst case 0.0489 to 0.1626; RSS 0.0653 to 0.1461
    - motor shaft length: -0.8268 -0.0394/+0.0394 (95% of RSS; fixed) [21 +/-1 mm (datasheet)]
    - pocket floor above the plate face: +0.0150 -0.0050/+0.0050 (2% of RSS; cnc_lathe holds +/-0.005 free)
    - shoulder height above the plate (tip): -0.0700 -0.0050/+0.0050 (2% of RSS; cnc_lathe holds +/-0.005 free)
    - lower rib face above the motor face (tip): +1.2975 -0.0050/+0.0050 (2% of RSS; cnc_mill_3p2 holds +/-0.005 free)
    - lower R8 width (tip): -0.3125 -0.0050/+0.0000 (0% of RSS; fixed) [ABMA]
    loosest tolerances that still pass (worst): pocket floor above the plate face +/-0.005 (now +/-0.005), shoulder height above the plate (tip) +/-0.005 (now +/-0.005), lower rib face above the motor face (tip) +/-0.005 (now +/-0.005); relative cost 6.0 vs 6.0 now (est)

Joints and bearings:
- bolted joint: motor to gearbox
    threads in 6061-T6 strip at 2,562 lbf, before the screw yields at 2,799 lbf: full strength needs about 0.34 in of engagement (1.8x dia)
    4x #10-32 alloy SHCS: stress area 0.0200 in^2, preload 1,281 lbf each (cut to strip load / 2 because the internal thread is the weak link)
    tightening torque about 44 in-lbf (3.7 ft-lbf), threadlocker threads, K=0.18 (est: the torque-to-preload scatter is about +/-25%; use the maker's spec where one exists)
    slip: friction holds 769 lbf vs 26 lbf shear (SF 29.34, mu 0.15)
    tension 35 lbf: separation SF 196.62, bolt load 1,283 lbf (SF 2.18 on proof), joint share C=0.25 (est)
    source: 17 in-lb and a 13.2 lbf bump on the motor 1.51 in behind the joint; mu 0.15 anodized
- bolted joint: gearbox to the machine (output face)
    threads in 6061-T6 strip at 2,645 lbf, before the screw yields at 2,799 lbf: full strength needs about 0.34 in of engagement (1.8x dia)
    4x #10-32 alloy SHCS: stress area 0.0200 in^2, preload 1,323 lbf each (cut to strip load / 2 because the internal thread is the weak link)
    tightening torque about 45 in-lbf (3.8 ft-lbf), threadlocker threads, K=0.18 (est: the torque-to-preload scatter is about +/-25%; use the maker's spec where one exists)
    slip: friction holds 794 lbf vs 103 lbf shear (SF 7.70, mu 0.15)
    tension 108 lbf: separation SF 65.13, bolt load 1,329 lbf (SF 2.11 on proof), joint share C=0.25 (est)
    source: 85 in-lb, side load at the shaft tip and the motor bump together
- bearing: planet R188-2RS, each of two
    equivalent load 28 lbf (Fr 28, Fa 0); C 186, C0 84
    L10 life 14,735 h at 320 rpm (90% survive; 282.9 million rev)
    static margin s0 2.96 (need 1)
    source: Bearings Canada R188-2RS page: C 186, C0 84 lbf
- bearing: output R8-2RS, upper
    equivalent load 78 lbf (Fr 73, Fa 25); C 885, C0 500
    L10 life 200,195 h at 120 rpm (90% survive; 1,441.4 million rev)
    static margin s0 6.86 (need 1)
    source: National Precision Bearing R8: C 885, C0 500 lbf (McMaster lists C 1,140 for its R8-2RS). Size set by the 1/2 in shaft
- bearing: output R8-2RS, lower
    equivalent load 48 lbf (Fr 48, Fa 0); C 885, C0 500
    L10 life 873,859 h at 120 rpm (90% survive; 6,291.8 million rev)
    static margin s0 10.43 (need 1)
    source: same bearing
- bonded joint: ring gear bonded in the housing
    torque 68 in-lb = 61 lbf at the bond; area 3.24 in^2, 1,500 psi shear on aluminum (est, about 40% of the maker's steel value for a 638-type compound): SF 79
    the housing shoulder and the pilot ring trap it endways as well
- keyed joint: output key 1/8 x 1/8 x 3/4
    340 lbf at the shaft surface; bearing on the hub side 8,242 psi, key shear 3,627 psi; 1018 key 53,000 yield: SF 6.4 bearing
- D-bore joint: sun on the motor's D shaft
    17 in-lb on half the 0.135 flat over 0.375 in: peak 29,997 psi (load falling to zero at the middle); shaft taken at 60,000 yield (est): SF 2.0, with no help from the 641 compound that holds the sun endways
- press fit: planet pin press in the carrier
    0.0006 mean interference on 1/4 x 0.28 long, steel in steel: about 26,730 psi, push-out about 705 lbf (mu 0.12, est). Spur teeth push nothing endways, so 10 lbf is a generous demand

Gear meshes:
- gear mesh: sun to planet a
    18T/27T 36.0 DP (1.500:1), center distance 0.6250 vs 0.6250 nominal (precise)
    tangential load 28 lbf at 7 in-lbf; face 0.375
    bending SF 9.45 (4140 HT, gas nitrided 0.010 case) / 10.99 (4140 HT, gas nitrided 0.010 case); contact 98,839 psi vs 150,000 allowable (est) = SF 1.52
    source: SPEC LOADS: 17 in-lb over 3 planets x 1.25 share
- gear mesh: planet a to ring
    27T/72T 36.0 DP (2.667:1), center distance 0.6250 vs 0.6250 nominal (precise)
    tangential load 28 lbf at 11 in-lbf; face 0.375
    bending SF 10.99 (4140 HT, gas nitrided 0.010 case) / 13.74 (4140 HT 28-32 HRC); contact 49,419 psi vs 120,000 allowable (est) = SF 2.43
- gear mesh: sun to planet b
    18T/27T 36.0 DP (1.500:1), center distance 0.6250 vs 0.6250 nominal (precise)
    tangential load 28 lbf at 7 in-lbf; face 0.375
    bending SF 9.45 (4140 HT, gas nitrided 0.010 case) / 10.99 (4140 HT, gas nitrided 0.010 case); contact 98,839 psi vs 150,000 allowable (est) = SF 1.52
    source: SPEC LOADS: 17 in-lb over 3 planets x 1.25 share
- gear mesh: planet b to ring
    27T/72T 36.0 DP (2.667:1), center distance 0.6250 vs 0.6250 nominal (precise)
    tangential load 28 lbf at 11 in-lbf; face 0.375
    bending SF 10.99 (4140 HT, gas nitrided 0.010 case) / 13.74 (4140 HT 28-32 HRC); contact 49,419 psi vs 120,000 allowable (est) = SF 2.43
- gear mesh: sun to planet c
    18T/27T 36.0 DP (1.500:1), center distance 0.6250 vs 0.6250 nominal (precise)
    tangential load 28 lbf at 7 in-lbf; face 0.375
    bending SF 9.45 (4140 HT, gas nitrided 0.010 case) / 10.99 (4140 HT, gas nitrided 0.010 case); contact 98,839 psi vs 150,000 allowable (est) = SF 1.52
    source: SPEC LOADS: 17 in-lb over 3 planets x 1.25 share
- gear mesh: planet c to ring
    27T/72T 36.0 DP (2.667:1), center distance 0.6250 vs 0.6250 nominal (precise)
    tangential load 28 lbf at 11 in-lbf; face 0.375
    bending SF 10.99 (4140 HT, gas nitrided 0.010 case) / 13.74 (4140 HT 28-32 HRC); contact 49,419 psi vs 120,000 allowable (est) = SF 2.43
