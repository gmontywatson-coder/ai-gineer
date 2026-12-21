# Engineering checks: stress, stacks, joints, bearings

Read this before sizing a load path, a fit chain, a bolted joint or a bearing. The code is in `lib/aigineer`:
`stress.py`, `stackup.py`, `joints.py`. Run them in the build so their fails and reviews reach the gate and the report.

## The mindset
A check is only as good as its inputs, and its inputs are givens like any other (`references/challenge.md`). The
load case, the life the product needs, the backlash band, the friction: each is a requirement with an owner, and the
first question is whether it is the real one. A check that passes on a made-up load proves nothing. A check that
fails is a question to ask before it is a thing to fix: is the need real, is the model right, or is the design wrong?

Doubt your own numbers the same way. Every check here compares two views of the same thing (two mesh sizes, worst
case and statistical, a hand calc and an FEA run) and says when they disagree. Disagreement means a model is wrong;
find out which before you act on either.

## Stress on the real shape (`stress.fea`)
- Use it on every part with `role="structure"` that carries a SPEC load, once the shape is real. Hand sizing
  (`strength.py`) picks the section; FEA checks the part you actually built, where pockets, holes and fillets are.
- Supports and loads are faces picked by geometry (`on_plane`, `cylinder`, `near`, `box`). Pick what really
  holds it: the bolt holes or the clamped face, not "the whole back". Spread a load over the face that carries it.
- `r.apply(part)` sets `sf` from the body peak and writes the summary into the note. The gate then sees it.
- Read the flags:
  - *mesh change over 10%*: not settled. A sharp inside corner never settles: its true stress has no limit.
    Give it a radius; the build was going to need one anyway.
  - *FEA vs hand calc outside 0.5x to 2x*: one model is wrong. Check the supports, the load faces, the section.
  - *support peak above body peak*: usually a rigid fixture or point load artifact. If the real joint is that
    stiff, it is real.
- Linear only: no contact, no yield, no buckling. A long thin member in compression needs a buckling check.
  A printed or molded part needs its process's weak direction in the material choice.
- Without gmsh and scikit-fem, `fea()` returns None. Say in the report that the stress run was skipped and the
  safety factors are from hand calcs.

## Tolerance stacks (`stackup.stack`)
- Write one for every chain whose end result matters: gear center distances, bearing preload and end float,
  a running gap between parts in different motion groups, a shaft's axial stack, a hole pattern across two parts.
- `need` is the band the function needs, with its source: the backlash band of the mesh, the gap that must stay
  open, the maker's preload range. Not a habit.
- Bought parts and standards are `fixed=True` (bearing clearance, catalog stock). They never get "allocated".
- Read the result in this order:
  1. Is the mean centered in the need band? Moving a nominal is free. Tightening is not.
  2. Does one dimension carry most of the stack? Then change the design so it leaves the chain: locate both ends
     from one datum, machine them in one setup, let a slot, shim or adjustable feature take it up, use a dowel to
     carry alignment so everything else can be loose. This usually saves more than any tolerance change.
  3. Only then tighten, and only the dimensions the allocation names. The allocation starts every made dimension at
     what its process holds for free and tightens the biggest contributor one standard step at a time.
- Worst case is the default for one-offs and small runs. RSS (statistical) assumes many parts and centered
  processes; with three or four contributors, or drifting processes, trust the worst case.
- `m.stack(s)` puts it in the gate and its allocated tolerances on the drawings of the parts it names.

## Bolted joints (`joints.bolt_joint`)
- A screw clamps by stretching. Check the preload against what the internal thread can hold: in aluminum, plastic or
  a print the thread usually strips before the screw yields, and the check says how much engagement full strength
  needs. In soft or printed material prefer a threaded insert, a through bolt and nut, or a bonded insert.
- A joint that carries shear by friction must not slip: slipping frets, loosens and wallows holes. If it slips,
  carry the shear with a dowel or a shoulder, add screws, or raise preload.
- A joint in tension must not open: once open the screw sees the whole load and fatigues.
- The tightening torque is an estimate (the torque-to-preload scatter is about +/-25%). Where the fastener maker or
  the insert maker gives a torque, use theirs and say so.

## Bearings (`joints.bearing_life`)
- C and C0 come from the maker's page for that part number. Ask the user for the page if it is not in the build.
- Do the shaft free-body to get the radial and axial load at each bearing. Don't split a load by eye.
- The life requirement (hours at a speed) is a requirement with an owner. With none given, the check asks for one.
- A life far above the need says a smaller, lighter bearing may do, unless the shaft size, stiffness or a static
  shock load sets it. Say which.

## Bought parts and their files
The plugin does not keep a parts catalog: it can make anything, so the user's real parts are the source. When a
build needs a bought part (screw, bearing, motor, insert, gear, extrusion), ask the user for the maker's part number
and the STEP file. Tell them where these usually are: the maker's or distributor's product page (most industrial
distributors give a STEP per part number), or the CAD library inside their CAD tool. Never model a bought part from
memory; an estimated envelope is marked and listed until the real file arrives.
