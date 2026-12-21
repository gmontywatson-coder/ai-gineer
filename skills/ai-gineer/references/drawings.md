# Drawings and tolerances: loose by design

Read this before you write `gdt=` on a part or make a drawing (`lib/aigineer/drawing.py`, `stackup.py`).

## The mindset
A drawing is a price list. Every tolerance on it is a cost the shop has to quote, make and inspect, and the cheapest
tolerance is the one the design never needed. So:
- Start every feature at what its process holds for free (the default block). Tighten one only when a fit or a
  stack-up says it must, and write that reason next to it. The gate flags a tight callout with no reason.
- Before you tighten, change the design so it needs less: datums from how the part mounts, both ends of a chain in
  one setup or on one flat, one dowel and one slot instead of two tight holes, a slot or shim that absorbs the error,
  a clearance hole sized for a floating screw. Most cost is saved here, not in the tolerance table.
- Question the need behind a tight number like any other given (`references/challenge.md`): whose function needs it,
  and what happens one step looser? A number that came from habit, a template or a previous design is a suspect.
- Call out only what matters and can be measured: a "critical features only" drawing with the STEP is what shops
  quote from fastest. Say what to inspect, or the shop prices for inspecting everything.
- A callout tighter than the process can hold at all is a design problem first. Change the design, or name the extra
  operation (ream, finish-machine a print) so the price includes it.

What follows is the reference behind those rules: what tolerances cost, what shops hold for free, what a quote
package needs, and the mistakes that cost the most. Sources are numbered at the end.

## 1. Tolerance vs cost

### 1.1 How cost rises as tolerance tightens (machining)

| Tolerance (+/-, in) | Relative cost | Source / note |
|---|---|---|
| .030 (rough) | 1x | 1951 Univ. of Illinois curve, reported in [1] |
| .005 | ~2x | [1] |
| .001 | ~4x | [1] |
| .0001 | ~24x | [1] |
| .001 to .00025 on modern CNC | ~4x step | CNC-era figure in [1] |
| Standard ~.004-.005 | 1x | Vendor tier table [2] |
| Tight ~.001-.002 | 1.5-2x, +2 to 4 days | [2] |
| Precision ~.0004 and tighter | 4x+, +1 to 2 weeks, usually grinding | [2] |

What the sources agree on:
- Going tighter than a shop's standard tolerance can more than double cost. The extra comes from scrap, fixturing, special gauges and longer cycle time [3].
- Halving a tolerance can double or quadruple machining cost [4].
- A tighter callout can force a different process. Examples are boring instead of milling, or grinding, lapping or EDM [3][5].
- If the shop is not told what to inspect, it prices for 100% inspection. That can add 10-25% to unit cost [4].
- One shop's table puts its own baseline at +/-.010. It marks +/-.005 as a moderate cost and lead-time increase, and +/-.002 or tighter as a significant one [6]. So "standard" depends on the shop and the process. A drawing should state its own defaults.

### 1.2 Tolerances shops hold at no extra charge

| Process | Default tolerance (no premium) | Source |
|---|---|---|
| CNC, metals | +/-.005 feature size and location | [5][7] |
| CNC, plastics | +/-.010 | [3][7] |
| CNC "precision" tier | +/-.002; features machined from one side +/-.002 position | [5] |
| CNC reamed hole | +/-.0005 | [5] |
| CNC flatness/straightness, metals | .005 up to 12 in; .010 for 12-24 in; .016 for 24-36 in | [7] |
| CNC angles, metals | 0.5 deg up to 24 in | [7] |
| Laser/waterjet flat cut | +/-.010 edge to edge; flatness not guaranteed; not deburred unless asked | [7] |
| Sheet metal, one surface | +/-.005 edge-edge, edge-hole, hole-hole; +/-.010 to hardware or bend-edge; +/-.015 to a bend | [8] |
| Sheet metal, across bends | +/-.030, does not add up per bend; bend angle +/-0.5 deg (some shops use +/-1 deg) | [8][7] |
| Sheet metal, formed (alternative shop) | edge-bend +/-.015; across bend +/-.030; same-surface features +/-.010 | [7] |
| Injection molding | mold steel +/-.003 plus at least +/-.002 in/in for resin [9]; another vendor: +/-.005 plus .002 in/in, repeatability < +/-.004 [7] |
| Die casting | +/-.010 plus .001 in/in; repeatability < +/-.004 | [7] |
| Urethane casting | +/-.010 or +/-.003 in/in, whichever is larger | [7] |
| Casting by process (ISO 8062 grade) | die CT4-6, investment CT5-7, permanent mold CT7-9, sand CT9-13 | [10] |
| SLA (industrial) | XY +/-.005 for the first inch plus .002 in/in; Z +/-.010 plus .002 in/in | [7] |
| SLA (desktop resin) | XY +/-.008 plus .003 in/in; Z +/-.012 plus .003 in/in | [7] |
| SLS nylon 12 | +/-.015 or +/-.002 in/in, whichever is larger | [7] |
| MJF nylon (production) | +/-.010-.015 XY under ~3 in | [7] |
| FDM | +/- one layer for the first inch plus .002 in/in | [7] |
| DMLS | +/-.005 for the first inch plus .002 in/in | [7] |

