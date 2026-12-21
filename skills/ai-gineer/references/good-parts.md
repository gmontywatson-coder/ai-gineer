# What good parts look like

Public reference designs, studied for shapes and habits, not tolerances. Use these when you shape a part:
pick the closest example, copy its habits, then run the process checks. Measurements are from the solids (est).
The reference files themselves are not in this repo.

## FRC: SDS MK4N swerve module (Dec 17)
Simple and proven. Its tolerances may not be right for your part, so take shapes, not fits.
- **Plates 0.25 to 0.313 thick**, profile cut, all inside corners R0.125 (a 1/4 in tool): the main plate is
  6.69 x 6.69 x 0.313 with a grid of edge pockets; the top motor plate 4 x 8 x 0.339 is truss-pocketed with rounded
  webs. No sharp inside corner on any plate along its thin axis.
- **Hole habits:** #8 clearance (0.177) for most bolts, 1/4-20 tap (0.201) and #10-32 tap (0.1495) where a plate is
  threaded, bearing bores as plain round bores.
- **Brackets** (fork and wheel brackets, about 2 in cube) are machined blocks with a few angled faces, R0.125 to 0.4
  inside corners, 0.257 and 0.377 holes.
- **Gears:** the steering gear is a web with spokes, not a solid disk; compound gears share one hub; small gears take
  hex bores. Outside edges broken R0.010 to 0.020.
- **Spacers and standoffs** do the stacking; a shoulder bolt is the wheel axle.

## FRC: team 190 robot (Onshape, read only, Dec 17)
- **Truss plates:** cross members and gussets cut as Warren trusses (triangle pockets with rounded corners), with a
  row of bolt holes along each edge so one plate fits many positions.
- **Slotted tube:** 2x1 and 3x1 tubes with rounded lightening slots and hole patterns, tube plugs at the ends,
  #10-32 through bolts.
- **Bearing hats and round spacers** on 3/8 hex and ThunderHex shafts; flanged bearings in plates.
- **Big organic gussets** on the end effector: flowing outlines with large pockets, not rectangles.
This doc is a top-level layout with linked subassemblies; for a closer look at one part, ask the user to export that
part's STEP from Onshape.

## Industry: jackhammer (Dec 17, 289 solids)
Many processes in one product. See `references/molding.md` for the molded parts.
- **Cast gear and crank case** (largest part, about 4.8 x 9.6 x 4.8): finned, bosses tied by ribs, bearing seats in
  the casting, a molded cover on top.
- **Barrel** cast with a flange; **piston and connecting rod** machined or forged; **crankshaft** with an eccentric
  and a counterweight plate.
- **Molded housings** (handle clamshells, motor cover, end cap, fan, brush cage, trigger, switch body, strain
  relief): even 0.08 to 0.13 walls, ribs, molded-in vents and fan.
- **Helical gears** on the motor and crank (quieter than spur at speed).

## Habits to bring to your parts
FRC parts are cut from plate because the shop has a router. A product is not that stack, and it is not a
single blob grown around the mechanism either (`references/decisions.md`, `references/form.md`):
- Structure is the load path. A closeout is a separate thin shell. They share one silhouette, one radius
  family and one edge break, so they read as one object.
- Where two bodies meet, the outlines are tangent, or the joint is rolled (R0.125 into a wall, R0.375 on a
  shell), or one part sits proud or shy by 0.020 to 0.030. Never the raw intersection of a box and a cylinder.
- Ribs and even walls instead of thick blocks. Ribs follow the load and blend into the wall with the transition radius.
- Covers as thin molded or printed shells on bosses, with a lip, not a butt joint.
- Function in the part: vents, cable channels, alignment, a label, on the same gesture as the screws.
- Spokes and webs on big gears. Edges broken everywhere a hand, a cable or the eye meets them.
- Team 190's "big organic gussets" are the outline to copy: one flowing profile, large openings, not rectangles.
Pick per part with `references/process-select.md`: the industry route for the design, the FRC shop route for
the prototype, both written on the part.
