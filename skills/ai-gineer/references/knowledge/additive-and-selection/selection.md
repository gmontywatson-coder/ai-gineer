# Process selection: pick the process, then shape the part for it

Inches and USD. Tags point to `sources.md`. (gen) = general practice, not from a page read here.
Sibling folders hold the full rules per family; this file decides *which* family and links there:
`../machining/` (mill, lathe, Swiss, EDM, router), `../sheet-plate-tube/` (waterjet, laser, bending, tube, extrusion),
`../cast-mold-form/` (die, investment, sand casting, injection molding, MIM, forging, powder metal),
`../design-and-elements/`, and `rules.md` here for every printed process.

## 1. Inputs Claude collects before choosing (ask in intake if missing)
| Input | Why it decides | Typical values (swerve-module example) |
|---|---|---|
| Load case and failure mode (static, fatigue, impact, wear) | rules out weak or anisotropic processes; fatigue wants machined, forged or HIP+machined surfaces | forks: fatigue + side impact; cam ring: contact + wear |
| Geometry class (flat 2D, turned, prismatic, thin-wall 3D shell, internal channels, organic) | each class has a cheapest process | plates flat, shafts turned, housings shells |
| Quantity: this build, and per year in production | tooling payback | prototype 1 to 10; product 100 to 2,000 per year |
| Cost target per part | ranks survivors | module materials target set per program |
| Lead time | tooling takes weeks | build season: days |
| Tightest functional tolerance and which features carry it | tight features may get a secondary op, not a new process | bearing seats, mesh centres |
| Finish, cosmetic and environmental needs (anodise, paint, sealing, heat near motors) | rules out low-HDT plastics, decides coatings | motor heat, field impacts |
| Available shop (team, sponsor, bureau, production supplier) | the FRC path is limited by it | see section 6 |
| Material if fixed (Ti, 7075, Mg, PA12...) | screens processes first (Ashby step 1) [X30] | team standards |

## 2. Decision steps (run in order; record the answer in the part's SPEC)
1. **Can a bought (COTS) part do it?** Use it. Fewer custom parts is the first DFA rule [X57][X29].
2. **Should it exist at all?** Boothroyd-Dewhurst test: a part is needed only if it moves relative to its neighbours,
   must be another material, or must come apart for assembly or service. Otherwise merge it into a neighbour [X29].
3. **Screen by material and geometry** [X30][X32]:
   - flat profile: waterjet, laser, router (then brake bend if formed);
   - turned (round): lathe; Swiss when under 1.25 in dia and over about 10,000 per year [X18];
   - constant cross-section along one axis: extrusion (custom profile) cut and machined [X19];
   - prismatic block with pockets: CNC mill (3-axis; 5-axis when it removes flips and fixtures) [X68];
   - thin-wall 3D shell or housing: injection mold (plastic) / die cast (metal) at volume; print or machine below;
   - internal channels, lattices, organic load paths, consolidated assemblies: additive [L27][X31];
   - hardened or precise profiles (gears, pawls, splines): wire EDM [X67][X16].
4. **Screen by tolerance** on the features that need it [X64][X67][X18][X58][X48][X21][X13]:
   - +/-0.001 or tighter: CNC finish pass, wire EDM, Swiss, ground (as a secondary op on any blank);
   - +/-0.002 to 0.005: CNC, precision die casting, MIM, injection molding, SLA;
   - +/-0.010 or looser: sand casting, FDM, SLS/MJF, waterjet, binder jet as-sintered.
   A near-net process plus machining only the fits is usually cheaper than one tight process for the whole part
   [L16][X61].
5. **Screen by quantity** (economic bands; Fictiv and others) [X9][X10][X48][X70]:
   - 1 to 50: printing (FDM, SLA, SLS/MJF, LPBF), CNC, laser/waterjet + bend;
   - 50 to 500: CNC, sheet metal; urethane casting for plastic housings [X14];
   - 500 to 5,000: sheet metal, aluminium bridge molds, investment casting, custom extrusion;
   - 5,000 and up: steel injection molds, die casting, MIM (small steel parts, 20,000+ per year), powder metal, forging.
6. **Rank by cost** with: part cost = material + tooling / quantity + machine rate / production rate [X11][X32].
   Confirm with real quotes before committing tooling [X11].
7. **Then shape the part for the winner** (section 5 checklist and the sibling rules file), and write the process,
   build/pull direction and secondary operations into the SPEC so the gate can check it.

