# AI-gineer: a Claude Code plugin for team CAD that ends up in Onshape

Claude builds parts as code (build123d) from one SPEC, checks them, looks at previews, and writes named
STEP files. The team imports or updates them in one shared Onshape "Claude source" document per module
(no API calls), versions each drop, and derives parts from those versions into the design documents.
Comments, branches, assemblies and drawings stay in Onshape.

## What is inside
- `skills/ai-gineer/SKILL.md`: the workflow (intake questions first, SPEC, section by section, check and look
  with a part-quality gate and a second pass, drop, report).
- `skills/edit-part/SKILL.md`: a short one for changing one thing in a part that already exists, so a small edit doesn't load the whole workflow.
- `skills/ai-gineer/lib/aigineer/`: the library: involute spur gears with backlash thinning, simplified
  gear/pulley disks, HTD/GT2 pulleys with flanges, belt space claims and stock-length centre
  distances, bearings as races, stock-length screws, the part registry (names with material suffix,
  BOM, mass/CG), clearance check at nominal and worst case, STEP export at true size, change manifest,
  PNG previews, and a FeatureScript file that turns SPEC numbers into Onshape variables. Also: true arcs
  and splines for every curve, vendor STEP import, real-bearing rules, quick strength sizing, and a
  part-quality gate (faceted curves, knife edges, leftovers, thin walls, torque transfer, sources,
  safety factor (under 1 fails, 1 to 2 for review), carried-over features, function trace), DFM checks
  per process (inside corners, die casting and injection molding: draft inside and out, undercuts, walls by alloy, fillets, cores and as-cast tolerances; deep holes, setups, plate and sheet-metal hole rules, unmodified vendor
  parts), GD&T callouts written to DRAWINGS.md, and system checks (service paths and linkage travel by sweep,
  frame-interface holes, open space, decided sizes).
- Engineering checks that doubt their own answers: stress on the real shape (FEA, compared across two meshes and
  against the hand calc), tolerance stack-ups (worst case and statistical, the driver named, the loosest tolerances
  that still work), bolted joints (preload, thread strip in soft materials, slip, separation, a starting torque)
  and bearing life, gear meshes (center distance, face, bending and contact), and one-page quote-ready drawings that
  keep tolerances loose unless a fit or a stack says otherwise.
- Checks in the order that saves the most time: the ones that can kill a layout (sweeps, clearances between moving
  groups, interfaces, mass, gear meshes) run on plain envelopes at the package stage (`m.package_check()`); while
  iterating, `m.check_changed()` remeasures only what a changed part can reach and reuses the rest; every export
  runs the full check from scratch.
- Builds that redo only what changed: `@part_cache` part functions keyed on their code, arguments and the SPEC
  numbers they read (DEPENDS.md lists what each number drives), plain and detail stages cached apart, unchanged
  STEP files kept, and `safe_fillet` that steps a radius down and logs every edge it could not blend.
- Edits that stay where they were asked for: an accepted part is the starting point, `CHANGE` in the SPEC says where material may go or come, and
  the gate compares old and new solids and fails on anything outside. A one-value change previews in a copy in seconds (`aigineer.edit`), with before,
  after and what moved in one picture, every export says what differs from the last release and where, and `aigineer.handoff` packs a section so another engineer can edit it from a clean folder.
- Checks that run side by side and are never called clean when one is missing, exact geometry identities behind every saved
  result, a time report beside each export, one-page job summaries instead of log watching, focused SPEC views, and early checks
  against neighbouring sections' published solids (`references/running.md`, `qualification/`).
- Smooth shapes without fighting the fillet kernel: corners rounded in the sketch, swoops swept along a path
  around a keep-out, a fillet planner (inside before outside, big before small, exact cuts last), and a
  smoothness check with a reflection-stripe render.
- Choosing how to build a thing before detailing it: joints, guides, toothed belts and touching surfaces laid out more than one way
  and weighed for one builder, with what would turn the choice round (`weigh_up.py`, `riveting.py`, `slides.py`, `syncbelt.py`,
  `contact.py`, `tally.py`; `references/ways-to-build.md`, `references/contact-surfaces.md`).
- A shop's own standard as a choice, not a default: fabrication profiles (`use_profile("grid_tube")`) hold a drilling grid, prices and
  hours, or product names; without one, only general rules apply (`references/profiles.md`).
- Claude's 3D Builds as a viewer for any export (parts named, colored and weighed as in the build) and as a
  package-stage sketchpad whose dragged sizes come back into the SPEC (`references/3d-builds.md`).
- `skills/ai-gineer/references/`: the order of work (decisions, challenge, form, intake, investigate), standards,
  DFM, molding, process selection, engineering checks, drawings and tolerance cost, good-part references, and a knowledge index loaded on demand. No project's
  constraints live here; each project keeps its own `CONSTRAINTS.md`.
- `skills/ai-gineer/templates/`: SPEC, section, intake and constraints templates.
- `commands/`: `/cad-intake`, `/cad-new-module`, `/cad-build`, `/cad-drop`.
- `agents/cad-section-builder.md`: a subagent for building sections in parallel.
- `examples/idler_gear/`: a self-contained example and test (an idler gear on two bearings between two gears).
  Run `python3 examples/idler_gear/build.py`; output goes to `examples/idler_gear/out/` (git-ignored).
- `examples/local_edit/`: two pockets added to an accepted part, and one depth tried in a copy (`python3 -m aigineer.edit try`).
- `examples/checks/`: worked cases for the stress, stack-up, joint, bearing, drawing, sheet, package-stage, cache and smooth-shape checks
  (`python3 examples/checks/run.py`).

## Install in Claude Code (full plugin)
1. In Claude Code: `/plugin marketplace add gmontywatson-coder/ai-gineer`, then `/plugin install ai-gineer@ai-gineer`.
   If the repo is private, you need read access and stored git credentials (`gh auth login`, then `gh auth setup-git`,
   or a GitHub SSH key in ssh-agent; without one, set `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1`).
2. `python3 -m pip install build123d matplotlib` (Python 3.10+). For stress runs on the real shape, also
   `python3 -m pip install gmsh scikit-fem`. Optional: OCP CAD Viewer in VS Code.

## Install in claude.ai and the Claude apps (the skill only)
Zip the `skills/ai-gineer` folder, then on claude.ai open Plugins in the sidebar (claude.ai/plugins), Add, Upload plugin.
Code execution must be on (Settings > Capabilities). Ask in any chat: "Use the ai-gineer skill to ...".
The slash commands and the section-builder subagent are Claude Code features; elsewhere the skill runs the same steps.

## Daily loop
`/cad-intake gearbox` (a design-review interrogation, then a restatement; send vendor STEPs) -> `/cad-new-module gearbox`
-> edit SPEC -> `/cad-build gearbox/gears` (changed-parts check between edits) -> review PNGs and report
-> `/cad-drop gearbox` (full check)
-> import/Update + Version in Onshape -> teammates comment on the version -> Claude edits SPEC/section ->
next drop. Keep the module code in git so changes go through branches and pull requests.

## Onshape API
Nothing in this plugin calls Onshape. Use the Onshape FeatureScript MCP only for reusable custom
features, and only when the account owner agrees to spend API calls.

## License
MIT. See `LICENSE`.