Notes:
- Many service bureaus do not guarantee printed-part tolerances on the first order of a new design [7]. For a fit tighter than the process holds, print undersize and ream or machine after (est). Or design a clearance that works across the whole range.
- In casting and molding, shrink dominates. ABS shrinks about .003 in/in and polypropylene about .018 in/in. Changing resin without recutting the mold moves every dimension [9].
- Molding vendors ask designers to name about five critical-to-quality features. They hold the rest to commercial tolerance [9].

### 1.3 Title-block defaults (ASME inch convention)
The usual decimal-place convention. A drawing that uses it must print it in the title block [11]:

| Format | Tolerance |
|---|---|
| .X | +/-.030 |
| .XX | +/-.010 |
| .XXX | +/-.005 |
| .XXXX | +/-.0005 |
| Angles | +/-0.5 deg (est), or match the shop default in [7] |

Because of this convention, ".50" and ".500" carry different tolerances. Writing three places by habit quietly tightens every dimension. Inch drawings omit the leading zero (.750) and keep trailing zeros [11].

### 1.4 ISO 2768: general tolerances in one note
A note such as "ISO 2768-mK" covers every untoleranced dimension. Some vendors default to ISO 2768 fine for metals and medium for plastics [5]. One RFQ guide suggests ISO 2768-mK for non-critical features, with tight tolerances on only 3-5 critical features [4].

ISO 2768-1, linear, +/- in inches (converted from the mm table) [12]:

| Size range | f (fine) | m (medium) | c (coarse) |
|---|---|---|---|
| .02-.12 in (0.5-3 mm) | .002 | .004 | .008 |
| .12-.24 in (3-6 mm) | .002 | .004 | .012 |
| .24-1.18 in (6-30 mm) | .004 | .008 | .020 |
| 1.18-4.72 in (30-120 mm) | .006 | .012 | .031 |
| 4.72-15.7 in (120-400 mm) | .008 | .020 | .047 |
| 15.7-39.4 in (400-1000 mm) | .012 | .031 | .079 |
| 39.4-78.7 in (1000-2000 mm) | .020 | .047 | .118 |

Angles, by shorter leg [13]: f and m are +/-1 deg up to .39 in, +/-0.5 deg for .39-2 in, and +/-20' for 2-4.7 in. c is +/-1.5 deg, +/-1 deg and +/-30' over the same ranges.

Break edges, chamfers and external radii [13]: f and m are +/-.008 for .02-.12 in, +/-.020 for .12-.24 in, and +/-.039 above .24 in. c is double those values.

The "K" in "mK" is the ISO 2768-2 geometric class. Flatness and straightness for K: .004 in for .4-1.2 in, .008 in for 1.2-3.9 in, and .016 in for 3.9-11.8 in. Perpendicularity for K is .016 in up to 3.9 in [13].

---

## 2. Shaping the part so tolerances can be looser

