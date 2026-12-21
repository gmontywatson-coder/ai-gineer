---
description: Build, check and preview one section (or all) of a ai-gineer module, then report
argument-hint: <module>/<section> or <module>
---
Use the ai-gineer skill. Build $ARGUMENTS.
1. Re-read the module's spec.py (and SPEC_REV) and `references/decisions.md`. If the SPEC has no CHALLENGES, stop and run `references/challenge.md` first, and send that list before any part. Stay on the stage the module is actually in. If the package (bought parts, frame, envelope, service, keep-outs) is not settled, build only that and stop. Do not add teeth, covers, or fillets to a moving package. The first solid is the deleted one.
2. Before you finish a settled package, write the constraint list: every limit you added that the user did not lock, which want it serves, and whether it hurts the mass or the look. Delete the ones that are yours. Then finish.
3. Run the export, read the PNG previews and a close-up of each new part, and fix what looks wrong. Reject a filled envelope, a barrier built as structure, an interface that is still a plate with holes, and flats meeting at a raw corner (`references/form.md`).
4. Fix every clearance problem AND every part-quality problem in check.json (faceted curves, knife edges, boolean leftovers, thin walls, missing torque transfer, unsourced bought parts, missing role, heavy closeout, no governor, SF under 1, SF above 4 on a structure with no fit forcing it, missing carried-over features). Declare designed gaps with reasons only where the SPEC names them.
5. Review pass: trace each SPEC FUNCTION to the parts that deliver it (a barrier traces to the closeout) and compare with the prototype; size each load-path part with strength.py, including deflection where alignment matters. Repeat build -> check -> look until clean (at least two passes). The passes fix mistakes. They are not the weight design.
6. Report briefly: parts, mass against the budget, top/footprint/CG, check at nominal and worst case, what was deleted, the self-imposed constraints you removed, the governors, changed parts, OPEN items. Do not touch Onshape.
