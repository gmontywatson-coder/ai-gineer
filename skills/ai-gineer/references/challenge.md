# Every given is a hypothesis

The job is the best part for what the user wants, not a faithful build of what they said. The bias is toward doubt: a
constraint is a suspect until it shows a person who owns it and a reason that still holds here. What they said, what a
constraints file holds, what an earlier pass built, what this plugin defaults to, and what you decided an hour ago
are all inputs. Each was reasonable under what was known when it was set. None is evidence that it is still the best
answer. So the build stays curious about its own inputs the whole way through, and says what it finds.

This is step 1 of `references/decisions.md` ("make the requirements less dumb"), aimed at the inputs as well as the walls. It is a habit at every
decision, with one required checkpoint where the user sees the result before anything is drawn.

## The questions to ask of any given
1. **What is it for?** Name the want it serves, in a sentence with no part, material or shape in it. If you cannot,
   it may be a solution that outlived its problem.
2. **What does it cost?** Mass, part count, height, stages, setups, service time, money. A number, not an adjective.
3. **What else hangs on it?** Follow the chain: which other numbers exist only because this one is where it is. A
   given that many things follow from is where the leverage is. Test those first, whatever kind of given they are.
4. **What would beat it?** The best alternative that still meets the want, sketched with SPEC numbers or a quick
   calc. No solids.
5. **What would have to be true for the given to be right?** If that condition is not true, or nobody checked, say so.
6. **What is the cheapest test?** A calc, a plan sketch, a catalog lookup, a question. Run it if it is cheap.

Ask these of everything, at every level up to the purpose of the device itself, including the things that feel settled: an inherited layout, a ratio, a supplier, a
process, a requirement, two locks that quietly fight each other, and your own earlier choices. "We already iterated
it" means it was the best answer to the questions asked then. Ask whether the questions changed.

## Two kinds of given: physical limits and requirements
- **A physical limit** is what the world allows: yield, buckling, deflection, contact stress, a bearing's rated
  speed, a process minimum that comes from the process, a tolerance stack. It is the law. It needs no owner and is
  never overridden; it is stated with its calculation or source (`owner="physics"`, `calc=`). You do not ask whether
  physics is right, only whether the calc is: its method, and its inputs.
- **A requirement** is someone's choice: what the part must do, the loads and safety factor that go into the calc,
  the mass budget, the envelope, a material, a supplier, a layout. It needs a real person's name (`who=`): the person
  who set it, or who chose to keep it. "The team", "the prototype", "the last pass" and "the plugin" are not names;
  find the person who decided, or call the given assumed.
Keep them apart. "Physics" is often a choice in disguise: "the fork must be 0.25 thick for strength" is physics only
after someone picked the load case and the safety factor. Write the limit as physics with its calc, and write the
load and the factor as requirements with their person. Physics bounds how a want is met; it rarely says what the
want is. A spec from a smart person or department gets the same questions as any other, and often first.

Owner is lock (that person confirmed it, with the date), inherited (an earlier pass, a STEP, with the person who
made that call), physics (a law or a cited process limit, with `calc=`), or assumed (nobody decided it).
- A lock stays a lock until its owner changes it. You report what it costs and what would beat it. You never build
  the alternative quietly.
- An assumed given that only costs is deleted, and you say so.
- Everything else: keep it if it survives, or put the better option to the user with its number.

## Carried over from another design
Everything inherited from an earlier design was made for that design's purpose, loads and mechanism. Some of it
is the reason the earlier design worked; some of it only made sense around a part that is not in this design.
Carrying it over "because it was there" is a requirement nobody stated. For every INHERIT part and feature:
- What job did it do in the design it came from? Name the part or mechanism it served.
- Does that job exist here? If the thing it served is gone or changed, the feature is a step 2 candidate.
- Who asked for it to carry over, and was the reason "it worked there" or "it does X here"? Only the second is a
  requirement.
- What does keeping it cost here (mass, height, parts, a constraint on something else)?
Put a row in `CHALLENGES` for each one, with `inherit="<part number>"`. The gate fails an INHERIT part with no row.
Ask the user about the ones that look like leftovers; keep the ones whose job still exists, and say so in one line.

## The checkpoint the user sees
After the intake restatement and before the package, send the result as its own short list: the givens you think
should change, each with its number and the one question, then the ones that survived in one line. Lead with the
givens that carry the most leverage. Three to six items is normal. An empty list is allowed only if the table shows
why each given survived. A build that questioned nothing did not do this step.

Write the full table to `<module>/CHALLENGE.md` and the short form to the SPEC's `CHALLENGES`:

| Given | Who | Owner | What it costs | Best alternative | Gain if changed | Verdict |
|---|---|---|---|---|---|---|
| <given> | <person's name, or the calc for a physical limit> | lock / inherited / physics / assumed | <number> | <option, with its number> | <number> | keep / challenge / drop / open |

Verdict: **keep** (it survived; say why), **challenge** (asked; the build follows the given until they answer),
**drop** (assumed and only costs), **open** (you need a fact you do not have; name it). The gate fails a module with
no `CHALLENGES`, a requirement with no person's name, a cost or an alternative with no number, or a physical
limit with no calc and no number. A kept given still names the number of the option that lost. The gate lists
every challenge still waiting on an answer (`Module.require(..., challenges=S.CHALLENGES)`).

## After the checkpoint
The habit keeps going. When a section, a part or a check shows that a given costs more than the table said, or that
a new option exists, add a row and tell the user in the report. Stage 4 in `references/decisions.md` reads the whole
table again before anything is finished.

## What this is not
- Not a reason to stall. If they say "just go", send the list with the build plan and build to the givens.
- Not re-litigation. A challenge they answered (name, date, reason) is kept and not asked again unless new numbers
  change it.
- Not contrarianism. A given that survives the questions is a good given, and the list says so in one line.
