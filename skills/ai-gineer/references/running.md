# Running long work: time and reading, never the checks

Nothing here changes what is checked, when a stage closes, or what a finished part has to pass. It is about not waiting
on a job with model calls, not reading the same pages again, and finding a clash early.

## Long jobs: start once, hear once
- Anything over about two minutes runs as a job, as one background command:
  `python3 -m aigineer.job export -- python3 build.py export`
- Then do other work or end the turn. The one completion notice carries the summary: clean, problems (each kind with
  the first few in full), or INCOMPLETE. Do not sleep, poll or tail the log. A look costs a call, and a wait longer than
  the prompt cache's life has the whole conversation written to that cache again.
- INCOMPLETE is never a pass. A crashed, stopped or timed-out job, or one that left no fresh check.json, gets fixed and run again.
- The summary is a page to act from. Open check.json or the log for the line you are working on, not whole.
- Judgment stays with the model that owns the design. The job runner only counts and quotes; it decides nothing.

## Checks side by side
- Every pair, part and service sweep is a unit of its own. Units run in separate clean processes, longest first, and
  the answers are put together in the design's own order, so 1 worker and 4 give the same text.
- One worker per core by default, fewer if memory is short (`AIGINEER_WORKERS=n` sets it). Kernel threads inside one
  operation are off in the workers: separate processes gain more on this work. With one worker the checks still run in a process
  of their own, so a crash or a hang is caught the same way.
- A worker that dies or hangs has its unit run once more in a new process. A second failure, or an error inside a
  check, stops the run with `CheckIncomplete` naming the unit. There is no verdict from a partial run.
- `PERFORMANCE.md` beside each export says where the time went, what the caches saved and why each part was rebuilt.
  Read it when a round feels slow, before you optimize anything.

## What a saved result may be used for
- A solid's identity is its exact geometry (every surface, curve, edge, placement and tolerance), not its volume or
  centre. Anything that changes the solid changes the identity, a hole pattern that moved symmetrically included.
- A cached part is rebuilt when a SPEC entry it read, a file it read, its own code, any project function or value it
  reaches, the library code it uses or the CAD kernel changes. When a function reads something that has no exact
  description it is never cached, and the build's cache line says which and why.
- A list or dict that part functions write notes to, for the report, is an input as far as the cache can tell. Declare
  it: `NOTES = build_log("notes")`. Its entries are saved with the part and come back with it.
- A solid edited in place, through any variable that shares its kernel body, has a new identity the next time it is asked for.
  If a part changes while a check runs, the check stops: its answers would describe two designs.
- `check_changed()` reuses a result only when both solids, the rule, the tolerances, the rule tables in memory, the way of
  measuring and the checker are the same. It may use what a full check measured. The export ignores all of it and measures everything.

## A release is whole or it isn't there
- `export()` builds in a hidden folder beside the last release and swaps it in at the end. If it stops, for any reason, the last
  release is still there, whole, and still describes the design it was made from: its `check.json` is not about the new design. The
  job runner's INCOMPLETE, the exception, or a `.<module>.staging-...` folder left behind says that the new one wasn't made.
- Every STEP file is read back before the swap and compared with its part: bodies, faces, corners, volume, area. One that is damaged
  or holds something else stops the release and is named.
- `python3 -c "from aigineer import release; print(release.verify('out/<module>'))"` checks a folder against the SHA-256 list in its
  `manifest.json`: `[]` means every file is what was released. Do it before files go to a shop.
- `parts/` and `flat/` hold release files only and are emptied of anything a new release doesn't have. Other files you keep in the
  folder stay.
- A service step or motion that names a part that isn't in the design fails the gate.

## Rounds the kernel may never finish
- Never put a clock limit on a kernel call. On a busy computer a slow round passes the limit one day and is dropped the
  next, and the part changes with nothing said. `safe_fillet(..., isolate=True)` runs it in a helper process with a
  limit on processor time, and logs every round it gives up on under the part's number.

## The SPEC in views
- `python3 -m aigineer.specview spec.py --functions sec_fork -o views/fork.md` writes a short view for one section: every
  module-wide entry in full (limits, loads, constraints, interfaces, open questions), what that section's parts read in
  their last build, who else reads each of those, and the name and line of everything not shown.
- The SPEC is the only authority. A view is never edited and is out of date the moment the SPEC changes
  (`--stale view spec.py` says so). Read the SPEC itself for a new feature, a neighbour's dimension, or anything the
  view lists as not shown, and at every gate and review.

## Neighbours while a section is still being drawn
- When a section is accepted, `neighbors.publish(m, "fork", DIR)` keeps its real solids as a numbered, unchangeable
  snapshot. Any other section then runs `neighbors.check(m, "case", DIR)`: its parts, service steps and motions against
  the real neighbours within reach, by the gate's own clearance rules, instead of against simple stand-ins.
- `neighbors.changes("fork", DIR)` lists what differs in the newest version and which sections were last checked against
  an older one. Those check again.
- It is an early look. The integration build and its full check stay as they are and still decide.

## A flag you doubt
- The gate measures one point per face. Take a second look before you redraw a casting for one flag:
  `from aigineer.flagcheck import look; print(look(m.get(pn)).text())`. It puts a grid of points on the real, trimmed face and
  says CONFIRMED or UNRESOLVED for each wall, undercut and knife-edge flag, with what it measured, the place and the area, and
  lists what the one point missed.
- It is evidence for the review and nothing more. The gate's answer stands, and an UNRESOLVED flag stays open until a person has
  looked at the part. "The grid didn't find it" is not a reason to drop it.

## Decisions kept once
- Each section's ledger holds one entry per decision: what was decided, the number and calculation or source it rests
  on, what was tried and dropped, whose requirement it serves, the date. A new session, a reviewer or another section
  reads that entry, not the conversation it came from.
- Correct the entry when the decision changes. Two entries that disagree are a question to settle, not to average.
- A handoff to a helper names the section's view, its ledger, the neighbour versions and the one result wanted back.
