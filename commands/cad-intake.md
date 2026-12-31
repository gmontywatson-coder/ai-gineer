---
description: Ask the questions that set a CAD module up to come out right the first time, then write INTAKE.md
argument-hint: <module name> [what it is]
---
Use the ai-gineer skill and `references/intake.md`. For $ARGUMENTS:
1. Find the answers before you ask. Read `references/investigate.md`. Search the module folder and the repo. Ask once whether you may also look in the connected accounts this session can open (Drive, Slack, mail, and the rest), and search those after a yes. Quote the file or the message. If a design principle is not in the knowledge folder, look up the public source and write the rule you used into the module notes.
2. Then run it like a hard design review, where nothing is out of bounds, up to why the device should exist. What they say is evidence about the problem, not the spec. Press with
   pointed questions, a few at a time, on what the most depends on, until each requirement reaches a physical limit
   or a want a named person can state with no part, material or shape in it. Ask of every carried-over part and
   feature what job it did in the design it came from and whether that job exists here. Once the goal is clear,
   name the requirements that don't follow from it and ask whether to drop them. Give the default with each
   question. Ask for a vendor STEP only when it is not already in the repo or on Drive.
3. After the restatement, treat every given as a hypothesis (`references/challenge.md`): what it is for, what it
   costs, what hangs on it, what would beat it, starting with the givens the most depends on. Send the ones that
   should change as their own list. Locks stay locks; the list reports their cost.
4. Stop and wait for the answers. Don't model anything yet.
5. When the answers come in, write `<module>/INTAKE.md` from `templates/INTAKE_template.md`. Fill the SPEC's FUNCTIONS, INHERIT, LOADS and BOUGHT from it, list every default used under OPEN, and write the challenge table to `<module>/CHALLENGE.md` and the SPEC's CHALLENGES.