## 3. Capability table (condensed; full ranges and more rows in the research source tags)
| Process | Tolerance (in) | Min wall (in) | Tooling (USD) | Economic qty | Lead time |
|---|---|---|---|---|---|
| CNC mill 3-axis | +/-0.005 default, +/-0.001 feasible [X64][X25] | 0.031 metal, 0.059 plastic [X25] | none | 1 to about 500 [X10] | days [X9] |
| CNC turning | +/-0.005 [X66] | 0.020 [X66] | none | 1 to thousands (gen) | days [X66] |
| Swiss turning | +/-0.0005 to 0.001 [X18] | slender L/D to 10:1 [X18] | setup 2 to 8 h | 10,000+ [X18] | days to weeks (gen) |
| Wire EDM | +/-0.0005; position 0.001 to 0.002 [X67] | 0.010 [X67] | none | 1 to low hundreds [X67] | shop backlog [X67] |
| Waterjet | +/-0.003 machine avg, +/-0.010 service [X16][X64] | min hole about 0.070 [X27] | none | 1 to hundreds (gen) | days |
| Laser (fiber) | +/-0.005 under 12 in [X27] | hole about 0.5 x thickness [X27] | none | 1 to thousands (gen) | days |
| CNC router (FRC class) | +/-0.005 service; shop +/-0.005 to 0.010 (gen) [X27] | hole 0.125 [X27] | none | 1 to 50 (gen) | same day |
| Sheet metal bent | cut +/-0.005; across 2 bends +/-0.015 to 0.025 [X15] | 0.024 to 0.250 stock [X15] | low [X9] | 50 to 5,000 [X9] | 2 to 3 days [X15][X69] |
| Custom Al extrusion | Al Assoc. standard [X19] | uniform walls [X19] | die $400 to $2,000 [X54] | MOQ about 1,000 to 2,000 lb [X19] | die 3 to 4 weeks [X54] |
| Die casting Al/Mg/Zn | Al +/-0.010 + 0.001/in; precision +/-0.002 + 0.001/in; Mg +/-0.014 + 0.003/in [X5][X58] | about 0.030 small parts [X58] | $20k to $100k+ [X9] | breakeven 5,000 to 10,000, ideal 10,000+ [X10] | 3 to 12 weeks die [X10][X9] |
| Investment casting | +/-0.003 to 0.005 per in [X6] | thin OK (0.040 to 0.060 gen) | medium; none with printed patterns [X50] | 500 to 5,000 [X10] | 14 to 21 days with printed patterns [X50] |
| Sand casting | CT9 to CT13 [X21] | Al 0.10, Mg 0.13 [X53] | low [X34] | 1 to about 9,000 [X11] | short to medium [X51] |
| MIM | +/-0.3%, +/-0.1% selected [X48] | 0.040 min, 0.050 to 0.250 pref. [X48][X8] | about $10k to $100k (gen) | 20,000 to 200,000 per year [X48] | 6 to 12 weeks (gen) |
| Injection molding | +/-0.003 + 0.002/in [X26] | by resin, e.g. nylon 0.030 to 0.115 [X26] | Al $2k to $5k; steel $5k to $100k+ [X3] | 250 to 2,000 breakeven vs printing [X4] | 4 to 6 weeks [X2] |
| Urethane casting | +/-0.010 + 0.005/in [X14] | 0.040 [X14] | $200 to $1,000 [X55] | 1 to 250 [X14][X4] | about 10 days [X55] |
| Forging (closed die) | steel 1 lb -0.006/+0.018 [X23] | ribs low and wide [X23] | high (gen) | 300+ [X70] | dies 8 to 16 weeks (gen) |
| Powder metal (press/sinter) | +/-0.002 to 0.005 [X52] | avoid thin [X20] | $5k to $50k (gen) | 10,000+ per year (gen) | (gen) |
| FDM | +/-0.005 to 0.020 [X13][F31] | 0.047 [F2] | none | 1 to hundreds | hours |
| SLA | +/-0.002 + 0.1% [X65] | 0.008 print / 0.06 struct. [F28] | none | 1 to about 13,000 vs IM (one case) [X2] | same day [X2] |
| SLS / MJF | +/-0.010 + 0.0015/in / +/-0.012 + 0.002/in [X65] | 0.040 [P17][P25] | none | 1 to 250..2,000 vs IM [X4] | days |
| Metal LPBF | +/-0.003 + 0.001/in; machined +/-0.001 [X24] | 0.040 [X24] | none | 1 to about 60 vs sand casting [X31] | days [X76] |
| Binder jet | about 1%, min 0.020 [P31][P32] | 0.030 to 0.12 by size [P30][P31] | none | small parts in series, to about 100,000 [P33] | days to weeks (gen) |

