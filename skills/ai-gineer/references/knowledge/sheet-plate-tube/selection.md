---
description: How to pick between laser, waterjet, plasma, router, punch, bending, tube, welding, riveting and bolting for a part, with the industry path, the limited FRC shop path, and design-polish ideas
---
# Picking a sheet, plate or tube process

Read with rules.md (numbers) and checks.md (gate). Source keys in sources.md. "Industry" = a company buying parts from
job shops or making them in volume. "FRC shop" = a team with a router, drill press, band saw, hand brake and
maybe a lathe, plus online vendors.

## 1. Which cut process (flat profile, 2D part)
| if the part is... | pick | why | not |
|---|---|---|---|
| metal sheet <= 1/4, tight-ish holes, any quantity | fiber laser | fastest, cheapest per part, +/-0.005-0.010, small holes | waterjet (slower, costs more) |
| aluminum 1/4-1/2 with bearing bores | waterjet or laser + ream | waterjet has no HAZ; laser fine with reamed bores | plasma |
| aluminum or steel > 1/2, titanium, CF, G10, anything heat-sensitive | waterjet | any material, no HAZ | laser past ~1/2 |
| steel brackets/frames 1/4-2, holes can be drilled after | plasma (HD if possible) | cheapest machine and cut | for precise parts |
| polycarbonate, HDPE, UHMW, Delrin | router | clean edge, no melt | CO2 laser (PC chars) |
| acrylic panel, signage | CO2 laser | flame-polished edge | waterjet (chips) |
| 10,000+ identical sheet parts with forms | turret punch + brake | cents per part, forms louvers/dimples | laser (slower in volume) |
| FRC plate, in-house this week | router, 1/8-1/4 Al | the team owns it; plan corner R and bores to the bit | |
| FRC plate, no CNC | SendCutSend/OSH Cut (laser or router) or print-glue-drill | 2-5 days, cheap | hand layout for anything with bearings |
[HYP-CHOOSE] [SCS-HOW] [XOM-PC] [PL-PUNCH] [CD-WJ]

## 2. Flat plate, bent sheet, tube, or machined?
- Bent sheet beats a pocketed plate for brackets, covers, electronics trays and anything box-like: a 0.090 5052 bent
  channel is lighter and stiffer than a pocketed 1/4 plate. One bend replaces two parts and four fasteners. [PL-SM] (gen)
- Plate beats sheet where bearings sit (it holds a bore), where a part carries load in its own plane (gearbox and arm
  side plates), and where the shop has no brake.
- Tube beats plate for long members in bending or torsion (frames, arms, elevator stages): 2x1x1/16 is ~0.035 lb/in.
  Use plate only to connect tubes (gussets) and hold bearings. [WCP-FRAME]
- Machine (mill/lathe) when a feature needs better than ~+/-0.003, a 3D shape, a blind pocket, or a thread you can't
  get from hardware. Cut plate first, then machine only the critical bores (hybrid is common). (gen)
- Extrusion (custom profile) only in volume: die ~$1-5k; T-slot (80/20) for fixtures and carts. [8020]

## 3. How to join
| joint | pick when | avoid when |
|---|---|---|
| bolts (#10/#8, nyloc or Loctite) | must come apart, carries tension, needs adjustment | dozens of joints in thin wall (use rivets) |
| blind rivets (3/16 Al in 0.196) | FRC tube-and-gusset frames, fast, light, cheap | joint pulls apart in tension, must be serviced |
| PEM / rivnut | thread needed in sheet or thin wall | wall too thin for the part (check min t) |
| tab-and-slot + rivets or bolts | self-locating sheet assemblies, few fixtures | loose tolerance processes (plasma) |
| TIG weld (aluminum) | permanent frames, chassis, production with fixtures | bores within 1 in (HAZ), field repairs, no welder |
| MIG/TIG steel | carts, fixtures, heavy brackets | weight-critical robot parts |
| adhesive (structural epoxy, VHB) | panels, mixed materials, no holes allowed | peel loads, heat |
[CD-RIVET] [PEM] [ESAB-T6] [SCS-TAB] [CD-WELD]

## 4. Industry path vs FRC limited-shop path
| decision | industry | FRC limited shop |
|---|---|---|
| sheet parts | laser + press brake at the vendor's real radius; PEM hardware; powder or anodize | SCS bent 5052, or flat parts + hand brake (r ~1-2t, 1/8 max by hand) |
| plate | waterjet or laser, ream bores, anodize | router 1/8-1/4 Al with a bore test plate; or vendor |
| frames | welded tube, fixtured, machined after | 2x1 tube on the 0.5 grid + gussets + rivets, one bolt per joint |
| bores | machined, +0.0005 | router with tuned offset, or cut under and ream on a drill press |
| threads | PEM, rolled, tapped in plate | tapped 1/4 plate, rivnuts, nyloc through-bolts; never tap 1/16 wall |
| finish | anodize Type II, bead blast, chem film for grounding | raw or vendor anodize; Scotch-Brite; mark parts |
| tolerance stack | GD&T datums, CMM | slots on one part of each joint for adjustment |

## 5. Product polish: what makes a part look like a product, not a robot part
These are the moves that make a part look designed. Each is cheap at a vendor and rare in FRC.
- Bend instead of pocket: a flanged edge (one 90 deg return of 0.25-0.5) stiffens a plate more than any pocket
  pattern, and looks finished. [PL-SM] (gen)
- Dimpled or flanged lightening holes (punch or SCS dimple service): rigid, light, aerospace look. [SCS-DIMPLE]
- Beads and ribs on flat covers instead of thicker stock. [GEO]
- One corner radius family: e.g. all outside corners R 0.25, inside R = bit or 0.125; pocket radii match. Consistent
  radii read as designed. (gen) (see design-and-elements folder for the language)
- Tab-and-slot self-location: parts only go together one way; fewer fixtures, no measuring. [FIC-TAB]
- PEM nuts/studs instead of loose nuts: clean faces, captured threads, faster assembly. [PEM]
- Hidden fasteners: countersunk or flush-PEM on the visible face, heads on the inside. [SCS-CSK]
- Finish as a feature: bead blast + clear or black Type II anodize; hard anodize (Type III) on wear faces; 5356 filler
  so welded parts anodize evenly; chem film where grounding matters. [5FLUTE] [FAB-FILLER] [FIC-CHEM]
- Edge breaks everywhere you touch (>= 0.015), and deburred laser nubs placed on hidden edges. [OMW] [OSH-MJ]
- Formed sheet enclosures (U + lid) around electronics instead of a plate stack with standoffs.
- Engraved or etched part numbers and logos (laser etch), not cut-through text.

## 6. Quick decision recipe for the plugin
1. Is it mostly 2D (one thickness, profile + holes)? -> cut plate. Pick the cutter by table 1 from material and t.
2. Does it want to be a box, channel, or flange? -> bent sheet in 5052 (or steel). Check vendor radius and min flange.
3. Is it long and loaded in bending? -> tube (2x1/1x1, 1/16 wall first); plate gussets.
4. Does a feature need better than the process tolerance? -> add a machining op on that feature only, note it in gdt.
5. How does it join? -> table 3. Weld only if the bores are > 1 in away or machined after.
6. Finish? -> table in rules.md section 6; size fits for growth.
7. Limited shop? -> swap in the right column of table 4 and re-run checks with process router, or tube_grid if the shop drills to that grid (`../../profiles.md`).
