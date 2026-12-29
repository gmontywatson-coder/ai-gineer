# Intake: ask first, then build

Why: a build came out rough because the gaps were filled from memory. Bought parts were guessed and
features that had not been written down were redesigned. A few minutes of questions up front costs
less than another round of passes. The same is true of mass: guessing that a volume should be filled
costs a redesign.

## How to ask
- Read `references/decisions.md` and `references/investigate.md` first. There are no project defaults in
  the plugin (`references/design-defaults.md`). A choice about this product is written to
  `<module>/CONSTRAINTS.md` from `templates/CONSTRAINTS_template.md`, and only after a person, a connected
  source, or a STEP settles it.
- Do the homework first, so the questions are sharp (`references/investigate.md`). Never ask what you could have
  looked up. Quote what you found, and ask about what it does not explain.
- Then run it like a hard design review, not a form. What the user says is evidence about the problem, not the
  spec. Nothing is out of bounds, up to why the device should exist at all: the reason a build starts can itself be
  poorly built, and a better reason changes every requirement under it. Follow your doubt to whatever level it
  leads, and say plainly when a higher-level reason looks weak.
- Press until each requirement reaches bedrock: a physical limit (with its calc) or a want a named person can state
  in one sentence with no part, material or shape in it. An answer that names a solution has not reached it yet.
  There is no script; ask what the situation calls for, a few questions at a time, with the default so a short
  answer is enough. Don't stop at the first answer. Polite agreement is not the job.
- Once the goal is clear at that level, go back through everything they gave you and name the requirements that do
  not follow from it. Those are the bad ones: say why, with a number where you have one, and ask whether to drop
  them. This is step 1 of `references/decisions.md` done out loud, and it feeds step 2.
- Carried-over parts and features get the same treatment (`references/challenge.md`, "Carried over"). Each was
  made for the purpose and the mechanism of the design it came from. Ask what job it did there, and whether that job
  exists here, before you keep it.
- A lock is still a lock: once the named person confirms it with a reason, write it down and stop pressing on it.
  Physical limits are not questioned, only their calc and inputs.
- Then restate the job in their words: the want, what carries over, the loads, the mass, what stays open, and what
  you may invent. Their correction of that paragraph is the intake.
- Then send the challenge list (`references/challenge.md`) before anything is drawn.
- Then a package, and stop: bought parts in place, the frame, the envelope, the mass, the service arrows,
  the keep-outs. Block where the mechanism will go. No gear teeth, no covers, no fillets. Ask if that
  package is the object. Nothing else until they say it is, or they say "just go". Later stages fit
  inside those numbers (`references/decisions.md`, stages).
- Stop when five things are written: the want, the baseline, the loads including the hit, the keep-outs, and
  what they will judge. Anything else is a default under OPEN, not a guess hidden in a solid.
- If they say "just go", list each unsettled choice under OPEN, send the challenge list in the same message,
  and still name the one proposal that fights a stated want, in one sentence. Then build what they asked. Do not fill the gaps from another project.
- Don't model a part until the restatement is in, unless they said "just go".
- Write the answers to `<module>/INTAKE.md` using `templates/INTAKE_template.md`, and the project choices
  to `<module>/CONSTRAINTS.md` using `templates/CONSTRAINTS_template.md`. Then fill the SPEC's
  FUNCTIONS, INHERIT, LOADS, BOUGHT, SERVICE, INTERFACES, KEEP_OPEN and LOCKS from those two files. The build reads them from the SPEC.

## Want, then proposal
A material, a process, "fully enclose it", or a shape is a proposal. The want is the outcome, and it can be
said without naming the proposal: lighter than the modules that exist, cheap at this volume, a process the
team can own, serviced in the pits, still works after a hit.

When you hear a proposal, ask what it is for if the want is not already written. Dig one level, then one
more, until the sentence has no material and no shape in it. Two wants often hide inside one proposal, and
they pull the part in different directions. Say that. Do not pick a winner for them.

If the proposal is a poor way to get the want, say so once, in two sentences, with the reason. Then ask
whether the proposal is a lock or the want is the requirement. Attack the requirement, not the person.
This is decisions.md step 1, done out loud.

Worked pattern, any part: they name an alloy, a process, and a shape, and they also say they want it lighter
and made a different way. The wants are the mass and the process. The named shape is not implied by them.
If that shape also does a second job, such as a barrier, it often spends the structural material on something
that is not structure, and the part gets heavier. Ask which sentence is the requirement: the want, or the
shape they named. If they lock the shape, write their name, the date, and why, and build it. Do not ask
again in the next section.