## 4. Price vs quantity crossovers (worked examples, with sources)
- **Printing vs injection molding:** usual breakeven 250 to 2,000 parts [X4]. A large SLS housing (8.5 x 6.8 x 2.7 in)
  cost just over $200 printed; CNC was better from about 30, urethane or MJF best at 30 to 250, a $10k mold best above
  250 [X4]. A Formlabs SLA latch vs a $3,600 two-cavity mold broke even near 13,050 parts [X2]. Small knob: MJF
  $3.45 at 30 vs molded $0.80 above 2,000 [X4]. A $10k mold is $100 per part over 100 parts, $0.50 over 20,000 [X9].
- **Mold tiers:** printed mold about $100 for 100+ parts; aluminium $2k to $5k for 1,000 to 5,000; steel for 10,000+
  [X3]. Each side action adds about $1,000 to $2,000 to a mold [X1].
- **Urethane bridge:** silicone mold $200 to $1,000, about 25 to 50 shots (RTV) or 300 to 500 (HTV), about 10 days
  [X55][X14].
- **CNC vs casting:** CNC ideal 0 to 500; investment casting 500 to 5,000; die casting ideal 10,000+; 1,000 to 5,000
  per year is a grey zone settled by quotes [X10]. Sand vs die casting cross about 9,000 parts [X11].
- **Printed-pattern investment casting** beat CNC and DMLS for 1 to 25 stainless parts of about 6 x 5 x 2 in (qty 25:
  casting $2,260 to $3,390 vs CNC $14,300+ vs DMLS $39,980+) [X50].
- **LPBF vs casting:** a bracket in DMLS was 33% cheaper than sand casting at 30 units, breakeven 60 [X31];
  low-pressure die casting vs metal powder-bed crossed near 200 parts [X32].
- **MIM:** pays from about 20,000 per year (tooling $50k to $100k per [P34]); below that, binder jet is often cheaper
  [X48][P34].
- **Forging:** impression dies from about 300 pieces; open die 1 to 50 [X70].
- **Sheet metal vs machining:** no numeric crossover found; sheet for thin brackets and covers, machining for thick
  plate, precise bores and deep pockets; both live in the 50 to 500 band [X69][X9].
- **What this means at 100 to 2,000 units a year:** most metal parts sit in the CNC / investment casting /
  grey zone. Die-cast Mg housings (team plan) only pay if the die replaces heavy machining on every unit: at 2,000 per
  year a $20k to $100k die adds $10 to $50 per part in year one, so get quotes for die casting, investment casting
  and CNC from billet before committing (gen, from [X10][X9]).

## 5. Same part, two paths (FRC limited shop vs industry / production)
Each row: what to make it from in a team shop, what a production designer would do, and the shape changes that
go with each choice. "Polish" = what makes it look and work like a product, not an FRC part.

| Part | FRC limited-shop path | Industry / production path | Shape changes that follow |
|---|---|---|---|
| Swerve fork / wheel support | 7075 plate on a router or sponsor waterjet, bolted with spacers; or CF-nylon FDM for low load | Ti64 LPBF (stress relief + HIP, machine seats) at prototype; investment cast or forged 7075/Ti at volume; Mg die cast at 10,000+ | Router: R 0.0625+ inside corners for 1/8 tool, struts tie bolt and bearing holes [X42][X45]. LPBF: build so arms are in XY, teardrop lightening holes, 0.040 stock on seats [L1][L16]. Cast: uniform walls, draft, ribs, fillets (`../cast-mold-form/`). |
| Barrel cam / cam ring | FDM PA-CF or SLA Tough 2000 to prove motion, then 7075 on a 4th-axis or lathe + mill | Ti64 LPBF with the face gear integrated (team choice), machined track; at volume powder metal or MIM if small | Track is a wear surface: never a downskin, always machined [L38]. Printed proof: track in XY, 0.020 FDM gap [F32]. |
| Module plates, motor mounts | 1/4 in 6061/7075 on a router or sponsor waterjet; bearing holes cut under and reamed | CNC from plate with real pockets and chamfers, or one die-cast/LPBF housing replacing a stack of plates | Router: dogbones, onion-skin or tabs, 2 passes on 1/8 plate [X42][X43]. Production: merge plates that never come apart (DFA test) [X29]. |
| Spur gears, custom pinions | COTS WCP/REV/AndyMark gears; printed PC-CF only for low-load proof, never motor pinions [X40][X71] | Wire EDM (team standard) at prototype; hobbed or powder-metal gears at volume; MIM for tiny ones | EDM: inside radius over the wire radius, about 0.005 [X67]. PM: constant section along the press axis, no undercuts [X20]. |
| Pulleys | COTS, or FDM/SLS with metal hex insert, 6 walls [X40] | Molded nylon or die-cast zinc with molded-in hub at volume; SLS PA12 below a few hundred | Print axis vertical, flanges chamfered (team standard); molded: uniform walls, cored hub. |
| Shafts, spindles, pins, spacers | COTS hex stock cut to length; spacers bought or turned | CNC lathe; Swiss above about 10,000 per year [X18] | Turning: chamfer outside corners about 0.005 [X66]; retaining-ring grooves per standard. |
| Covers, guards, wire channels | 1/16 to 1/8 polycarbonate on router; FDM PETG | Injection molded (PC/ABS or nylon) with snaps from about 250+; urethane cast or MJF below [X4] | Molded: draft 0.5 to 2 deg, walls by resin, bosses 40 to 60% of the wall, snaps sized by strain [X26][X63][X47]. |
| Wheel / hub | COTS wheel and tread | Cast Mg or molded solid plastic (team note), split hub for tread | Cast/molded: ribs not mass, draft, ejector marks on hidden faces [X63]. |
| Servo / sensor brackets | FDM PETG-CF or SLS PA12 with heat-set inserts | Bent 5052 sheet metal at 50+; molded at thousands | Sheet: flange 4T, holes 2T from bends, reliefs [X15]. Print: insert bosses 0.080 per side [F3]. |