- **Tolerance from function, nothing else.** Start every tolerance at the largest value the function allows. A common recommendation is to review each one before release [1]. One vendor says +/-.04 in is enough for most non-critical features [5]. Before applying any control, ask two questions. Is it critical to assembly? Can it be measured? Call it out only if both answers are yes [14].
- **Choose datums from how the part mounts.** Pick the surfaces that seat and locate it in use, not the ones easiest to machine. Datum features must be stable and repeatable. Constrain only the degrees of freedom the function needs [15]. Start the datum scheme at critical mating surfaces [14].
- **Dimension from a baseline or datums, not in chains.** In a chain, the location error of the last feature is the sum of all the tolerances before it. Locating from one baseline or from datums avoids that build-up [16].
- **Do not over-constrain the drawing.** For example, locating a feature from two datums and also giving the distance between them. Three dimensions for something two define lets stack-up reject a good part [6].
- **Do not over-constrain the assembly.** Exact-constraint design removes redundant mating pairs. Changing one round pin-hole to a slot drops that pair from 4 constraints to 2. Assemblies stop needing tight-tolerance holes to go together and become less sensitive to heat, debris and stack-up [17]. Use two locating pins at most. A third over-constrains [18].
- **Let a precise feature carry alignment.** Locate with one or two dowels in reamed holes. Then the bolt holes and the rest of the part can stay at standard tolerance [18]. Tolerance the second dowel hole to the first, not to the part edges. That keeps pin-to-pin tight without tightening anything else [18].
- **Let something float.** Oversize clearance holes in one part, or use floating captive hardware. Either one absorbs misalignment. Combining both is the most forgiving option [8].
- **Size clearance holes with the fastener formulas.** The Y14.5 appendix relation, rearranged [19]:
  - Floating fastener (clearance holes in both parts): hole MMC = fastener dia + position tolerance.
  - Fixed fastener (one part tapped or pressed): hole MMC = fastener dia + both parts' position tolerances.
  - Worked example, 1/4-28 screw, Ø.014 position per part [19]: floating needs a Ø.266 hole (17/64 drill), fixed needs Ø.281 (9/32 drill).
  - Add a projected tolerance zone on tapped holes and pressed pins, with height equal to the mating part's thickness. Otherwise a tilted thread steals clearance [19].
- **Design to the process's capability, not past it.**
  - Keep critical features in one setup. Same-side features hold +/-.002 [5].
  - In sheet metal, keep related holes on one flat. Across bends the tolerance grows from +/-.005 to +/-.030 [8].
  - Avoid cast-style draft on machined parts. It forces 5-axis or ball-end work [6].
  - Keep molded walls uniform and add 1-2 deg draft [9].
- **Absorb error with cheap parts.** Bushings, shims, slotted holes, eccentric or jack-screw adjusters and compliant features take up variation at assembly. Then the machined parts do not have to hold it (est; same idea as [8][17]).

---

## 3. What a shop needs to quote from STEP plus a drawing

Most instant-quote services take geometry from the STEP. The drawing only adds what the model cannot carry: tolerances, threads, finishes, inspection and notes. Several vendors accept a drawing with critical dimensions only [14][20].

**Minimum package:**
1. **STEP file** named with the part and revision, for example PartName_RevB.step. If there is no 3D model, the shop has to rebuild the part. That adds time and risk of misreading [4][6].
2. **PDF drawing** with these items:
   - **Title block:** part name, part number, revision, material, finish, units, scale, projection (third angle for ASME) and the tolerancing standard [20].
   - **Default tolerance block** or an ISO 2768 class.
   - **Views:** iso plus the main orthographic views, with sections where needed.
   - **Dimensions:** only critical, inspectable features [14][20].
3. **Material, fully specified:** alloy, temper and spec, for example "6061-T6." A vague material lets the supplier pick whatever stock it has [4].
4. **Every secondary process with its spec:**
   - Anodize type and class, plating, heat treat, inserts.
   - Missing secondary operations are the biggest cause of price changes after the quote [4].
   - Anodize and plating add thickness. Mask, or allow for it, on fits [5].
5. **Threads:** size, pitch, class and depth for every tapped hole (see section 5).
6. **Hardware:** supplier and part number for inserts, dowels and PEM nuts. "Press-fit M4 dowel" is not enough [14].
7. **Inspection scope:**
   - Which dimensions to measure, and whether first article inspection, a CMM report, material certs or a certificate of conformance is needed.
   - Without it, shops price for full inspection [4].
