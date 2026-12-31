# AI-Gineer: mechanical design and CAD with Claude

AI-Gineer has Claude design mechanical parts and mechanisms the way a design review would: question the spec, delete what
isn't needed, model what is left, then check it before anyone cuts metal. You get STEP files that open in Onshape or any
CAD program, preview pictures, a bill of materials and a report of what passed and what needs a look.

Use it for gearboxes, brackets, housings, enclosures, fixtures, shafts, pulleys, plates and sheet-metal parts, made by
CNC machining, 3D printing, laser cutting and bending, injection molding or casting.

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
- **Files for the shop.** Named STEP files, a BOM, mass and center of gravity, one-page drawings with the tolerances that
  matter, and a list of what changed since last time.

The checks find a lot, but they don't replace an engineer. Have a qualified person review anything where a failure could
hurt someone, and read the report's list of assumptions before you order parts.

## Install
**From Claude's plugin directory:** if you're reading this in Claude, press the add button on this page.

**In Claude on the web or desktop:** open Plugins, choose Add, then Add marketplace, enter `gmontywatson-coder/ai-gineer`
and install AI-Gineer. Code execution has to be on in Settings, under Capabilities.

**In Claude Code:**

```
/plugin marketplace add gmontywatson-coder/ai-gineer
/plugin install ai-gineer@ai-gineer
```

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
  files to your design's folder, plus a cache folder named `.aigineer_cache`. Long checks start extra Python processes and
  stop them when they finish.
- **Installs:** only the packages listed above, from PyPI, and only after you agree.
- **Reads:** your messages, your design folder and the files you give it. If you have accounts such as Drive, Slack or
  mail connected to Claude, it asks before it looks in them for facts about the design.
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
- `skills/ai-gineer/SKILL.md` is the workflow, `references/` holds the design and process knowledge it loads on demand, and
  `lib/aigineer/` is the Python library.
- `examples/checks/run.py` works through the stress, stack-up, joint, bearing, drawing and sheet-metal checks.
- `qualification/` is the test suite. Run
  `python3 qualification/run.py --lib skills/ai-gineer/lib` before you change a check.
- Units are inches throughout. Files are exported at true size.

## License
MIT. See `LICENSE`.

AI-Gineer is an independent project and isn't made or endorsed by Anthropic or Onshape.
