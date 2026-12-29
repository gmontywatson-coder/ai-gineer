# What good parts look like

Public reference designs, studied for shapes and habits, not tolerances. Use these when you shape a part:
pick the closest example, copy its habits, then run the process checks. Measurements are from the solids (est).
The reference files themselves are not in this repo.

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
A part is often cut from plate because the shop has a router. A product is not that stack, and it is not a
single blob grown around the mechanism either (`references/decisions.md`, `references/form.md`):
- Structure is the load path. A closeout is a separate thin shell. They share one silhouette, one radius
  family and one edge break, so they read as one object.
- Where two bodies meet, the outlines are tangent, or the joint is rolled (R0.125 into a wall, R0.375 on a
  shell), or one part sits proud or shy by 0.020 to 0.030. Never the raw intersection of a box and a cylinder.
- Ribs and even walls instead of thick blocks. Ribs follow the load and blend into the wall with the transition radius.
- Covers as thin molded or printed shells on bosses, with a lip, not a butt joint.
- Function in the part: vents, cable channels, alignment, a label, on the same gesture as the screws.
- Spokes and webs on big gears. Edges broken everywhere a hand, a cable or the eye meets them.
- A gusset is one flowing profile with large openings, not a rectangle.
Pick per part with `references/process-select.md`, and write the route on the part.
For plate and tube machines, wheel modules and mobile robots there are two more studied designs in `references/examples-robotics.md`:
open it only for that kind of work.
