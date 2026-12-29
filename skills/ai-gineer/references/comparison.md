# Ways to CAD with Claude and why this plugin uses code + browser import

| Method | Speed to usable parts | Team collaboration in Onshape | Onshape API cost | Fit for gears, castings, plates |
|---|---|---|---|---|
| FeatureScript pushed by the Onshape FeatureScript MCP / connector | Slow: 10-30 calls per edit-test loop, debugging needs FS skill | Best for reusable custom features (teammates insert and edit parameters natively); a whole module as one feature is hard for others to edit | High (2,500/yr on EDU Student/Standard) | Good for parametric tools; heavy involute/cast geometry is slow to regenerate |
| FeatureScript pasted by hand (or via Chrome) | Medium | Same as above | None | Same |
| Community Onshape MCPs (hedless, altendky) driving sketches/extrudes | Slow and brittle on complex parts | Native features, but machine-made trees are hard to edit | Every call | Sketches on default planes only; not ready for a whole mechanism |
| Code CAD (CadQuery / build123d) -> STEP -> browser import  | Fastest: whole sections in minutes, checks run locally | Good if drops are versioned in one source doc and teammates derive from versions; imported bodies are not parametric in Onshape | None | Best: real involutes, castings, many parts, clearance/tolerance math in code |
| Zoo KCL text-to-CAD | Fast for simple parts | STEP only, separate tool | None (Zoo credits) | Weak on detailed gear trains |

What tends to happen with each: FeatureScript loops spend API calls on every test, and one giant feature is
hard for a team to edit. Code-to-STEP is fast and checkable, but collaboration suffers when drops are one-off
imports with no versioned source document or shared numbers. A single rich prompt with strong conventions can
produce a gearbox quickly, but without a SPEC, checks or a drop process the next change starts from scratch.

This plugin keeps the fast path (code, local checks, previews) and adds what both lacked: one SPEC as
the source of numbers, worst-case checks, a change manifest, a free versioned Onshape drop that teammates
derive from, Onshape variables generated from the SPEC, and the API kept for reusable custom features.