The same holds for every message after the intake, and most of all for feedback on a model they have just
looked at. Engineers tend to answer with a fix ("make it swoop round", "move it to the other side", "use a
bigger one") rather than the thing they want. Read each fix for the goal it serves. If that goal is not
already written, it is a new want: write it in the SPEC in plain words and tell them in one line how you read
it, so they can correct it. Then treat their fix as the first candidate, not the answer: lay out the
other ways to reach the same goal, judge them all against every want already written, and build the one that
does best. If that is their fix, say why in a line. If it is not, bring the comparison and let them choose.
If their fix fights a want already written, say so once. A confirmed lock is not reopened because you thought
of a cleverer part.


## The questions (drop any that are already answered)
1. **What it must do.** Which functions can't be lost? For example: shift under load with no torque cut,
   back-drive, survive a 6 ft drop, motors come out from the bottom. These become FUNCTIONS, and every
   function is traced to the parts that deliver it. Split each one into a load, a datum, or a barrier.
   A barrier is not a reason to grow the structure.
2. **What to carry over, and why.** Which earlier design is the starting point? For each part or feature
   they want carried over: what job did it do in that design, does that job exist in this one, and who
   decided it carries over? A feature made around the old mechanism is a candidate for step 2, not a given.
   Send links or STEPs. What survives becomes INHERIT, each with its challenge row, and the build fails if one
   goes missing. Nothing carries over from a project you were not given.
3. **Which prototype mechanism.** Which version worked, what made it work, and what failed? Copy the
   working mechanism's principle and its simple parts. Don't redesign it into a textbook version.
4. **Bought parts.** Motors, servos, bearings, wheels, belts, encoders by part number. Can you send the
   vendor STEPs for anything that mates (motor face and shaft, servo body and horn, wheel hub)? Bearings
   must be real catalog parts. No vendor is assumed.
5. **Loads.** The weight it carries, the working load and where it acts, driving torque at stall, side and impact loads, and the safety factor
   you want (under 1 always fails; 1 to 2 gets flagged for your call). These become LOADS and set every load-path part.
   Also how long it must run (hours at what speed, for bearings and wear) and which results have a real band
   (backlash, end float, a gap that must stay open), since those set the stack-ups and so the tolerances.
6. **How it's made.** For each part type: how many, by when, and which shop or vendor with which machines. That gives one route each; ask about a second only where the choice is open. Whether the shop has a standard of its own (a drilling grid, prices): that picks a fabrication profile (`references/profiles.md`). The process follows the role (`references/process-select.md`). A barrier takes the lightest process that meets it. A preferred alloy or a preferred shop is a constraint, or it is not decided.
7. **Packaging.** Top height, footprint, mass budget, mounting interface, and what it must clear.
   Mass is a requirement. Default: report mass against the budget; heavier than the reference needs a new requirement.
8. **Meshes.** Running (extra centre distance, slop is fine) or precise (low slop), mesh by mesh.
9. **Service.** What gets replaced or pulled in the pits, and how it comes out: motors (slide which way, how
   far, then which way), the wheel (do the bearings stay on the module?), the tread (split hub?), the servo.
   These become SERVICE and each is checked by a sweep. No default path: if nothing says how it comes out, ask.
10. **Frame and mounting.** Which reference module's frame interface (all rails, all holes, read from its
   geometry), and where the team needs open space on the outside (wiring, sensors, mounting). These become
   INTERFACES and KEEP_OPEN. No default pattern: read it from the named geometry or a connected source, or ask.
11. **Sizes that are decided.** Any number already settled (bearing ID, top height, a gear ratio). These become
   LOCKS: if a part number is missing, Claude asks and doesn't substitute another size.
12. **Process limits from your shop.** Any shop minimums that differ from references/dfm.md (tool radius, draft,
   tolerances). Default: dfm.md.
13. **What Claude may decide alone.** For example: lightening that a governor allows, fastener sizes, fillets.
   And what you want to be asked about: mechanism changes, a new bearing, a different material.
14. **What should not exist.** Which covers, walls, or parts you already know are only there because a volume
   was empty. Default: delete anything that has no governor (stress, stiffness, a fit, a catalog size, or a
   process minimum) before the first solid. Do not model it and plan a weight pass.