8. **Quantity, prototype vs production, need date, and a short note on end use** [4].

**What causes no-quotes or delays:**
- The drawing conflicts with the model. The shop must ask which governs, which costs days [4]. Some services treat the CAD and the order options as overriding the drawing [20].
- Revisions do not match across the PO, print and model. Most order rejections are paperwork errors, not bad parts [21].
- A blind tapped hole with no thread depth [22].
- Thread size and hole size do not match, which costs 1-2 days of questions [22].
- Modeled threads instead of cosmetic threads [20].
- Zero-radius inside corners [6].
- Over-tolerancing [4][14].
- Specs scattered across links and portals instead of written on the drawing [14].
- A looser tolerance agreed by email with no revised drawing. The part can still fail against the print [21].

---

## 4. ASME Y14.5 essentials that move cost

- **Rule #1 (envelope).** A plain size tolerance also limits form: the feature at maximum material must be perfect. Add a separate form control only if the function needs more than that [11].
- **Position instead of +/- coordinates.**
  - A +/-.005 square zone lets the hole center sit .0071 off along the diagonal. A Ø.014 position circle covers that whole square and adds about 57% more area. The parts still fit [23][1].
  - Seen the other way: a +/-.010 square already permits about .014 radial error at its corners [18]. The square rejects good parts on the flats.
  - Position is a circle, not a box. "+/-.005" does not equal "Ø.010 position" [15].
- **Bonus tolerance with MMC.** Bonus = actual size − MMC size. Example from [23]: Ø.010 position at MMC on a .750 hole. The hole measures .753, so 0.013 position is allowed.
  - Use MMC where the only job is assembly clearance [23].
  - Do not use it where extra shift would hurt function [15].
  - MMC and LMC apply only to features of size [15].
- **Basic dimensions** carry no tolerance of their own. Never put a +/- next to a feature control frame on the same dimension [11][15].
- **When GD&T saves money:**
  - Hole patterns and mating interfaces: the larger zones, bonus tolerance and datum logic match function.
  - Profile for complex contours.
- **When GD&T adds cost:**
  - Simple prototypes where hand tools are the inspection method [5][14].
  - Callouts that need a CMM or a profilometer to verify [14].
  - Redundant controls, like flatness and parallelism of the same value on one surface [15].
  - An incomplete datum frame that makes inspection ambiguous [15].
  - Some geometric callouts add inspection time even when machining is easy [3].

---

## 5. Threads, holes, surface finish, edges, inspection

**Threads**
- **Callout format:** size-TPI series-class and depth.
  - Inch example: 1/4-20 UNC-2B x .50 DEEP.
  - Metric example: M6x1-6H x 12 DEEP.
  - A UN thread with no class means 2B [24]. Metric defaults to 6H internal and 6g external [22].
  - One vendor page swaps the 2A/2B letters. Remember A is external and B is internal [22].
- **Class 3B** is for safety-critical or precise threads. It costs more (est). Default to 2B/6H.
- **Depth:**
  - A general-purpose standard uses thread length = 2x diameter. A reduced length of 1.5x diameter is used where depth is limited [24].
  - Leave 1.5-2 pitches of runout below the last full thread in blind holes. This protects the tap and avoids an undertapped hole [6].
  - A blind tapped hole always needs a depth callout [22].
- **Keep to common series** (UNC, UNF, metric coarse) and standard drill sizes. Custom tooling adds cost, and fewer shops can quote [22].
- **Use cosmetic threads in CAD**, not modeled helices [20].
- **Repeated features:** dimension one and label the count, for example "4X 10-32 UNF-2B." Do not group sizes that only look alike, like .50 and .55 [14].
- **Printed parts:** holes under about .040 in may close up or print oblong. Tap after printing or use heat-set inserts [7].

**Holes and fits**
- Drilled or milled holes hold about H9 or looser.
- H7 needs a reamer for each size, and H6 or tighter needs special processes [5].
- For a slip fit on a dowel, make the hole at least about .0015 over the pin. Dowels can run up to .0002 oversize [18].
- Put an air relief in blind press-fit holes [18].
- Inside corners: put a general note such as "INTERNAL RADII .020 MIN" [6]. Better still, size inside radii to a standard end mill (est).

