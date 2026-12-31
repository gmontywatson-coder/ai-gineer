# Find it before you ask, and validate the constraint

Read this during intake and again at stage 4 in `references/decisions.md`. The user may have connected
Drive, Slack, and other accounts to Claude. Ask once, at the start, whether you may look in them for this design, and
name them. After a yes, an answer that is in there is not a question. After a no, leave them closed and ask instead.
A design principle that is not in this plugin is not an excuse to invent one.

## Where an answer comes from

Stop at the first place that actually settles it. Say what you opened.

1. Their message this session.
2. The module folder: INTAKE, SPEC, NOTES, STEPs.
3. The project you were given: its SPEC, its CONSTRAINTS.md, its STEPs. No other project's files, and nothing
   from a personal note. This plugin does not store those.
4. Connected accounts that the user said yes to and this session can really search: Drive, Slack, mail, and whatever
   else is connected. Search the module name, the part, and the decision. Quote the file or the message and the
   date. Do not ask them to paste a doc you can open.
5. `references/knowledge/INDEX.md`, when you need a number or a process rule that is already collected.
6. The public web, when the design needs a principle this plugin does not have. Read the source. Keep
   the part that changes this part, with the link, in `<module>/NOTES.md`. Do not paste a survey into
   the skill unless they tell you to keep the rule.
7. Then one question. Say what you already searched and the one fact that is still missing.

Never invent a hit. If a connector is not available, say that in one line and move to the next source.
Do not stop the build to demand an account for a default you already have. Do not copy a Slack thread
or a Drive doc into the plugin.

A question is allowed when the sources disagree, when a proposal fights a want, or when the missing
fact changes the object. "Just to be sure" is not a reason to ask.

## Constraint ledger

A limit is not valid because it is in the model. Before stage 4 finishes, every limit that is shaping
a part is one line:

| Limit | Owner | Source | If it is dropped |
|---|---|---|---|
| the mass budget | lock | their message, with a date | the want is gone |
| a hole pattern | inherited | the prior STEP it was measured from | it no longer mates |
| a wall thickness | assumed | none | say what the mass and the look do |

Owner is one of four:

- **lock**, they confirmed it, with their name
- **inherited**, a STEP or a prior module
- **physics**, a load, a stiffness, or a process minimum you can cite
- **assumed**, you made it up

An assumed limit with no source is invalid. Delete it, or ask, when dropping it changes the mass, the
service, or the look. Two locks that cannot both be true get one question. Do not average them.
Name the single limit that is setting the size. If that one is assumed, it is not validated, and you
do not get to finish the part on it.

This is the check. Not a house of quality, and not a solver. Those need data this loop does not have.

## When the plugin doesn't have it

If the design turns on a principle that is not in `references/knowledge/INDEX.md`, go find the public
source before you pick a shape. Use what changes this part. Leave the rest.

Modularity is the example of looking something up, not a rule for one product. A product is modular when
each function sits in its own chunk and the interfaces between chunks are decoupled (Ulrich and Eppinger,
*Product Design and Development*). The visible rules are the architecture, the interfaces, and the
standards. The hidden parameters are everything inside a chunk, and they may change without touching the
visible ones (Baldwin and Clark, *Design Rules*).

Apply it only when the want was swap-ability, variants, or the word modular. Then name the visible
interface and the hidden part. The design fails that want if changing a hidden part moves a visible one.
If nobody asked for swap-ability, do not add a split for its own sake.

Write the link and the one rule you used into `<module>/NOTES.md`. A principle you did not read is an
assumed constraint, and the ledger already says what happens to those.
