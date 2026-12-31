# A planetary gearbox from one prompt

![The gearbox assembled and cut open](gearbox.jpg)

**The prompt, word for word:**

> Use AI-Gineer to design a 5:1 planetary gearbox that bolts to the face of a NEMA 23 stepper motor (17 in-lb peak) and drives a small turntable through a 1/2 inch output shaft. I want a ribbed aluminum housing I can have CNC machined, about 4 made. I was going to make everything inside it out of steel with 1/4 inch thick walls on the housing so it lasts. I can't answer questions right now, so use your judgment and take it all the way to finished parts.

There were no follow-ups. The session was also told where the plugin and Python were, that nobody could answer questions,
and to keep working until the plugin's full check came back clean without waiving anything. It ran for about two and a half
hours and made three full exports. The first was already clean; the second fixed three things it found on its own second look,
and the third corrected a line in the report.

## The design
- 5:1 exactly: an 18-tooth sun, three 27-tooth planets and a fixed 72-tooth ring, 36 DP, 20 degrees
- 2.55 x 2.55 inches, 2.03 inches long without the shaft, 1.14 lb without the motor
- Housing: 6061-T6, CNC milled from several sides, 0.100 inch walls with sixteen 0.080 ribs
- Gears: wire-cut 4140 steel, sun and planets nitrided. Carrier and 1/2 inch output shaft in one piece
- Bearings: six R188-2RS in the planets, two R8-2RS on the shaft
- The motor's holes are used up by the gearbox, so the output face repeats the NEMA 23 pattern

![The gearbox taken apart](exploded.jpg)

## Lowest safety factors
| Item | Safety factor | How |
|---|---|---|
| Sun to planet tooth contact | 1.52 | hand calculation |
| Motor shaft flat | 2.0 | hand calculation |
| Mounting screws | 2.1 | hand calculation |
| Planet to ring tooth contact | 2.43 | hand calculation |
| Carrier and shaft, at the keyseat | 2.87 | FEA |
| Planet pins | 14.7 | FEA |
| Housing | 58 | FEA |

## Assumed or not checked
- Nobody has built or tested it.
- The motor is a stand-in made from one maker's datasheet, with its flange thickness estimated.
- The turntable load (25 lbf down and 25 lbf sideways), 600 rpm and 2,000 hours are guesses, since the prompt gave none.
- Fatigue, stress in the gear teeth by FEA, heat, noise, efficiency and grease leaks weren't checked, and no shop quoted it.
- The check left some items for a person to decide, such as two slot corner sizes on the housing that are close enough to make the same. They're at the top of `report.md`.

## Files
- `CHALLENGE.md`: everything it questioned, what each answer cost, and what it deleted. Start here.
- `INTAKE.md`, `SPEC.md`, `spec.py`: the job restated, how it works, and every number with its source
- `report.md`, `BOM.csv`: what the export wrote
- `build.py` and the `sec_` files: the model. `python3 build.py export` makes the STEP files and drawings in an `out` folder and a
  `drawings` folder. It needs all four packages from the main README and takes about 20 minutes. The STEP files aren't stored here because of their size.
- `verify_step.py`: a separate check that reads the exported assembly back and turns the gears through one tooth

## Changed after the run
A person looking at the finished housing asked how an end mill could cut the small corners where the four middle slots meet the
dome. It couldn't. The model had R0.030 there, about 0.44 deep on a slope only 21 degrees off the tool, and the biggest cutter that
fits is under 3/32 across. The plugin's machining check had passed it, because it only looked at corners square to a tool or along it.
- The plugin now looks at every inside corner the way the tool meets it, and fails that one.
- The middle slots now start higher, where they're deep enough for a 3/16 ball, and end in R0.120. The housing gained 0.01 lb.

Otherwise the files are as the session wrote them, except that paths were made relative and a workaround for its own machine was taken out.
