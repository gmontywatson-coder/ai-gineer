# PG23-5 challenge list (2026-12-31)

Every given, tested. Nobody could answer, so the build follows each verdict below and the first four go to the requester with the result.

| Given | Who | Owner | What it costs | Best alternative | Verdict | Outcome |
|---|---|---|---|---|---|---|
| make a 5:1 gearbox rather than buy one | the requester (their message, 2026-12-31) | assumed | 7 different made parts; 4 sets of wire-cut gears, 4 five-axis housings: thousands of dollars for 4 (est) | STEPPERONLINE EG23-G5-D8: 5:1, 15 arcmin, 248 lbf-in, $34.09 each (their page, 2026-12-30). Differs: 14 mm output, 8 mm input, 1.89 lb | challenge | waiting: they could not be asked; built to the given on 2026-12-31. Worth asking first: it does the job unless the 1/2 in shaft, the size or making it is the point |
| 1/4 in thick housing walls so it lasts | the requester (their message, 2026-12-31) | assumed | 0.76 lb and 2.85 in square with 0.25 walls round the same insides, against 0.51 lb and 2.55 in | 0.100 wall with sixteen 0.080 ribs: 0.51 lb, 2.55 in square, stress SF 59 by FEA. What wears is the teeth (contact SF 1.52) and bearings, not the wall | drop | dropped: they said they 'were going to', and asked for judgment. The want (it lasts) is met where wear happens. waiting: they could not be asked; built to the given on 2026-12-31 |
| everything inside made of steel | the requester (their message, 2026-12-31) | assumed | steel pilot ring +0.06 lb for a part that carries 0 lbf; steel alone does not give life: plain 4140 teeth reach contact SF 1.21 | steel where it is loaded, nitrided where it wears (SF 1.21 to 1.52); aluminum for the pilot ring. Tried 7075 planets: contact SF 0.63, fails | keep | kept for gears, pins, carrier and shaft; not for the motor pilot ring, which only locates |
| carrier in steel (part of the all-steel request) | the requester (their message, 2026-12-31) | assumed | 0.047 lb more than a 7075 plate | 7075 plate on a steel shaft: -0.047 lb, but adds a joint that must carry 85 in-lb both ways for life | keep | kept: one piece deletes the joint |
| 17 in-lb peak | the requester (their message, 2026-12-31) | assumed | sets every torque here: 85 in-lb at the output | it is the holding torque of a 1.9 N m (16.8 in-lb) motor; past it the motor slips, so the motor is its own fuse and 1.0x is the real peak. Running torque at 600 rpm is lower | keep | kept as the design load, with 1.25 load share and 1.2 dynamic on top |
| 1/2 in output shaft | the requester (their message, 2026-12-31) | lock | 0.20 lb carrier and shaft, 1.125 bearings, so a 1.44 square neck | 3/8 shaft on R6 bearings (0.875 OD) would carry 85 in-lb at 8,200 psi shear, SF 6, and save about 0.1 lb | keep | kept: the turntable hub is presumably made for it |
| 5:1 | the requester (their message, 2026-12-31) | lock | 1.8 deg motor step becomes 0.36 deg at the table | 4:1 gives a 24T sun and lower tooth stress; 6:1 a finer step. Neither was asked for, 0 gain shown | keep | 18/27/72 gives exactly 5.000 |
| bolts to the motor's face | the requester (their message, 2026-12-31) | lock | 4 screws at a 1.312 radius fence the ring gear in to 1.11, so 32 DP does not fit and the pitch is 36 | an adapter plate frees the size but adds 1 part, 6 screws and about 0.8 in of width | keep | kept. It uses up the motor's only mounting holes, so the output face repeats the NEMA 23 pattern and pilot: whatever held the motor holds the gearbox |
| CNC machined, about 4 made | the requester (their message, 2026-12-31) | lock | 2 holdings on an indexed 5-axis per housing | a casting needs a pattern: not before about 50 pieces | keep | gears follow the same number: wire EDM, no cutter to buy for 4 sets |
| 36 DP teeth | Claude, this build | assumed | 0 catalog gears at this pitch: a spare is made, not bought | 32 DP is stocked but the ring root lands at 1.164, 0.054 past the largest bore the screw holes leave room for (1.110); 40 DP leaves a 0.056 planet rim, under 1.2 tooth depths | keep | teeth are wire cut, so pitch costs nothing |
| 3 planets | Claude, this build | assumed | 28 lbf per mesh at the worst planet | 4 planets at 16/24/64: 21 lbf if shared evenly, but 1 more gear, 2 more bearings, 1 more pin and worse sharing with a sun that does not float | keep | fewest parts that still balance the sun |
| 25 lbf down and 25 lbf sideways at the shaft tip | Claude, this build | assumed | sets the bearing spacing, 0.713 | the real table weight and diameter; at 2x the side load the upper output bearing still has a static margin of 3.4; the teeth do not see it | open | waiting: they could not be asked; built to the given on 2026-12-31 |
| sun tooth surface stress | physics | physics | Hertz at the pitch line, 28.3 lbf on 0.375 face, kv 1.2: 98,800 psi against 150,000 (AGMA grade 1 nitrided) = SF 1.52 | - | keep | - |
| uneven load between planets | physics | physics | sun fixed on the motor shaft, so 1.25x on the worst planet of 3 (est from 0.0010 pin position error) | - | keep | - |
| ring gear rim | physics | physics | rim 0.0753 under the root = 1.2 x tooth depth 0.0625; bonded to the housing behind it as well | - | keep | - |

