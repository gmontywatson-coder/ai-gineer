# Decide before you draw: the order of work

Read this before the first solid of a session, and again before any housing, bracket, or frame. It applies to every part. The gate checks `role=`, a heavy closeout with no reason, a structure with no governor, a shell process filled solid, a safety factor past the load band, and a part heavier than the one it replaces.

## The order

Five steps, in this order, on every module, every section and every part (the order SpaceX and Tesla describe in public). Each step works only on what survived the one before it. The most common mistake is to
optimize something that should not exist. The second is to go faster, or automate, before the first three are done.

### 1. Make the requirements less dumb
Challenge every spec, especially ones handed down by smart people or departments. A requirement that came from
someone clever is the most dangerous kind, because nobody questions it. No level is exempt, up to why the device
should exist: a weak purpose makes every requirement under it wrong, and the best deletion is the device nobody
needed. The default is doubt: a constraint is a suspect until it shows its owner and a reason that holds here.
- Tie each requirement to a real person's name, so someone owns it. "The team", "the prototype", "the last pass"
  and "the plugin" are not names. A requirement with no person behind it is an assumption; treat it as one. The
  SPEC's `CHALLENGES` rows carry `who=`, and the gate fails a requirement without one.
- Treat every given as a hypothesis: the user's words, the constraints file, an earlier design and what it carries
  over, this plugin's defaults, and your own last decision. Ask what it is for, what it costs, what hangs on it, and
  what would beat it (`references/challenge.md`). Start with the givens the most depends on.
- Physical limits are the law, not requirements: stated with their calculation (`owner="physics"`, `calc=`), never
  overridden, needing no owner. Check the calc and its inputs. The inputs (a load case, a safety factor) are
  requirements, so they carry a person's name. Do not let "physics" stand in for a choice.
- Split requirements that pretend to be one. "Enclose it" is often a datum, a load, a barrier and a handhold.
- A material, a process or a shape someone named is a proposal until the want under it is written without it
  (`references/intake.md`). If the proposal fights the want, say so and ask.
- A person's lock stays a lock until that person changes it. The challenge list shows what it costs and what would
  beat it, with numbers. The build does not quietly swap it.

### 2. Delete the part or process
Cut aggressively. The best part is no part, and the best process step is no step.
- Delete the part, then the feature, then the process step (a setup, a secondary op, a separate finish). If the
  real requirements still hold, it stays gone. Do not pocket a wall you should have deleted. Do not add a part
  whose only job is to hold one bearing when a structure already locates it.
- Record every cut with the number that justified it (`m.deleted(...)`). Put something back only when a
  measured requirement broke without it (`m.added_back(..., broke=)` names that requirement and its number).
  About 10% coming back is a sign, seen afterwards, that the cut passed the obvious. It is not a quota, and
  the gate does not ask for parts to be restored. A cut that stays cut passes. An empty deletion list does
  not: name what you tried to remove and the number that made it stay or go.
- The first solid is already the deleted one. A bulky model you meant to lighten later is how iterations burn.

### 3. Simplify or optimize
Only polish what survived steps 1 and 2. Optimizing something that should not exist is wasted effort.
- **Size what survived.** Every remaining thickness has exactly one governor, written in the note as `governor: ...`:
  stress from SPEC LOADS via `strength.py` (recorded as `sf=`); stiffness via `cantilever_defl` or `tube_defl` when
  alignment, a mesh or a sensor cares; a fit, a catalog size or a mating datum; or a process minimum. If you cannot
  name the governor, the dimension is not designed. Shrink it until a governor bites. "Sturdy", "wraps more" and
  "fills the envelope" are not governors.
- **Then check what you built** (`references/checks.md`): the stress run on the real shape, the stack-up for each
  fit chain, the bolted joints and the bearings. A tolerance is a cost, so a chain is fixed by design (one datum,
  one setup, a feature that absorbs error) before it is fixed by tightening (`references/drawings.md`).
- **Shape before alloy.** Stiffness and strength per mass come from where the material sits. A chunk (Ashby shape
  factor near 1, `rectangular_shape_factor`) wastes the alloy. Put material at the extreme fiber: a shell, a tube,
  an I, a rib on a thin wall.
- **One body, one role.** `role=` is `structure` (a load or a datum), `mechanism` (moves or transmits torque), or
  `closeout` (keeps something in or out, and carries no load). A closeout is its own part, on the lightest process
  that meets the barrier. Metal for a closeout needs `why=` naming the load a lighter process cannot carry.
- **An interface is finished or it is not in the model.** The mating part's pattern and datums from its STEP, the
  pilot or removal feature, a member into the primary structure, an edge break. A prism with holes is a placeholder.
- **A swept volume is a keep-out.** Structure enters a sweep only as the member that carries the pivot or axle.
- **Mass is a requirement.** Report it against the budget. Heavier than the part it replaces needs a requirement
  the old part did not have. Lighter is the point, once stress and stiffness are inside the band.
- How the survivors meet is `references/form.md`: one silhouette, joints tangent or on a step you meant, one radius
  family. A radius that is not on that list is ornament, and step 2 already deleted it.