**Surface finish (Ra)**

| Ra (µin) | Typical process | Cost position |
|---|---|---|
| 250-500 | rough turn, drill | cheapest, fine for non-mating surfaces [25] |
| 125 | standard mill/turn | shop default, no charge [7][25] |
| 63 | fine machining | default on flat faces at one vendor [5]; fine for O-ring faces [25] |
| 32 | fine turn or grind | adds cost [25] |
| 16 | grinding | "expensive" [25] |
| 4-8 | grind, polish | bearing and seal surfaces [25] |

- Doubling the finish requirement more than doubles part cost. Calling out a finer finish than needed can raise cost by an order of magnitude [26].
- Put Ra only on surfaces that seal, slide or bear. Let a general note cover the rest [5].
- Roughness needs a profilometer to verify. A visual note like "no chatter" is cheaper to inspect [14].
- Bead blast gives a uniform look without a tight Ra [5].

**Break edges and deburr**
- Some vendors break and deburr machined and bent parts by default. Laser-cut blanks are left as cut unless a finish is ordered [7].
- Use a range for non-critical edges, for example "BREAK SHARP EDGES .005-.020" (est on the inch values; [27] gives the range form in mm, [28] the plain note).
- Give a dimensioned chamfer or radius only where it matters, such as a seal lead-in or counterbore mouth [27].
- Tiny chamfers called out on every edge add cost [27].
- Mark any edge that must stay sharp. Otherwise it will be broken [7].

**Inspection notes**
- Name the dimensions to inspect, for example balloon them and add "INSPECT BALLOONED DIMS."
- Say whether a first article inspection report, CMM report, certificate of conformance or material cert is needed [4].
- Match inspection to the stage: hand tools for prototypes, full GD&T and CMM for production [14].

---

## 6. Common drawing mistakes that raise cost or get parts rejected

1. **Over-tolerancing.** Shop-default or three-place tolerances on every dimension. This is the single most cited cost driver [1][3][4][14].
2. **Over-dimensioning.** Redundant or double-constrained dimensions bury the critical ones and fail good parts on stack-up [6][14].
3. **Chained dimensions** where the features at the two ends must mate [16].
4. **Drawing conflicts with the STEP.** Or revisions differ across the documents [4][21].
5. **Missing or vague material, finish or secondary operations** [4].
6. **Blind threads with no depth.** Also thread sizes that don't match the hole, and non-standard threads [6][22].
7. **Zero-radius inside corners.** Also cast draft on machined parts, which forces EDM or 5-axis work [6].
8. **+/- coordinates on hole patterns instead of position**, which rejects parts that would fit [1][18][23].
9. **GD&T misuse.**
   - MMC on a non-size feature.
   - Unstable or non-functional datums, or an incomplete datum frame.
   - +/- tolerances on basic dimensions.
   - Redundant controls [15].
10. **Fine surface finish everywhere** instead of on functional faces only [5][26].
11. **Ignoring coating thickness** on fits [5].
12. **Hardware named generically** with no part number [14].
13. **No inspection scope**, so the shop prices for 100% inspection [4].
14. **Deviations agreed informally** with no drawing update [21].
15. **Tight tolerances on soft plastics** like nylon, HDPE or PEEK, or on printed parts beyond the process's capability [3][7].

---

