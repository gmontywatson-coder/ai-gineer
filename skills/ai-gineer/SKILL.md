---
name: ai-gineer
description: Use when someone asks Claude to CAD, model, detail, check or update a part, mechanism or module (gearbox, fixture, enclosure, pulley, gear, plate, shaft, housing) for Onshape. Builds it spec-first in build123d in one global frame, checks clearances at nominal and worst case, looks at previews, and drops named STEP files into the module's Onshape source document so the team keeps Onshape's versions, comments and derived parts.
---

# AI-gineer workflow

Claude CADs "blind": it never needs the Onshape screen, it needs exact numbers and a way to check its
own work. So the geometry is code (build123d, Python), the numbers live in one SPEC, every build is
checked and previewed, and Onshape is where the team reviews, comments, versions and assembles.
The library is in `lib/aigineer` next to this file: `${CLAUDE_PLUGIN_ROOT}/skills/ai-gineer/lib` when installed as a
Claude Code plugin, or this skill's own folder when uploaded as a skill on claude.ai (add `lib` to `sys.path`).
It needs Python 3.12+ with `build123d` and `matplotlib` (versions in section 0). The stress
check also needs `gmsh` and `scikit-fem`; without them it says it was skipped and the hand calcs stand.
Read `references/standards.md`, `references/decisions.md`, `references/challenge.md` and `references/form.md`
before the first part of a session: decisions.md is the order of work and what exists, challenge.md is how inputs
are questioned, form.md is how the survivors meet. For a change to a part that is already accepted, read
`references/local-edits.md` instead, and those only where it turns on them. Read
`references/onshape-collab.md` before any drop to Onshape. Process knowledge is loaded on demand: open
`references/knowledge/INDEX.md` and read only the file a part needs.

## 0. Setup (once per machine)
- Needs Python 3.12+, `build123d` and `matplotlib`. If they are missing, ask the user before installing
  (`python3 -m pip install build123d==0.15.0 matplotlib==3.11.2`): it is an install on their computer. A working
  build123d 0.14 is fine too.
- For stress runs on the real shape: `python3 -m pip install gmsh==5.0.0 scikit-fem==13.1.0` (ask first, as above). gmsh may also
  need the system's OpenGL libraries on a bare Linux machine.
- Optional viewer: OCP CAD Viewer (VS Code) for live 3D. Not required: the library writes PNG previews.

## 1. The job, and a bias toward doubt
The job is the best part for what the user wants, not a faithful build of what they said. What the user says is
evidence about the problem, not the spec: it is how you learn what they are trying to do, so you can build a better
system than the one they described. Think like a hard design review: nothing is out of bounds, up to why the device
should exist at all, because a poorly built reason makes every requirement under it wrong.

Default to doubt. A constraint is a suspect until it shows a person who owns it and a reason that still holds here.
Every input is a hypothesis with a person's name and a cost: their words, a constraints file, an earlier design and
everything carried over from it, this plugin's defaults, and your own last decision. Stay curious about it at every
decision, not only at intake: whenever a number is forced by a given, ask whether the given deserves to force it, and
say what you find (`references/challenge.md`). Two kinds of given are held, not dropped: physical limits, which are
the law and are questioned only through their math and inputs, and a lock a named person confirmed, which stays
until they change it while the challenge list shows what it costs.

The order of work, at every scale (`references/decisions.md`):
1. Make the requirements less dumb: challenge every spec, especially from smart people or departments, and tie
   each one to a real person's name.
2. Delete the part or process. The best part is no part. About 10% coming back later is a sign the cut
   passed the obvious and a measured requirement broke. It is not a quota, and a cut that stays cut is a success.
3. Simplify or optimize only what survived 1 and 2.
4. Accelerate cycle time only after the design and the workflow make sense.
5. Automate last. Automating a flawed process makes failure faster.