### 4. Accelerate cycle time
Speed up iteration only after the design and the workflow make sense.
- In the build: sections in parallel once the package is settled, thin-slab tests before slow gear booleans, part
  functions under `@part_cache` (an unchanged part loads instead of rebuilding; DEPENDS.md shows what each SPEC
  number drives) with the plain stage cached apart from its detail, so a late fillet change redoes only the detail. Not before steps 1 to 3: a fast loop on a wrong package just makes wrong
  parts sooner.
- Find the expensive surprises first. The checks that can kill an arrangement (service and motion sweeps, clearance
  between moving groups, open space, frame interfaces, gear meshes: center distance, face, bending and contact,
  mass) run at the package stage on plain envelopes with `m.package_check()`, before any detail is drawn. A late
  find in a detailed part costs the detail too. Envelopes must be at least as big as the real parts will be, or
  the check passes things the detail will break.
- Draw fine detail last, and only once. Teeth, threads, knurls, tread, lettering and the blends of a casting cost
  little to model but a lot to check: every clearance pair, quality probe and export touches each of their faces.
  Give such a part its plain body as its shape and the detail as `Part(detail=...)`. It stands plain while the
  design moves, and `m.export()` draws every detail before its full check, so the finished part still has to pass
  as what it is. Draw one early with `m.realize([pn])` only when a decision turns on it (a fit of mating teeth, a
  stress run, a close look). The plain body must be at least as big as the finished part where anything could
  meet it: a gear's blank is its tip disk, a thread's is its major diameter.
- While iterating, recheck only what changed: `m.check_changed()` reuses each pair, part and sweep result whose
  inputs are unchanged and measures everything a changed part can reach. It is the same check, not a lighter one.
  The full check still runs from scratch at every export, so nothing is dropped on the strength of a cache.
- In the product: fewer setups, fewer tool changes, one fastener size, parts that drop in one direction. Only for
  parts that survived; a faster way to make a part you should have deleted is waste.

### 5. Automate
Put software or robots on it last. Automating a flawed process just makes failure faster.
- In the plugin: a new gate check, a script or a FeatureScript generator comes after the manual version has worked
  on a real part and the rule is known to be right. A check written from a guess fails good parts and passes bad ones.
- In the product: fixtures, automated assembly and in-process inspection come after the part and its process are
  settled, never as a reason to keep a part that step 2 should have cut.

## Stages

Do not design the whole module in one pass. A stage settles before the next one starts. The stages are the five
steps applied over time: stages 1 and 1b are step 1, stages 2 and 3 are drawn already deleted (step 2), stage 4 runs
steps 1 and 2 again on what the model taught you, stage 5 is step 3. Steps 4 and 5 come only after that. Teeth, covers, and fillets on a package that is still moving are how a constraint you invented becomes a wall.

1. **Review.** The intake. Wants, then proposals, the way a design review gets to the need before anyone draws. No geometry.
1b. **Every given is a hypothesis.** `references/challenge.md`. Ask what each input is for, what it costs, what hangs on it and what would beat it, starting with the ones the most depends on. The user sees the givens that should change as their own list before the package. A lock is reported with its cost, not overridden. Nothing is drawn before this list is sent.
2. **Package, then stop.** Bought parts in place, the frame, the envelope, the mass budget, the service arrows, the keep-outs. Block the space the mechanism will occupy. No gear teeth, no covers, no edge breaks. Show it. Wait until that package is the one they want, unless they said just go. Those numbers are locks. Later work fits inside them.
3. **Mechanism and structure, still plain.** Shafts, meshes, bearings, and the members that carry them, inside the package. Simple solids. A bad idea is still cheap to throw out here.
4. **Reconsider, before you finish.** Run `references/challenge.md` again on what the package and the mechanism taught you. Read every limit you added that they did not lock, as a ledger (`references/investigate.md`): owner, source, and what happens if you drop it. A thickness copied from the pocket next to it. One piece, because the boolean was easier. A keep-out that is only the first sweep you drew. A centre distance that was convenient. An alloy chosen before the shape existed. An assumed limit with no source is invalid. Delete it when it hurts the mass, the service, or the look. Two locks that cannot both be true get one question, not an average. Finishing a constraint you invented makes a refined version of the wrong part. If the design turns on a principle this plugin does not have, go find the public source before this stage ends.
5. **Then finish.** Governors, the process, the joints in `references/form.md`. Not before stage 4.

## What the first model is not allowed to be

- A bounding box with pockets cut out of it.
- An offset of every swept envelope, joined into one metal body.
- Primary structure extended until it also acts as a barrier.
- A section whose safety factor is well above the band because there was room.
- An interface you meant to finish on a later pass.

Two check-and-look passes still happen. They fix mistakes. They are not where the part first becomes light, or finished.

## Sources

- Order of work (requirements, delete, simplify, accelerate, automate): the five-step algorithm SpaceX and Tesla have stated in public (Musk, Everyday Astronaut Starbase tour and other interviews). The order is the part that matters.
- Shape factor, material at the extreme fiber: Ashby, *Materials Selection in Mechanical Design*.
- Material on the load path only: Mattheck, *Design in Nature*. A rib meets a wall with a radius, not a blob of thickness.
- Proportion and finish on anything a person sees or holds: `knowledge/design-and-elements/rules.md` (ID-01 on). Apply them while you size, not after.
- Process minima: `dfm.md`, `molding.md`, `process-select.md`.
