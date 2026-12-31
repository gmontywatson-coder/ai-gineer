---
description: "Prepare an Onshape drop of a built module: files to import or Update, version name and notes"
argument-hint: <module>
---
Use the ai-gineer skill and references/onshape-collab.md. For $ARGUMENTS:
1. Confirm the last build is clean (check.json) and current (manifest.json written after the last SPEC edit).
2. List exactly which STEP file goes into which tab of the module's Claude source document (import or Update), the version name to use and the version description (changed parts, removed parts, OPEN items).
3. If the SPEC changed, regenerate spec_variables.fs and say which Feature Studio to paste it into.
Do not call any Onshape connector or API tool: the user does the import and versioning in the browser. If they ask for API use, say how many calls it may take and wait for their yes.