## 2. Intake, then the challenge list, then the package (before any part)
1. Do the homework: the repo, earlier designs and, once the user says yes, the connected accounts you can open (Drive,
   Slack, mail and the rest; `references/investigate.md`). Ask for that yes once, at the start, naming the accounts and
   what you'd look for. Quote what you found. Never ask what you could have looked up. If the design
   turns on a principle the knowledge folder does not have, look it up and write the rule you used into the module
   notes. Do not invent it.
2. Run the intake as a design review (`references/intake.md`, `/cad-intake`): pointed questions, a few at a time,
   on what the most depends on, with the default in the same breath, until each requirement reaches a physical limit
   or a want a named person can state with no part, material or shape in it. Separate the want from a proposed
   material, process or shape; if the proposal fights the want, say so and ask whether it is a lock. Once the goal is
   clear, name the requirements and carried-over features that do not follow from it, and ask whether to drop them.
   Then restate the job in their words and wait for the correction.
3. Send the challenge list (`references/challenge.md`): every given tested for what it is for, what it costs, what
   hangs on it and what would beat it, the givens with the most depending on them first, carried-over parts
   included. Send the ones that should change as their own list, and write the table to the SPEC's `CHALLENGES`.
4. Package only, and stop: bought parts, frame, envelope, mass, service arrows, keep-outs. No teeth, covers or
   fillets until they say that package is the object, or "just go". Run `m.package_check()` on it: the sweeps,
   clearances, open space, interfaces, mass and each gear mesh (`m.mesh(mesh(...))`: center distance, face,
   bending and contact at the SPEC load) on plain envelopes, so what would kill the layout shows up now.
   Where Claude's 3D Builds is available, put the package on it for the person to drag, and read the sizes back
   into the SPEC (`references/3d-builds.md`).
The SPEC ends up with FUNCTIONS, INHERIT, LOADS, VENDOR_STEPS, SERVICE, INTERFACES, KEEP_OPEN, LOCKS, CHALLENGES
and DELETED. Project choices go in `<module>/CONSTRAINTS.md`; the plugin has no project defaults. This is what keeps
a build from guessing: a requirement nobody wrote down gets redesigned into something else, and a material offered
as the way to hit a want gets built while the want never gets written down.

## 3. Freeze the numbers (SPEC)
- One SPEC per module (`templates/SPEC_template.py` -> `<module>/spec.py`, plus a short `SPEC.md` in plain
  words: how the mechanism works). Units inches, one global frame (origin on the main axis at the
  floor or the mounting face, z up). Every number tagged (doc) vendor/standard,
  (calc) computed, (est) assumed. Bought parts with real vendor part numbers.
- In that same SPEC, before any solid, run `references/decisions.md` in writing: the requirement each
  body serves, what you deleted, and the one governor for what remains. A barrier that survives is a
  closeout, not a feature of the structure.
- Parts read numbers from the SPEC at build time (`import spec as S`). Never retype a number into a
  part file, never invent one feature by feature. A number the SPEC lacks: add it to the SPEC as (est)
  and list it under OPEN in the report.
- If the layout is still moving (another person or session is editing the SPEC), ask which revision is
  current and assert it in the build (`assert S.SPEC_REV == "C"`).
- A big revision starts clean unless the user says otherwise. Carry the decisions: the SPEC numbers, the
  constraints and who owns each, the ledgers, what was deleted and why, the bought parts and their STEPs, the
  layout as frozen numbers. Do not carry the old geometry code or load the old revision's exported parts to
  move them. Old code holds the old layout's workarounds (retries, patches, offsets for a part that has since
  moved), and each copy buries the next design under them. Write each section again from the SPEC, plain stage
  first. If the old code solved something hard, write down what it solved in the ledger and solve it again on
  the new geometry. A change to an accepted part (a pocket, a depth, less material) goes by
  `references/local-edits.md`: what may change is a constraint, everything else stays as accepted, the new feature goes on
  the finished part, one preview, one check, one release. One changed number is one command
  (`aigineer.edit release`, or the `edit-part` skill). The checked preview and the release are its two passes. It skips the
  intake and research of a new design, never the checks of what the change can reach.