## 6. FRC shop reality (what the limited-shop path can assume)
- Routers outnumber mills in FRC shops (Omio, Velox, ShopBot, ShopSabre); Haas and Tormach mills next; waterjet and
  lasers mostly through sponsors [X44]. Printers: Bambu X1C / P1S most common [X71].
- Manual: bandsaw, drill press, manual mill, hand taps, hand or CNC brake for 1/16 to 1/8 bends [X38] (gen).
- Stock: 1x1, 2x1, 2x2 6061 tube with 1/16 to 1/8 wall, punched on 0.5 in pitch for #10 bolts [X35][X37]; plate
  1/8, 3/16, 1/4 in 6061 (7075 for strength); 5052 for bends [X39][X38]; 1/2 and 3/8 hex shaft [X35].
- Router rules: 1/8 and 1/4 single-flute carbide, about 2 passes in 1/8 aluminium, stepover 40% or less, inside radius
  = tool radius; tabs, screws through the part's own holes, or onion skin [X42][X43] (gen).
- Pocket plates with struts that run bolt hole to bearing hole, large radii, and leave the outer ring [X45].
- Services: SendCutSend laser and router about +/-0.005 [X27].
- COTS reference: SDS MK4i module is 7075 plates and steel gears, about 6.0 lb, about $370 [X73].

## 7. Industry polish not normally found in FRC 
- **Part count:** run the DFA three-question test on every part; aim for over 80% assembly efficiency; one product went
  from 6 parts to 4 and from 0.29 to 0.90 design efficiency [X29][X57].
- **Self-locating and mistake-proof:** asymmetric bolt patterns so a motor or cover fits one way; guide pins that
  protect seal faces; machined-in labels, not stickers; self-fixturing parts [X56]. One assembly axis, top-down [X29].
- **Consolidate with the process:** castings, MIM and molding fold bosses, ribs, brackets and logos into one part
  [X8]; LPBF merged 20 parts into one fuel nozzle [L28]; a custom extrusion can carry slots and snap tracks [X54].
- **Snaps instead of screws where service allows:** cantilever strain = 1.5 t y / L^2, under the material limit (ABS
  7%, nylon 4 to 15%; halve for printed Z) [X47].
- **Finish callouts:** anodise Type II (0.00007 to 0.001 in, dyeable) vs Type III hard coat (0.0005 to 0.006 in, wear)
  [X46]; molded finish by SPI grade, texture needs 3 to 5 deg draft [X62][X26]; gates and ejector pins on hidden faces,
  uniform walls to avoid sink [X63]; die-cast surface class on the drawing [X58].
- **One fastener size and drive across the product**, torque and threadlocker called out (gen; plugin already sets
  #10-24 BHCS default).
- **Design the look on purpose** (gen): continuous radii flowing between features, consistent edge breaks, ribs that
  read as structure, visible faces free of support marks, gates and parting lines.

## 8. Shape-for-process checklist (after the choice)
- Machined: inside radii, tool access, setups, hole depth limits: `../machining/` and plugin `dfm.md`.
- Plate, sheet, tube: kerf and taper, bend rules, hole-to-edge: `../sheet-plate-tube/` and plugin `dfm.md`.
- Cast, molded, forged, MIM, PM: pull direction, draft, walls, ribs, fillets, cores, machining stock:
  `../cast-mold-form/` and plugin `dfm.md`.
- Printed: build direction, overhangs, holes, walls, escape holes, inserts, stock on fits: `rules.md` here.
- Every choice records: process key, material, build or pull direction, secondary ops (ream, bore, tap, HIP,
  anodise), and why this process won (one line) in the SPEC.
