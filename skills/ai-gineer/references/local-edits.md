# Changing one thing in an accepted part

Read this when a part was accepted and somebody wants something about it different: a new pocket, a depth, less material, a moved hole. The accepted
part is the starting point. What they didn't mention is right as it is until somebody says otherwise, and that includes how it looks.

## A number changes (a depth, a hole, a wall)
    python3 -m aigineer.edit release sec_x.py --set "RELIEF.left.depth-=2mm"      or =2mm, or +=2mm
It changes that number in `spec.py`, makes the full release and prints **Since the last release**: what was taken and added, how much and where, any new flag, and any
safety factor that was worked out on the old shape. If the release can't be made, the number goes back. If that is what was asked and nothing else, and every changed part was compared, it is
done: write no comparison of your own, and no `CHANGE`. A part marked NOT COMPARED or INCOMPLETE isn't shown to be the same anywhere else (below, "How far the comparison got"). If the number is shared and only one place was meant, give that place its own number first. Then look at `change.png` and say what the change does to
whatever it can reach: the wall, the load, the print.

A material, a process or a print direction isn't a number. It changes what every strength, fit and process result rests on, with the shape the same. Change it in the
SPEC, go through those again, and export: it is listed as made differently.

## New geometry on an accepted part
1. **Say what may change.** Read the SPEC, the accepted STEP and any note about the part. Then write `CHANGE` in the SPEC: the part, what was asked in
   their words, the accepted file and its SHA-256, the zones where material may go or come, where the skin may be broken, and what has to stay (faces that
   touch, bores and their axes, threads, the ribs that carry load). Work these out yourself. Ask only if two readings give a different part.
   A `CHANGE` left from an earlier round has done its work once that round was accepted: point it at the new file or take it out.
2. **Doubt the change, not the whole design.** Does the request do what they want it for? Say so if it doesn't. A decision that was already questioned and
   answered isn't opened again for a local edit. No new intake, outside research, second architecture or other builders.
3. **If it doesn't fit in the zone, stop there.** Show the one conflict with its number ("the wall behind it would be 0.04; 0.09 is the least that holds")
   and ask for the one thing that settles it. Don't widen the zone, change the process or restyle the outside to make it work.
4. **A small edit can need serious proof.** What to check follows from where the material went: the load that ran through it, a wall, a seal, heat, how it
   prints. Run those again on the new shape. Leave alone what the change can't reach.

## Drawing it
- Put the new feature on the finished accepted solid: `accepted(file, sha256)`, then one cutter or boss, then the cut. Don't redraw the old part to add to it.
  If the source has to be rearranged first, it must give the accepted shape again before anything is changed.
- Name what a person would want to change later, and no more: `@feature("relief.left", does="cut", datum=, check=)` on a function that draws one cutter from
  numbers in the SPEC. It sits on `part_cache`: the other cutters and the old part load, and the cut that joins them runs again.
- Break the new edges in the cutter (a flared mouth, round corners). A finish run over the whole part afterwards finds old edges too.
- Place it from named planes and numbers. Where an existing face or edge is really needed, `pick(faces, test, n=1)` finds it by what it is and stops when the
  answer isn't exactly one. Never by its place in a list.
- A number that shapes more than one part is a shared decision. A number for one feature lives with that feature.

## Look, check once, release once
    python3 -m aigineer.edit try sec_x.py --set RELIEF.left.depth=2mm      drawn in a copy and compared: PREVIEW, nothing checked
    python3 -m aigineer.edit try sec_x.py .try/patch.json --check          the working check on the one you picked: CHECKED
    python3 -m aigineer.edit release sec_x.py .try/patch.json              into spec.py and the release, with its full check, once
    python3 -m aigineer.edit undo sec_x.py .try/patch.json                 takes back that value and nothing else

The first three are for trying a value before it is kept. New geometry has no patch yet: write it, then `AIGINEER_STAGE=preview python3 sec_x.py` (or `check`) draws and compares it the same way.
`change.png` has before and after from one camera, what went (red) and came (green), and a section. Look at it, then show it. With a `CHANGE`, the gate fails on anything outside the zones, any skin opened that wasn't agreed, and any other part that moved. The export then stops and the last
release stays. Zones of one kind add up, and they are held to 0.0001 in: draw them to what was agreed, never bigger to get a pass. INCOMPLETE means it couldn't be compared, which isn't a pass.
- A preview is a picture. Its numbers are geometry, not proof, and it is never handed over as a part.
- A flag marked "the accepted part has this too" is about looks: report it and leave it. A wall, load or process flag is never one of these, whatever the accepted part had.
- **How far the comparison got.** The look at the last release is for reading: it stops nothing. It skips a part over 500 faces, changed parts after the first 8, a part whose released file is
  missing or was altered, and undrawn teeth or threads in a preview. Those say NOT COMPARED. INCOMPLETE is one that was tried and didn't finish. For either, the rest of that part isn't shown to
  be as it was: say so, and don't call the edit clean. The release keeps the old file of a skipped part in `out/<module>.before/`, and `python3 -m aigineer.edit compare old.step new.step`
  compares the two, in minutes for a big one. A `CHANGE` has no size limit: the part it names is always compared, and INCOMPLETE there stops the release.
- Solid volume is not resin. What a print uses also has supports and what stays in the pockets; only the slicer or a scale knows.
- Printed in resin: a pocket that a layer closes over, or that sits open side down on the plate, holds resin and pulls like a suction cup. The comparison names
  new ones. It can't see vents, supports or the slicer's first layers, so open the file there before calling it printable.

## Two people, or another tool
- Values open to a patch are listed in the SPEC's `EDIT`, with unit, limits and why. A patch carries the value it was made on and what it was placed from, and
  is refused when either has changed since: then look at both changes together. Text that merges cleanly still has to be built and checked.
- `python3 -m aigineer.edit map sec_x.py` answers where a feature is controlled, what else reads that number and what to look at again, from the build itself.
- `python3 -m aigineer.handoff pack sec_x.py --to <folder> --zip` makes a package somebody can edit without this conversation: source, SPEC, accepted and
  released STEP files, map, guide, an example patch, every file's hash. It builds it once from its own folder and says if that didn't give the same part, or what
  is missing. Files that hold a maker's geometry stay out. It isn't ready to send until somebody has read `<folder>.review.md`, which lists every file, comment and note in it.
- With only a STEP file there is no history to edit. Keep it and its hash as the base, and add features on it as above. Don't say you recovered the original steps.
- A released STEP that somebody changed by hand is kept beside the next release and named. Put their change into the source, or agree that it goes.
- In Onshape, update the imported file and check the mates and derived parts after it (`references/onshape-collab.md`).