## Deleted (step 2)

- motor adapter plate and its 6 screws: 1 part, 6 screws, 0.8 in of width: the motor bolts straight to the housing.
- solid corner columns of the housing: 0.09 lb: through-tapped 0.32 flanges give 0.31 of thread, so the columns held nothing.
- second carrier plate: 1 part and 3 spacers: a 1/4 pin held at one end sees 57 lbf at 0.19 in, SF 14 by FEA.
- output bearing cover: 1 part, 4 screws: the bearing's own rubber seal closes the end.
- ring gear dowels: 3 pins and 3 match-drilled holes: 3.2 sq in of bond carries 68 in-lb about 75 times over.
- sun set screw and hub: 1 screw and 0.2 in of height: the motor's D carries the torque, compound stops it walking.
- planet pin screws, washers or clips: 6 parts: a headed pin holds the bearings itself.
- internal snap rings for the output bearings: 2 rings, 2 grooves: one rib between the seats stops both bearings.
- motor pilot register: tried 1 fewer part by letting the sun center itself. **Came back:** screw holes let the motor sit 0.0075 off center; the teeth have only 0.0060 before they bind, so the turned pilot ring came back.
- ring gear as its own part: tried cutting the teeth in the 6061 housing, saving 0.1 lb and a bond. **Came back:** tooth contact SF 0.86 in 6061, under 1.

## Limits I set and then dropped at the reconsider step

- Four solid corner columns "for the screw threads": the flanges alone hold the threads. Dropped, 0.09 lb.
- Blind taps 0.45 deep: through taps, easier to cut and clean.
- 32 DP because it is stocked: the teeth are wire cut, so stock pitch bought nothing. Dropped for 36.
- Ring width equal to the planets: kept 0.09 longer so the planets cannot run off the edge at worst-case end play.

## Open

- The motor is not named. Built around a STEPPERONLINE 23HS30-2804S (1.9 N m = 16.8 in-lb, 1/4 in D shaft). Another shaft needs only a new sun bore.
- Motor flange thickness 0.19 and body corner notches are (est): they are not on the datasheet and the maker's STEP needs a login. They set the 1/2 in screw length.
- Turntable load 25 lbf down and 25 lbf sideways at the shaft tip (est): no weight or size was given.
- 600 rpm motor top speed and 2,000 h life (est): used for bearing life only.
- Backlash about 0.40 deg at the output (calc), a little over one full motor step (0.36). Fine for turning a table, too much for fine indexing under a reversing load: say which.
- Allowable contact stress for nitrided 4140 is taken at AGMA grade 1, 150,000 psi (est for this heat treat lot).
- Turntable hub: keyed and end-screwed (1/8 x 3/4 key, #10-32 x 1/2 deep in the shaft end). No hub was described.
- Static rating of the R188-2RS (84 lbf) and R8 (500 lbf) are from distributor pages: confirm for the brand bought.
