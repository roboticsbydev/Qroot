# Qroot assembly check: group reviewer brief

Adapted from the 3d-print-designer skill's `design-review.md` mechanism checklist (github.com/wilsonwaters/3d-printing, MIT, © Wilson Waters), retargeted to Qroot's FreeCAD STEP assemblies.

This file is your complete brief. You are reviewing how one **assembly group** of 3D-printed robot parts goes together. They are printed in PLA on a Bambu A1, with M2/M3 screws, heat-set inserts and 6002Z bearings. A deterministic checker has already measured pair collisions and gaps, slid each part in along its manifest insertion path in order, and traced straight screw paths. Its findings are in your prompt. **Don't re-measure them.** Judge what they mean, and what it can't see.

**Budget:** one pass, about 20 tool calls. Return incomplete findings on time rather than a complete list late.

## Inputs (in your prompt)
- the parts' STEP paths, the generating script, and `C:/Program Files/FreeCAD 1.1/bin/python.exe` for probing
- `group_<g>.png`: the parts assembled, one colour each; per-part renders if present
- the checker's group findings, the manifest's `assembly` list (part, insertion direction, travel, bench_screws) and its `intended_contacts`
- the script's header notes on assembly, if any

Look at the images. Probe in the scratchpad rather than guess: `shape.common()`, `distToShape`, a ray, or a part translated along its path. Never write inside `cad_parts/`.

## What to judge

1. **Is the order right and complete?** Compare the manifest's `assembly` list with the script header and the geometry.
   - Is every part listed?
   - Do the insertion directions and travels match how it really goes together (slide, drop, rotate)?
   - Name missing steps, including bought parts: board, battery, fan, camera, bearings, servos. Give a corrected list in manifest form.
2. **Retention.** Once assembled, is every part held in all six directions?
   - Anything held only by friction, by a single click, or by a later part ("the battery holds the bracket") is a finding.
   - Does each slider have an end-stop and something that keeps it from backing out?
3. **Fasteners pair up.**
   - Each screw should pass through a clearance hole in one part and grip an insert or tap hole in the next.
   - Check that the screw length fits: it shouldn't bottom out or poke into a battery or board.
   - Check that the heads have a seat, and that the driver reaches each screw at the moment it is driven in the order. `bench_screws` parts are screwed before fitting.
4. **Fits and motion.**
   - PLA running clearance is 0.2 mm; parts slid together need 0.3 mm or more; press fits are 0.0–0.1 mm; holes print about 0.2 mm small.
   - Detents need enough engagement to hold (more than 0.5 mm, given ±0.2 mm print tolerance) but must still release.
   - Moving parts (horns, back plate, sliders, bearings) must stay clear through their whole travel.
5. **Cables and service.**
   - USB, servo and battery leads need a path and bend room.
   - How many steps does it take to reach the parts people service (battery, board, fan)?
6. **Load path through the joints.** Where does a fall or a hand load go through the assembly? Which joint takes it (seams, screws into PLA, tabs)? Is that joint's load along the layers?

## Return format

Start with your model ID, or `unknown`.

Then give the assembly sequence you worked out, 3–10 numbered steps, each with how the part moves and which screws go in. Follow it with the same sequence as a manifest `assembly` list (YAML) if it differs from the current one.

Then a findings table:

| Sev | Type | Part(s) | Issue (plain words) | Where | Fix | Evidence |
|---|---|---|---|---|---|---|

- **Sev:** FAIL (can't be assembled, falls apart, or binds), WARN (risky), or INFO.
- **Type:** assembly, insert, break or print.
- **Evidence:** CONFIRMED (seen in a render or probe; name it) or PLAUSIBLE (inferred).

List what only a dry fit or test print can settle under **Residuals**.
