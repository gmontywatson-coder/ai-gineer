---
description: How to pick a cast, molded or formed process for a part by quantity, material and shape, with cost, tooling lead time and low-volume bridges (FRC shop to production)
---
# Picking a process: cast, molded and formed parts

Quantities are total parts of one design. Source keys in sources.md. Machining, printing and sheet metal are other
areas; they appear here only as the alternative to compare against.

## 1. First three questions
1. **Material**: plastic, light alloy (Al, Mg, Zn), steel/stainless/Ti?
2. **How many** in the life of the design (a season: 4-20; selling modules: 100s to 1,000s a year)?
3. **Shape**: constant section (extrusion), round cup (impact extrusion, spin, draw), 2.5D along one axis (PM,
   extrusion cut to width), thin-walled box with ribs (molding, die casting), small and intricate (MIM,
   investment), big and hollow (sand), fatigue-loaded solid (forging)?

## 2. Picker by quantity
| qty | plastic | light alloy | steel / Ti |
|---|---|---|---|
| 1-20 | print (SLA/SLS/FDM) or CNC | CNC billet; printed-sand casting for big hollow housings | CNC; printed-pattern investment for complex parts |
| 20-100 | CNC POM/PA for loaded parts; **urethane cast** cosmetic covers (20-50 per mold); SLA printed mold for PP/TPU/POM/ABS | CNC; printed sand; open-die forged blanks | printed-pattern investment (5-15x cheaper than CNC in [HB-cast]); open-die blanks |
| 100-1,000 | aluminum mold (from about $1.5k, 1-3 wk) | permanent mold from about 300; CNC still competes | wax-die investment from about 50 |
| 1k-5k | aluminum mold, steel inserts for glass-filled resin | permanent mold / LPDC; die casting from about 500-2,000 for simple dies; custom extrusion | investment; precision Al forging from 50-500 |
| 5k+ | steel mold (P20, H13) | die casting (Zn small/precise, Mg lightest, Al general) | forging; MIM under 3.5 oz at 20k+/yr; PM for 2.5D gears and bushings |
Sources: [FV-cost], [XM-break], [PL-alu], [FL-imcost], [WIKI-pm], [ENG-hpdc], [HB-cast], [NIST-al], [MDDI-mim].

## 3. Cost and lead time at a glance
| process | tooling cost | tooling lead time | tool life | sources |
|---|---|---|---|---|
| SLA printed mold | about $100 resin | 1-3 days | PP 90-1,500; ABS/POM 60+; PA66 12; PC 4 | [FL-imcost], [FL-pim-cond] |
| Urethane (silicone) | $200-1,000 | about 10 days to parts | 20-50 parts | [FL-vac], [SS-ure] |
| Aluminum IM mold | $1.5k-15k | 1-3 weeks | about 10k shots (SPI 104) | [PL-alu], [FV-life] |
| Steel IM mold | $5k-100k+ | 4-8 weeks | P20 50-100k; H13 0.5-1M | [FL-imcost], [FV-life] |
| Example PA66-GF30 tool | Al $13.5k / Al+P20 $17k / P20 $21k | 3 / 4 / 5 weeks | | [RJC-tool] |
| Die cast die | $3k-100k+ (Zn 0.8x, Al 1x, Mg 1.3x) | Zn 5-8 wk, Al 6-8, Mg 7-9 | Zn 1M, Mg 400k, Al 200k | [ZN-dc], [RD-dccost] |
| Printed sand mold | none | days | one mold per part | [FAB-sand] |
| Sand pattern | cheapest casting tool (no $ found) | weeks | thousands | [EE-cast] |
| Investment wax die | pays above about 50 parts | 2-6 weeks | | [HB-cast] |
| Permanent mold | between sand and die cast | | 10k-120k | [WIKI-pm] |
| MIM tool | like a plastic mold (no $ found) | | | [MD-mim] |
| Forging die | not public; precision Al 2-4x normal | several weeks | | [WEL], [NIST-al] |
| Extrusion die | $500-5,000 | a few weeks; MOQ 500-2,500 lb | | [AEC-lim], [XM-extfaq] |
| Impact extrusion | (no $ found) | | runs from about 3,000 | [ASM-impact] |

## 4. Rules of choice that matter for mechanism parts
- **Steering and drive housings (box with bores and ribs)**: CNC billet now; draw it as a die casting (Al 380 or
  AZ91D) so it can move to a die at volume. Bearing bores and gear-centre faces are always machined after casting.
- **Fatigue-loaded forks, yokes, uprights, wheel hubs**: forging beats casting (grain flow) [FIA-cmp]; at low volume,
  CNC from bar in a forging-like shape (ribs, webs, growing fillets) so a forge can take it later.
- **Covers, guards, encoder housings**: urethane cast for 20-50 units; aluminum mold beyond that. PC or PA-GF30.
- **Gears**: CNC/EDM steel or Al now; POM or PA molded for light-duty gears at volume; PM steel gears (AGMA 6-8) at
  thousands, 35-50% cheaper than wrought in [AGMA-pm2]; MIM for tiny complex steel gears.
- **Bushings and spacers**: oil-filled sintered bronze (buy them); molded POM; never a plastic part as a long-term
  spring.
- **Rails, frame members, constant-section brackets**: stock FRC tube (REV MAXTube, WCP) + machining [REV-tube],
  [WCP-tube]; a custom 6005A or 6061 extrusion once 500-2,500 lb is worth ordering (die only $500-5k).
- **Round motor or sensor cans**: impact extrusion at 3,000+; spinning for 1-1,000; turned from tube before that.
- **Small intricate steel parts (pawls, dogs, latches)**: wire EDM or CNC now; MIM at 20k+/yr; investment at 50+.
- **Heat treat, weld or crash load on an Al casting**: low-pressure or permanent mold (A356-T6), or vacuum HPDC with
  a structural alloy; never plain die casting [ENG-hpdc], [FR-sila].

## 5. Bridges for an FRC shop with few machines
- **Printed molds**: with an SLA printer (Form) and a benchtop press (HoliPress, Galomb, APSX), PP, TPU, POM and ABS
  parts in a day; 60-1,500 shots [FL-pim], [A3D-press].
- **Urethane casting** needs only a printed master, silicone and a vacuum pot: 20-50 cosmetic parts [FL-vac].
- **Printed investment patterns** (SLA castable or FDM PLA) sent to a casting house: steel, stainless, Al or Ti in
  2-3 weeks with no tool [HB-cast], [FL-invest].
- **Printed sand molds** through a service bureau for big Al housings [FAB-sand].
- **Printed-resin forming dies** for 18-22 ga steel brackets on a small press [FL-sheet].
- **Stock extrusions** before custom dies; open-die forged blanks before closed dies [SCOT-cost].
- Whatever the bridge: design the part to the production process's rules from day one (rules.md s13), so the
  bridge part and the production part share one CAD model.

## 6. When NOT to use these
- Under about 20 parts of a metal part with fits everywhere: machine it; casting saves little when every face is
  machined anyway.
- Any part that will change shape next month: no hard tooling; use the bridge.
- Plastic where creep, heat over about 180 F or a bearing bore must hold H7: aluminum or a metal insert.
