# Claude's 3D Builds: viewer and package sketchpad

Use these only where the 3D Builds artifact type is available (claude.ai and the Claude apps). The plugin's
code, SPEC and checks stay the source of truth: nothing done on the page changes the build until it comes
back through the SPEC.

## Viewer, after any pass
1. `m.export(out)` writes `<module>_full.step` with every part named and colored by its material.
2. Make a 3D Builds design (or reuse the one for this module), `--import` that STEP, and write its
   `main.asm` with `viewer_asm(m, "<file>.step", path)`: each part gets the plugin's material and density, so
   the page's mass matches the report.
3. The person can click, circle, section, explode and measure. Read their comments as feedback for the next
   pass (intake.md, Want, then proposal), and make the change in the build, never in the page's files.
Cost per drop: a few seconds to import, about half a minute to upload a large STEP, seconds to build.

## Package stage
1. Build the package as plain envelopes, as usual: boxes and solid cylinders for what will be designed, vendor
   STEPs and other shapes as they are.
2. `package_partdown(m, "<root>/project")` writes one 3D Builds part per box or cylinder, with its position and
   size as params in inches, and every other part as one fixed STEP (import it with `--import`).
3. The person drags sizes and positions on the page. `read_package(dir)` reads them back, `apply_package(m,
   vals)` rebuilds those envelopes and lists what moved, and `m.package_check()` judges the layout they chose.
   Bring what the check finds back to them before the layout is frozen.
4. `write_frozen(vals, "package_frozen.py")`, then put each value into the SPEC entry it belongs to. The detail
   build reads the SPEC as always.
Cost per round: well under a minute, most of it the save.

## What does not carry across
- Motion groups and service paths: the page shows parts fixed. Sweeps and moving clearances are the plugin's.
- The plugin's checks (clearance rule, quality gate, FEA, stacks, joints, gear meshes, flat patterns) and its
  drawings: run them in the plugin. The page's own checks are a second look, not the gate.
- Tolerances, grades and process notes beyond the material name.
