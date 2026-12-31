---
description: "Start a new CAD module: SPEC file, section files and output folders, ready to build with AI-Gineer"
argument-hint: <module name> [what it is]
---
Use the ai-gineer skill. Start a new module named $ARGUMENTS.
1. Run the intake first (`/cad-intake`, `references/intake.md`): a design-review interrogation to the raw requirements, then a restatement they correct, then the challenge list (`references/challenge.md`), then a skeleton. No part geometry before they confirm the skeleton or say "use defaults".
2. Copy `${CLAUDE_PLUGIN_ROOT}/skills/ai-gineer/templates/SPEC_template.py` to `<module>/spec.py` and fill it, tagging every number (doc) (calc) (est). Write `<module>/SPEC.md`: how the mechanism works in plain words.
3. Propose the section split (one `sec_<name>.py` per section from `templates/section_template.py`) and the part numbering, then stop for the user's OK before modeling.