- Feedback during the build gets the intake's treatment: a fix they propose is a candidate for the goal behind
  it. Name that goal, write it down if it is new, and build whichever way serves it and the other wants best
  (`references/intake.md`, Want, then proposal).

## 4. Build section by section, part by part
- Wrap the SPEC (`S = track(spec)`) and put each part's geometry in a function under `@part_cache`, the plain
  body and its detail as two functions (`plate(plate_plain())`). An unchanged part then loads in milliseconds,
  a change to one SPEC number rebuilds only the parts that read it, a late fillet change redoes only the detail,
  and the export writes DEPENDS.md (each SPEC entry and the parts it drives) and rewrites only changed STEPs.
  A part function reads the SPEC, its arguments, the library and project code; notes it writes for the report go in a
  declared log (`build_log`), or the cache cannot tell them from an input (`references/running.md`).
- Fine detail (teeth, threads, knurl, tread, cast blends) goes in `Part(detail=...)` on a plain body as big as
  the finished part, so iteration checks stay fast; the export draws it all and checks the finished part.
- Radii go in the sketch first (`rounded_prism`, `rounded_face`), flowing members are swept (`swoop`), and
  `finish` blends what is left before the exact cuts. Mark parts meant to flow `smooth=True` and read their
  stripe PNG (`references/form.md`).
- Follow the stages in `references/decisions.md`. Package first, and do not detail it until it is settled.
  Mechanism and structure stay plain solids until you have done the reconsider step in writing: every
  limit you added and the user did not lock, with its owner and its source (`references/investigate.md`),
  and which of those you deleted because they hurt the mass or the look. Finish (governors, process, `references/form.md`) only after that list exists.
- The first solid is the deleted one. Do not model a bulky part and plan a weight pass. That pass is
  how iterations get spent.
- Lay out in this order: bought parts and actuators first (motors, servo, bearings, wheel), with their
  removal paths; then the frame interfaces from the reference geometry; then gear rows and shafts in the
  space left; a closeout last, and only if a barrier survived decisions.md. It is its own body on the
  lightest process that meets it. It does not hug the sweep and it is not a wall grown off the structure.
  Leave the KEEP_OPEN zones empty. An actuator squeezed into leftover space comes out unfinished.
- Pick the process for each part before you draw it (`references/process-select.md`, sourced picker in
  `references/knowledge/additive-and-selection/selection.md`): what the part needs and the route it will really be made by, for the quantity and the shop in the SPEC, written with its reason as
  `route=`. Compare a second route when the person asks or the choice is open, not as a habit. The process follows the role. A closeout is sheet, a molding, or a thin ribbed
  shell unless `why=` names a load the lighter process cannot carry. Build the shape for the route this build is for, and borrow habits from
  `references/good-parts.md` so parts look like products, not stacks of plate. A shop with its own standard (a drilling grid,
  its own prices) is a fabrication profile: pick it with `use_profile(...)` before the first part (`references/profiles.md`), and only
  when that shop is the one making the parts.
- Make each part for its process from the first line: `references/dfm.md`, `references/molding.md` for molded parts. Milled: features on the main
  axes, inside corners at 0.030+ along the cutter (`tool_axes=`), constant radii. Die cast: pick the alloy (AL,
  MG, ZN), even walls in the alloy's range, draft 1.5 deg outside and 3 inside along the draw (`pull=`, slides
  after), no undercuts without a declared slide, fillets 0.06+ inside, ribs not mass, threads in bosses, as-cast
  tolerances (+/-0.010) except fits and datum faces, which are marked "machined" with 0.03 to 0.05 stock. Injection
  molded: pick the resin (ABS, PCABS, PC, PA66, POM, PP, PBT), one even wall in its range, 1 to 2 deg draft, inside
  radii half the wall, ribs 0.5 to 0.6 of the wall, bosses tied to walls, no undercuts without a slide. Other
  processes (sand, investment, permanent mold, MIM, forging, powder metal, printing, lathe work, fits, fasteners,
  gears, industrial design): open that area's `rules.md` and `checks.md` from `references/knowledge/INDEX.md`.
  Bearing bores carry `load=` (outer_rotating gets a press band); printed parts carry `build=`; give `volume=`
  when the quantity matters. Write `gdt=` (datums, fits via
  `fit_callout`, hole patterns via `position_callout`) on every part that locates another.
