# How parts meet

Read this while you shape, not after. `references/decisions.md` decides what exists. This decides how the survivors
touch, so a module reads as one object instead of a pile of prisms. The long version, with sources, is
`knowledge/design-and-elements/rules.md` section 1. This page is the part you actually do. The gate checks the
two things a photo shows immediately: raw square corners, and radii that are not one family (`quality.form_issues`).

The touch is not a style pasted on at the end. Apple, Formlabs and the flight hardware that looks finished all
do the same few things: one silhouette, surfaces that meet tangent or on a line you meant, and a handful of
radii repeated until the eye trusts them. Rams' rule underneath it: if a radius is not from that list, it is
ornament, and it goes.

## 1. One silhouette

Before any boss or pocket, the module has one plan shape. A rounded rectangle, a D, a lozenge. Secondary bodies
(a motor, a gearbox, a support) sit inside that shape or tangent to it. They do not stick out as their own rectangles.
A boss, a screw, a label never breaks the outline.

## 2. Meet tangent, or on purpose

Two bodies never keep the scar where the booleans hit. When a plate, a boss or a pod meets its neighbor, one of
these is true:

- The outlines are tangent. The plate edge rolls into the housing radius. A triangle butted into a cylinder is
  not finished, even if the holes are right.
- Or the joint is rolled with the house transition radius, so the highlight runs from one face onto the next.
- Or the joint is a step you meant: one part proud or shy by 0.020 to 0.030, or one reveal 0.040 wide run
  continuously. Never almost flush. Almost flush looks like a miss.

Draw the radius in the profile (an arc in the sketch, a revolve, a sweep, a loft). `fillet()` on the wreckage of
a boolean is the fallback, and it is circular, which is enough when it is tangent and from the family. Do not
stop at the intersection and call it a part.
The tools, in the order to reach for them (`shapes.py`):
- `rounded_prism(pts, r, z0, z1)` / `rounded_face(pts, r, plane)`: corners rounded in the sketch, a radius per
  corner, shrunk to fit and logged when a side is too short. Every edge it rounds is one the kernel never has to
  fillet. Revolves and sweeps take the same rounded faces.
- `swoop(path, w, h, taper=...)` with `arc_path(...)`: a member that flows around a keep-out is a rounded section
  swept along a smooth path, not a box cut and filleted. Put the path at keep-out radius + clearance + half the
  section, taper it toward where the bending is lowest, and let the clearance check confirm it.
- `finish(plain, inside=, outside=, keep=, cuts=)`: the fillet planner for what the sketch could not reach. Inside
  corners first, then outside, bigger radii before smaller, seats and datums kept exact, exact cuts last.
- `Part(..., smooth=True)` (or "g2" for a curvature-continuous form): the gate looks for creases (faces that meet
  almost, but not quite, tangent) and the export draws `<pn>_stripes.png`. Read the stripes: they should run
  smooth across every blend.
Order the detail so the blends are easy: plain body, then its blends, then the bores, pockets and holes that have
to stay exact. A blend that must run into a bore is the one the kernel breaks. Use `safe_fillet(body, edges, r,
tag=pn)`: it tries the edges together, then chain by chain, then edge by edge, stepping the radius down to half,
and logs every reduced or sharp edge with its location. Those land on the part as review items, so a sharp edge
is a decision someone makes, not one that slips through.

## 3. One radius family

Three radii for the whole module, about 3x apart. House, unless the intake names others:

| Job | Size | Where |
|---|---|---|
| Edge | 0.020 chamfer, or R0.030 | every exterior edge a hand, a cable or the eye meets. Machined parts: one chamfer tool, not a fillet per edge |
| Transition | R0.125 | a boss into a wall, a plate into a housing, a rib root |
| Shell | R0.375 | the outer silhouette, on cast, molded and printed parts |

Nothing else. Two radii within 30% of each other look like a mistake. A functional fillet that a bearing or a
process forces (the cutter radius in a pocket, the max fillet under a bearing) is allowed and named in the note.
It does not become a fourth "look."

Soft on the shell, crisp at a datum. Fillets on every edge read cheap. Sharp on every edge reads like a sketch.
Spend a real blend (a conic or a curvature fillet, Rho about 0.4 to 0.5) only where the process is already free:
a casting, a molding, a print. On a 3-axis plate, a chamfer is the refined edge. G2 on a milled part is how you
waste a setup.

## 4. One gesture

Pick one line and obey it. A band of constant width around the module, or one arc everything else is concentric
to. Other edges are parallel, concentric or tangent to it. Angles snap to 0, 15, 30, 45, 60, 90. A motor plate
is not an arbitrary triangle: its sides are tangent to the motor and to the housing, or they follow the band.

Repeat two or three sizes (wall, band, boss) on every part in the module. Neighboring parts share the edge break
and the transition radius. A cover in one language and a case in another look bolted together, because they were.

## 5. The gap between parts is designed

A lip or a shadow line, not two flats butted. Screw heads one style, sunk 0.010 to 0.020, sitting on the gesture
(a circle or the band), not scattered. One head, two thread sizes, three lengths. The fasteners are part of the
drawing, not hardware dropped on at the end.

## 6. Order

Delete first. Then draw the silhouette with the shell radius already in the profile. Then the transitions. Then
the edge break, last, once the faces are frozen. A radius added to hide a bad intersection is the ornament
rule 1 already deleted.

## Sources

Rams, ten principles (as little design as possible; nothing arbitrary): the rules in section 1.1 of
`knowledge/design-and-elements/rules.md`. Radius family, reveal, proud-or-shy, fillet order and G1 versus G2:
same file, sections 1.2 to 1.5, checks ID-01 and ID-02. Continuity: Onshape fillet tech tip and Fusion fillet
order, cited there as ID6 and ID9. The sizes are a starting family. The project can name another. The rule that there is one
list, and parts meet tangent or on a step, is not.

## Engineering exceptions (the gate knows these)

A part passes as what it is. `quality.form_issues` and `quality.role_issues` skip or soften these, and nothing else:

- Toothed parts (gear, pinion, pulley, sprocket, rack, ratchet, pawl, spline, dog, or teeth cut on a shaft or hub,
  named like "integral 17T"): tooth flanks, tips and engagement edges are form-cut and stay sharp. Tip break is a
  drawing note. Their root and tip radii come from the cutter, so the radius family is not checked on them.
- Electronics (`pcb_fab`, FR4, a PCB): board edges are routed; a board has no structural role. No role or form check.
- Cut plate, sheet and tube (laser, waterjet, plasma, router, punch, sheet metal, tube): face-to-side edges are a
  deburr note on the drawing, not a modeled chamfer. Only the plan corners (edges along the thickness) are checked.
- Machined parts: the radius count is `dfm.machining_issues` (by tool), so form does not count it twice.
- A functional sharp edge the part names in its note, `sharp edge: <why>` (a seal or scraper lip, a datum edge,
  a timing edge): listed for review instead of failing.
- A structure above SF 4 whose note names a governor other than stress (`governor: stiffness ...`, a fit, a
  catalog size): the high SF is expected and is not flagged.
- An edge-break chamfer is not a new machining direction (`dfm.angled_features`).
