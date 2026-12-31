---
name: edit-part
description: Use when someone wants one thing changed in a part that already exists as an AI-Gineer build (a depth, a hole, a wall, a new pocket, less material) and the rest kept as it is. For a new part, a new layout, another process or a redesign, use the ai-gineer skill.
---

# Change one thing, and nothing else

The part as it was accepted is right until somebody says otherwise, and that includes how it looks. The library and its references are in the `ai-gineer`
skill's folder, beside this one. Put `../ai-gineer/lib`, as a full path, on `PYTHONPATH`; the project's own `sec_x.py` is found from the project's folder. You don't need that skill's own SKILL.md, or a new intake, for a change like this.

1. **Read** the section file and `spec.py`. Only if it isn't plain which number it is: `python3 -m aigineer.edit map sec_x.py` lists the features, their numbers and what else reads each.
2. **Doubt the change, not the design.** Will it do what they want it for? If it won't, or it runs into a lock, say so with the number before you build it.
3. **Judge what it can reach before you release:** the wall behind it, the load through it, a fit, a seal, how it prints or machines. If it touches a strength figure, work that out again
   and put the new figure, or why the old one holds, in the part's `note=` now. Afterwards costs a second release.
4. **A number that is already there:**
   `python3 -m aigineer.edit release sec_x.py --set "RELIEF.left.depth-=2mm"` (`=` sets it, `-=` and `+=` step it; say `in` or `mm`)
   It changes that number, makes the full checked release, and prints what was taken and added, any new flag, and any strength figure left behind. If it can't make the release it puts the number back. It stops when the number shapes more than one part, or when another part moved with it: `--all` if
   that was meant. A number two features share gets split first, so that the one not asked about keeps its own. To look before you commit to a value, `try` in place of `release`.
   **New geometry, or a change to how something is made:** follow `../ai-gineer/references/local-edits.md`.
5. **Read how far the comparison got** before you say that anything stayed the same. Each changed part has one of these under "Since the last release":
   - *"the rest is the same solid"*: its old and new solids were compared whole. That part is covered, so don't write a comparison of your own.
   - **NOT COMPARED**: nobody has looked. The automatic comparison skips a part with more than 500 faces, every changed part after the first 8, a part whose last released file is missing or was
     altered, and gears or threads in a preview. The release keeps the old file and prints the command that compares a skipped part with it. That can take minutes. Run it when it matters
     that the rest stayed put, which is nearly always after an edit like this.
   - **INCOMPLETE**: it was tried and couldn't be finished. It isn't a pass, and what it does list may not be all of it. Look at both solids where it says, or measure what has to stay.
   While either of those stands, say which parts weren't compared, or not to the end. Don't say that nothing else moved: say what you did look at, and that the rest isn't shown.
   A release that went through doesn't settle it. Without a `CHANGE` in the SPEC the comparison is there to be read, and it stops nothing.
6. **Look** at `out/<module>/change.png` if there is one, and **say** what changed, what it does to the part, what is assumed, what wasn't compared, and what you'd test. "None new" from the
   check isn't proof that it is strong enough.

Stop, and use the `ai-gineer` skill, when the change needs another layout, material or process, moves a face something else touches, or can't be shown to hold.