- Sections (core, gears, frame, actuation, ...) are one file each, `sec_<name>.py` with
  `build(m: Module)`. Start from `templates/section_template.py`. Parts are born in place (global frame);
  no local frames, so they drop into any assembly in position.
- Each part is one valid solid, added with `m.add(Part(pn, name, MAT, process, shape, group=..., role=...))`.
  `role=` is `structure`, `mechanism`, or `closeout` (one body, one role). The note on a structure starts
  with `governor:`. A metal closeout carries `why=`.
  The Onshape name becomes `"<pn> <name>_<MAT>"` (material suffix codes in `standards.py`: AL, FE, TI,
  MG, PA12, PC, XYZ, RES, BRZ, RUB, SC for space claims). `group` = motion group: parts in different
  groups move relative to each other and must clear 0.10 in.
- Carry over first: every INHERIT part and feature goes in as it was (`Part.keeps` names each feature, and
  `m.require(S.INHERIT, S.FUNCTIONS)` fails the build if one disappears). Follow the prototype's working
  mechanism and its simple parts. Never swap it for a textbook version. If you think it should change,
  ask, and don't change it in the build. When an INHERIT part conflicts, try the reference arrangement
  before resizing it. Any change to an INHERIT part needs the user's yes.
- Curves are real curves: arcs (`arc_sector`, `slot`, `cyl`), revolves (`rev_profile`), and splines.
  `poly_prism` turns sampled points into splines and keeps the corners sharp. Never approximate a curve
  with a handful of straight segments, and never leave a part ending in a sharp point or sliver.
- Parts meet the way `references/form.md` says. One silhouette. Joints are tangent, rolled with the house
  radius (R0.125 local, R0.375 on a shell), or a step of 0.020 to 0.030. Draw the radius in the profile.
  Do not leave the scar where two extrusions intersected. One radius family for the module. Edge break
  last: 0.020 chamfer on machined parts. A triangle plate butted into a round housing is not finished.
- Every gear, pulley, sprocket and wheel has its torque transfer feature (hex bore, spline, bolt circle,
  key, pins, or integral with the shaft) and says it with `drive=`. A free idler says `drive="idler ..."`.
- Bought parts are real: bearings only from `BEARINGS` or `add_bearing(..., link)` with the vendor page,
  motors and servos from the vendor STEP (`vendor_step`, `src="vendor STEP ..."`). No invented sizes, no
  guessed envelopes. If a STEP is missing, ask the user to send it.
- Strength: size every load-path part from SPEC LOADS with `strength.py` and record `sf=`. Under 1.0 fails
  the check; 1.0 to 2.0 is listed for review (sometimes fine). Above 4 on a structure is unused mass unless
  a fit or a catalog size is the governor. Also check deflection where alignment matters (`cantilever_defl`,
  `tube_defl`). Shape the section (`rectangular_shape_factor`) before you change alloy. A part that looks
  small fails here. A part that looks sturdy and has no governor fails the other way.
- Then check the part you actually built: run the load case on the real shape with `stress.fea` and
  `r.apply(part)` (`references/checks.md`). Hand calcs size a section; FEA finds the pocket, hole or corner the hand
  calc has no term for. Doubt both: the run compares two meshes and the hand calc, and says when they disagree.