## Sources
1. Tormach, "The High Cost of Tight Tolerances" — https://tormach.com/articles/high-cost-tight-tolerances
2. Clarwe, "CNC Machining Tolerances Cost Guide" — https://www.clarwe.com/articles/cnc-machining-tolerances-cost-guide
3. Xometry, "What Every Designer Needs to Know About CNC Part Tolerances" — https://www.xometry.com/resources/machining/what-every-designer-needs-to-know-about-cnc-part-tolerances
4. Makerverse, "How to Write a CNC Manufacturing RFQ That Gets Accurate Quotes" — https://www.makerverse.com/resources/cnc-manufacturing-rfq/
5. Protolabs, "Fine-Tuning Tolerances for CNC Machined Parts" — https://protolabs.com/resources/design-tips/fine-tuning-tolerances-for-cnc-machined-parts
6. Modus Advanced, "Common CNC Machining Drawing Errors That Kill Your Lead Time" — https://www.modusadvanced.com/resources/blog/common-cnc-machining-drawing-errors-that-kill-your-lead-time-and-how-to-avoid-them
7. Xometry, "Manufacturing Standards" — https://www.xometry.com/manufacturing-standards/
8. Protolabs, "Working with Sheet Metal Tolerances" — https://www.protolabs.com/resources/blog/working-with-sheet-metal-tolerances/
9. Protolabs, "Injection Molding Tolerances" — https://www.protolabs.com/resources/blog/injection-molding-tolerances/
10. Univ. of Arkansas Pressbooks, "Types of Casting Process and Expected Tolerances" — https://uark.pressbooks.pub/mechanicaldesign/chapter/types-of-casting-process-and-excepted-tolerances/
11. Open Exam Prep, "Engineering Drawing Standards, Drawing Units, & Basic vs. Toleranced Dimensions" (ASME GDTP study guide) — https://open-exam-prep.com/study-guides/asme-gdtp-technologist/ch1/drawing-standards-units
12. AMESWeb, "ISO 2768 Linear Dimensions Tolerances" — https://amesweb.info/fits-tolerances/iso-2768-linear-dimensions-tolerances.aspx
13. Star Rapid, "General Tolerances DIN ISO 2768" (PDF) — https://cdn2.starrapid.com/wp-content/uploads/2023/09/General_Tolerances-DIN-ISO-2768.pdf
14. Fictiv, "9 Tips for Better Engineering Drawings That Save Time & Money" — https://www.fictiv.com/articles/9-tips-for-better-engineering-drawings-that-save-time-money
15. Quality Magazine, "Misused and Misunderstood: Common GD&T and Datum Pitfalls on Engineering Prints" — https://www.qualitymag.com/articles/99095-misused-and-misunderstood-common-gd-and-t-and-datum-pitfalls-on-engineering-prints
16. GD&T Basics, "Tolerance Stackup" — https://www.gdandtbasics.com/tolerance-stackup
17. Machine Design, "Want More Precise Assembly? Use Fewer Constraints" — https://www.machinedesign.com/archive/article/21813054/want-more-precise-assembly-use-fewer-constraints
18. Fictiv, "Slip Fit Tolerances and Geometry" — https://www.fictiv.com/articles/slip-fit-tolerances-and-geometry
19. Dimensioning and Tolerancing Handbook, ch. 22 (fastener formulas, projected zones), hosted by LBL — https://www-eng.lbl.gov/~matthewjohnson/Drafting%20&%20Design/METROLOGY/Dimensioning%20and%20Tolerancing%20Handbook/81314_22.pdf
20. Hubs (Protolabs Network), "How to Prepare a Technical Drawing for CNC Machining" — https://www.hubs.com/knowledge-base/how-prepare-technical-drawing-cnc-machining/
21. Xometry, "Top Reasons Orders Get Rejected and How to Avoid Them" — https://www.xometry.com/resources/shop-tips/how-to-avoid-order-rejections/
22. Hubs, "Thread Types" — https://www.hubs.com/knowledge-base/thread-types
23. Machine Design, "Ensuring Parts Fit, Using Bonus Tolerance to Your Advantage" — https://machinedesign.com/cad-cam-software/article/55281116/ensuring-parts-fit-using-bonus-tolerance-to-your-advantage
24. Husky, HS-260 "Imperial Tapped Holes" standard (PDF) — https://www.husky.co/siteassets/documents/hs-260-imperial-tapped-holes.pdf
25. Fictiv, "Surface Finishes" — https://blog.fictiv.com/specifications/surface-finishes
26. Univ. of Florida EML2322L, "Tolerances" (PDF) — https://web.mae.ufl.edu/designlab/Lab%20Assignments/EML2322L-Tolerances.pdf
27. Werk24, "Edges: What to Specify for Accurate Quotes & Reliable Parts" — https://werk24.io/knowledge-base/edges
28. GD&T Basics, "Break Edges Note" — https://www.gdandtbasics.com/break-edges-note/
