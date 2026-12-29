# Fabrication profiles

Read this when the parts will be made to one shop's own standard, or when you want a price or an hour count.

The library judges a part by its process. Some rules belong to a shop instead: a drilling grid, the drill sizes it keeps, what
it pays for a cut, the product names it calls its motors. Those sit in a profile, a data file in
`lib/aigineer/profile_data/`, and do nothing until a build picks it:

    from aigineer import use_profile
    use_profile("grid_tube")            # once, before the first part; several names are fine; use_profile() takes them all off

| Profile | What it brings | Pick it when |
|---|---|---|
| `grid_tube` | process `tube_grid` (box tube, holes every 0.5 in from 0.25 at the end, #10 or #8 drills), and a small shop's prices and hours for `tally` | the tube is drilled to that grid, or that shop is the one being priced |
| `robot_motors` | product names of common competition motors, so a stand-in named after one is held to its vendor STEP | a robot build that names motors by product |

- Nothing picks one for you. Don't pick one because the job looks like it: ask who makes the parts, or read it in the intake.
- `tally` has no prices of its own. Without a profile that has them, or a table passed as `shop=`, it stops and says so.
- A process that lives in a profile stops the build if the profile isn't chosen. `tube_frc`, its old name, is still read
  once `grid_tube` is in force. Taking a profile off mid-run fails every part that needs it rather than passing it unchecked.
- The rows in force, with their revision, go to the check workers and into the key of every saved result, so nothing checked
  under one profile is reused under another. `manifest.json` and `report.md` name the profile a release was judged by.
- Another shop: copy a file, give it its own `name` and `revision`, and pick it by path (`use_profile("shop/ours.json")`). Raise the
  revision when you change it.