- Fit chains get a stack-up (`stackup.stack`, `m.stack(s)`): gear centers, bearing end float, running gaps, hole
  patterns across parts. Center the nominal and take the driver out of the chain by design before tightening
  anything. Bolted joints (`joints.bolt_joint`) and bearings (`joints.bearing_life`, maker's C and C0) are checked
  with their loads, the same way: `m.joint(c)`.
- A bent sheet part is only real if its flat blank exists: the gate unfolds it and fails a blank that overlaps
  itself, a fold with no radius, a flange the brake can't hold (`references/checks.md`). Read the flat PNG it writes.
- An interface is finished in this pass: vendor pattern, pilot or removal feature, load path into the
  parent, edge break. Do not report a prism with holes.
- Detail to a usable part: real involute teeth (`spur_gear`, thinned for backlash), bearings as races and
  rolling band at the real seat (`bearing`), fastener holes at real tap/clearance drills, stock screw
  lengths (`stock_length`), retaining-ring grooves, process corner radii, chamfers. Lightening is not a
  later pass. The section was never solid.
- Fasteners, bearings, and which prototype to copy come from `<module>/CONSTRAINTS.md`. If it does not
  name them, ask or mark them OPEN. Do not reuse another project's sizes. `standards.py` holds catalog
  data (drill sizes, fit bands), not a team's preferred screw.
- Every gear, pulley and sprocket also gets a simplified model (`simple=`: OD disk with 0.020 grooves
  from root to pitch on both faces). Belts and chains get a space claim (`belt_space_claim`, material SC).
  Mesh partners outside the job appear as SC simplified disks.
- Every mesh in the SPEC has a mode: "running" (extra centre distance for efficiency where slop is fine)
  or "precise" (nominal, thinning only, little slop). Ask if the SPEC doesn't say which. The running extra
  depends on pitch: only +0.003 at 20 DP is confirmed. For any other DP, `mesh_extra()` returns an
  estimate marked "est"; put it in OPEN and the report for the user to confirm, or use the SPEC's `extra=`.
- Real tolerances: each part's process sets its surface tolerance (`PROCESS`), fits come from the SPEC
  or `FITS` with limits in the note, every designed gap must hold at worst case.
- When a joint, a guide, a drive or a touching surface could be made more than one way, compare the ways before detailing one
  (`references/ways-to-build.md`, `references/contact-surfaces.md`; `aigineer/weigh_up.py`, `riveting.py`, `slides.py`, `syncbelt.py`, `contact.py`, `tally.py`).
- Tolerances are a cost (`references/drawings.md`): every `gdt=` callout tighter than the process holds for free
  needs a reason in it (a fit or a stack), or the gate asks why. Made parts that go to a shop get a drawing
  (`drawing(part, path, stacks=...)`): the STEP plus one sheet with material, finish, the default block and only the
  critical features, each with its reason.

## 5. Check, LOOK, and do a second pass before you report
- Before the finish look, write the stage-4 list: constraints you imposed, the ones you deleted, and
  any you kept, with whose requirement. A part finished on a constraint you invented is not done.
- Long jobs run once in the background and report once (`python3 -m aigineer.job`): never poll or sleep on one. Focused SPEC
  views, checks against published neighbours, and what an INCOMPLETE run means are in `references/running.md`.
- Between edits, `m.check_changed()` reruns the same checks on what changed and everything it can reach, and reuses
  the rest. It looks for near faces with a mesh. Use it to iterate; it is advice, not the final word.
- After an export, the full STEP can open in Claude's 3D Builds as a viewer the person can click, section and
  explode (`references/3d-builds.md`). Their comments come back as feedback; the build stays the source.
- Run `m.export(out_dir, simple=True)`: it always runs the full check from scratch, and writes per-part STEP, the full and simple assembly STEP,
  BOM.csv, check.json, report.md, manifest.json (what changed since the last drop, and every file's SHA-256) and iso/top PNGs.
- Read the PNGs (and `render(m, path, only=[pn], elev=..)` close-ups of the part you just made) and
  compare them with what you meant. This catches silent failures numbers miss (a cut that went the
  wrong way, a missing window, a part floating). Also reject a filled envelope, a barrier built as
  primary structure, an interface that is still a plate, and flats meeting at a raw corner. Fix them in this pass.
- Fix every problem in check.json: clearance AND part quality (`m.quality()`: faceted curves, knife
  edges and points, boolean leftovers, thin walls, missing torque transfer, unsourced bought parts,
  SF under 1, missing role, a heavy closeout, a structure with no governor, a shell process filled solid,
  missing carried-over parts or features, untraced functions, DFM: sharp inside corners,
  no draft, deep holes, modified vendor parts; system: blocked service paths, missing frame-interface
  holes, parts in KEEP_OPEN space, intake locks not met). A part with any of these is
  not a good part, whatever the design question. `m.accept_quality(pn, why)` only for something deliberate.
- Trace every SPEC function: `m.trace("F1", [pns], "how it works")`, and compare it with the prototype.
  A function that is only a barrier is traced to the closeout, not to the structure.
- Do at least two passes (build, check, look, fix) and report only when quality is clean or every
  remaining flag is listed as a question. The passes fix mistakes. They are not where mass first comes out.
- Clearance details: bearing races of one bearing share a `kit`; rolling bands are
  `internal`. A gap smaller than 0.10 needs `m.running_gap(..., why=...)` with a reason; never widen an
  allow list to hide a miss.
- Verify interface numbers you can compute (centre distances vs SPEC, belt teeth vs a stock belt,
  stack heights) and print them in the report.

- Apply the SPEC's system checks in every build: `m.motion(...)` for every linkage's full travel,
  `m.reference(pn, ref_shape)` for redesigned load-path parts, `m.removal(...)` for each SERVICE step, `m.interface(...)`
  for each INTERFACES entry, `m.keep_open(...)`, `m.lock(...)` (section_template does it).
- A later pass never removes a FUNCTION, INHERIT feature, SERVICE path or INTERFACE hole; the
  gate fails if they do. "No need to copy exactly" frees the geometry, not the functions behind it.
  Unused mass was already gone before the first solid.

## 6. Drop to Onshape (no API calls by default)
Follow `references/onshape-collab.md`: import or Update the section STEP in the module's
"Claude source" document by browser, version it with the manifest's change list, and let teammates
derive from that version. Never edit the team's working documents; never spend Onshape API calls
(any Onshape connector or MCP tool) without the user's yes for that run.

## 7. Report (short)
What was built, part count, mass against the budget, top height / footprint / CG, check result at nominal and worst
case, part quality result, the function trace, the lowest safety factors and whether each came from FEA or a hand
calc, failing or reviewed stacks and joints, what you deleted and why, each governor,
the declared gaps, what changed since the last drop, the constraints you imposed and then deleted, the challenge list
(each given that was questioned, its number, and the user's answer or "waiting"), and the OPEN list: every (est) number the
result depends on and the questions only the team can answer.

## After every review
A review note stays in the chat. It is not written into this plugin. A choice about one product goes in
that project's `CONSTRAINTS.md` only. Change the plugin only when the user asks, and only with a rule that
is true for any user and names no product and no person.

## Rules that do not bend
- Intake before geometry. Carried-over parts, features and functions stay unless the user changes them.
- Question, delete, then size (`references/decisions.md`). The first solid is already the light one.
- Good parts every time: true curves, no points or slivers, torque transfer on every rotating part, real
  bought parts (never modified), sized for the loads and the stiffness, one role per body, makeable by their process (references/dfm.md), with
  datums and fits on every locating part, interfaces finished. The design can be wrong and get changed later; the parts can't be bad.
- 0.10 in between parts that move relative to each other unless the SPEC names a smaller designed gap.
- Inches. Model numbers are inches; `export_step(..., unit=Unit.IN)` writes the file at true size
  (the STEP header says mm; Onshape reads the size correctly). Check one part's bounding box after a
  change to the exporter.
- Each helper or subagent writes only its own section files; the SPEC and the library change only on
  purpose, with the change noted in the SPEC.
- If the project has a policy on AI-written reports, follow it: produce CAD, numbers and checks, not report prose.
