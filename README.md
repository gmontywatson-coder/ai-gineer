# AI-Gineer: real, manufacturable parts and assemblies from a plain description

Tell Claude what you need and get CAD you can send to a shop: gears, gearboxes, housings, brackets, fixtures and sheet
metal, as STEP files for Onshape or any CAD program. AI-Gineer follows the engineering process, not just the checks. It
challenges your constraints, cuts what isn't needed and looks for a better design than the one you asked for, then models
the parts and checks them for CNC machining, 3D printing, sheet metal or casting.

AI-Gineer is an open-source text-to-CAD plugin for Claude and Claude Code. It uses build123d to make parametric parts and assemblies, including parts for robots and FRC.

**Install in Claude Code** directly from this repository:

```
/plugin marketplace add gmontywatson-coder/ai-gineer
/plugin install ai-gineer@ai-gineer
```

For Claude on the web or desktop, and the Python libraries you need, see [Install](#install).

![A planetary gearbox designed by AI-Gineer, assembled and cut open to show the gears](examples/planetary_gearbox/gearbox.jpg)

**The whole prompt:**

> Use AI-Gineer to design a 5:1 planetary gearbox that bolts to the face of a NEMA 23 stepper motor (17 in-lb peak) and drives a small turntable through a 1/2 inch output shaft. I want a ribbed aluminum housing I can have CNC machined, about 4 made. I was going to make everything inside it out of steel with 1/4 inch thick walls on the housing so it lasts. I can't answer questions right now, so use your judgment and take it all the way to finished parts.

One prompt, no follow-ups. The pictures are rendered from the STEP files it made, without the motor.

![The same gearbox taken apart: screws, pilot ring, sun and ring gears, planets, carrier and shaft, bearings and housing](examples/planetary_gearbox/exploded.jpg)

## It questions the job before it draws anything
The prompt asked for 1/4 inch walls and all-steel insides "so it lasts". AI-Gineer went after the reason instead of the
number:

| You said | What it found | What it did |
|---|---|---|
| 1/4 inch housing walls | The walls aren't what wears out. They add 0.25 lb and make it 0.3 inch wider. | 0.100 inch walls with 16 ribs. The stress safety factor is still 59 |
| Everything inside in steel | Right for the gears, but plain steel teeth had little margin on wear: a safety factor of 1.21. | Kept the steel, hardened the teeth that wear (1.52), and made the one ring that carries no load aluminum |
| Build a gearbox | A stock 5:1 gearbox costs about $34. | Put that first on its list of questions, then built what was asked, since nobody could answer |

That's the order it works in:

1. **Question every requirement,** yours and its own, and tie each one to a reason.
2. **Delete** parts and features that don't earn their place. This gearbox lost an adapter plate, a bearing cover and a
   second carrier plate.
3. **Simplify** what is left and choose how each part will be made.
4. **Model and check,** then look at the result and do a second pass.

You stay in charge. It asks before it drops something you asked for, and anything you lock stays locked while it tells you
what the lock costs. In this run it couldn't ask, so it listed every change for review.

**What was checked here:** clearances at nominal and worst case, gear teeth, bearing life, bolted joints, five tolerance
stack-ups, taking it apart for service, and stress on the housing, carrier and pins. The lowest safety factor is 1.52, on
tooth contact. **What wasn't:** nobody has built it. Fatigue, heat, noise and efficiency weren't checked, and the motor
model and turntable load are assumptions. After the run a person spotted a corner in the housing that no normal cutter could
make, so the housing and the plugin's machining check were both fixed. The
[full record](examples/planetary_gearbox/README.md) has the numbers, the challenge list and the code.

## Try it
Ask in plain words, or start with a command:

1. "Use AI-Gineer to design a bracket that bolts a NEMA 17 motor to 2020 aluminum extrusion. It's 3D printed in PETG and
   holds 5 lb hanging 3 inches out."
2. "Use AI-Gineer to design a 4:1 spur gear reduction in a milled aluminum housing. The motor makes 2 ft-lb at stall and
   the output shaft is 1/2 inch hex. Check the teeth, the bearings and the center distances."
3. "Use AI-Gineer to design a bent 5052 sheet-metal tray for a 6 by 4 inch circuit board, and show me the flat pattern."
4. `/cad-intake gearbox`: Claude asks the questions that set a design up to come out right, then waits for your answers.

## What you get
- **A spec first.** Every number lives in one file and is marked as sourced, calculated or assumed, so nothing is
  guessed silently.
- **Real geometry.** Involute gears, belt pulleys, bearings, stock-length screws and true curves, built as solids in one
  shared frame so parts drop into an assembly in the right place.
- **Checks at nominal and worst case.** Clearances between parts, moving parts swept through their travel, tolerance
  stack-ups, gear meshes, bolted joints and bearing life.
- **Strength.** Hand calculations for sizing, then finite element analysis (FEA) on the real shape, compared across two
  meshes and against the hand calculation.
- **Can it be made?** Design-for-manufacture checks for machining, 3D printing, sheet metal, plate, die casting and
  injection molding: tool radii, draft, wall thickness, undercuts, hole rules and flat patterns.
- **Small edits that stay small.** Ask for one change to a part you've accepted. Say where it may go, and anything that moves
  outside that stops the release. Each new release also lists what differs from the last one, and names any part it didn't
  compare, such as one with more than 500 faces.
- **Files for the shop.** Named STEP files, a BOM, mass and center of gravity, one-page drawings with the tolerances that
  matter, and a list of what changed since last time.

**How long a full check takes** depends on the assembly. 0.4.1 made it faster where detailed parts sit close together, like
meshing gears, and left it about the same elsewhere. These are medians on one 4-core cloud computer, with the same findings
from both versions:

| What was timed | 0.4.0 | 0.4.1 |
|---|---|---|
| The planetary gearbox above, 44 parts: full check with export | 282 s | 76 s |
| The same gearbox, one number changed, then released | 260 s | 74 s |
| A made-up plate assembly, 52 parts, with a 654-face plate: full check with export | 63 s | 61 s |
| The idler gear example, 13 parts: full check with export | 24 s | 24 s |
| A quick preview of the gearbox | 17 s | 17 s |

Your own assembly may gain more, less or nothing. To measure whole parts every time, as an audit, set
`AIGINEER_FULL_DISTANCE=1`.

The checks find a lot, but they don't replace an engineer. Have a qualified person review anything where a failure could
hurt someone, and read the report's list of assumptions before you order parts.

## Install
You can install AI-Gineer directly from this repository without using Claude's plugin directory.

**In Claude on the web or desktop:** open Plugins, choose Add, then Add marketplace, enter `gmontywatson-coder/ai-gineer`
and install AI-Gineer. Code execution has to be on in Settings, under Capabilities.

**In Claude Code:**

```
/plugin marketplace add gmontywatson-coder/ai-gineer
/plugin install ai-gineer@ai-gineer
```

**From Claude's plugin directory:** if you're reading this in Claude, press the add button on this page.

**The CAD library.** AI-Gineer needs Python 3.12 or newer and two packages. Claude asks before it installs them, or you
can do it yourself:

```
python3 -m pip install build123d==0.15.0 matplotlib==3.11.2
```

For FEA on the real shape, add these two. Without them the stress run is skipped and the report says so:

```
python3 -m pip install gmsh==5.0.0 scikit-fem==13.1.0
```

## Commands
| Command | What it does |
|---|---|
| `/cad-intake` | Asks the design-review questions and writes down the requirements |
| `/cad-new-module` | Starts a new design with its spec file and sections |
| `/cad-build` | Builds, checks and previews one section or the whole design |
| `/cad-drop` | Lists what to import into Onshape, with a version name and notes |

In a regular Claude chat, just ask: the same steps run without typing a command. In Claude Code and Cowork, a helper
agent can also build separate sections side by side.

## What it runs, reads and sends
- **Runs:** Python on your computer, or in Claude's own workspace in a chat. It builds and checks parts there and writes
  files to your design's folder, plus a cache folder named `.aigineer_cache`. A package for another engineer goes to the
  folder you name. Long checks, and the test build of a package, start extra Python processes and stop them when they finish.
- **Installs:** only the packages listed above, from PyPI, and only after you agree.
- **Reads:** your messages, your design folder and the files you give it. If you have accounts such as Drive, Slack or
  mail connected to Claude, it asks before it looks in them for facts about the design. From your computer's environment
  its code reads only its own settings, whose names start with `AIGINEER_`. The extra processes start with the same
  environment as the one that starts them.
- **Looks up:** public web pages, when a design needs a number or a principle that isn't in its own references. It notes
  the link.
- **Sends:** nothing of its own. The plugin has no server, no account, no analytics and no tracking, and its code makes no network calls.
  It never calls Onshape; you import the files yourself.

## Working with Onshape
Each design gets one shared source document. You import or update the STEP files there, save a version, and derive parts
from it into your own documents, so comments, branches, assemblies and drawings stay in Onshape. No Onshape API calls are
used. Any other CAD program can open the same STEP files.

## Troubleshooting
- **"No module named build123d":** run the first install command above with the same Python that Claude uses.
- **pip can't find that build123d version:** check `python3 --version`. It has to be 3.12 or newer.
- **The stress run is skipped:** install gmsh and scikit-fem. A bare Linux machine may also need the system's OpenGL
  libraries for gmsh.
- **To test an install:** run `python3 examples/idler_gear/build.py` from the plugin folder. It builds and checks a small
  idler gear assembly.

Questions, bugs or a security concern: open an issue at https://github.com/gmontywatson-coder/ai-gineer/issues

## For contributors
- `skills/edit-part/SKILL.md` is a short one for changing one thing in a part that already exists.
- `skills/ai-gineer/SKILL.md` is the workflow, `references/` holds the design and process knowledge it loads on demand, and
  `lib/aigineer/` is the Python library.
- `examples/planetary_gearbox/` is the gearbox above, with everything it was built from.
- `examples/local_edit/` adds two pockets to an accepted part. `python3 -m aigineer.edit` tries, releases or undoes one number.
- `examples/checks/run.py` works through the stress, stack-up, joint, bearing, drawing and sheet-metal checks.
- `qualification/` is the test suite. Run
  `python3 qualification/run.py --lib skills/ai-gineer/lib` before you change a check.
- Units are inches throughout. Files are exported at true size.

## License
MIT. See `LICENSE`.

AI-Gineer is an independent project and isn't made or endorsed by Anthropic or Onshape.
