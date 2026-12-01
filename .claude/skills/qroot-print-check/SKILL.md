---
name: qroot-print-check
description: 'Per-part pre-print check for Qroot 3D-printed parts (PLA, Bambu A1): will it break (thin walls, knife edges, layer-across loads, slender posts, necks, sharp wall roots), are the heat-set insert / screw / bearing holes right (depth, boss wall, orientation, odd sizes), and will it print (bed fit, overhang, first layer, stale Design/ copies). Use for "check this part", "will this break", "are the inserts right", "is it printable", or after a single part STEP/STL changes. For how parts fit together use qroot-assembly-check; for everything at once use qroot-full-test.'
---

# Qroot print check (per part)

The engine is `tools/print_inspect.py`, run on FreeCAD's Python. Its rules are in `tools/print_rules.py`: Bambu A1, 0.4 nozzle, PLA. Its data is `cad_parts/print_manifest.yaml`, which holds each part's file, print orientation, assembly group, known features and the copies you slice. Run it with `--help` for the options; don't read its source.

## Steps

**1. Manifest.**
- **New or renamed parts:** run `--init-manifest` first.
- **Parts with no confirmed print orientation:** run `--bambu-orient --parts <names>`. It uses Bambu Studio's own auto-orient, which is the user's choice of method. Any orientation the user or designer states overrides Bambu: write it as `print_rotation` with `rotation_source: confirmed`.
- **A hole that isn't a fastener** (mic seat, magnet pocket, LED window): once the designer names it, add it to the part's `features: [{at: [x,y,z], kind, note}]`. It then stops being judged as an insert.

**2. Run the part checks.** Renders go to the scratchpad, never to `cad_parts/`:
```sh
"C:/Program Files/FreeCAD 1.1/bin/python.exe" tools/print_inspect.py --no-assembly --parts a,b   # or --group g
    --render "<scratchpad>/pc/renders" --json "<scratchpad>/pc/inspect.json" --report "<scratchpad>/pc/report.md"
```
- **Timing:** about 20–60 s per part. Use `run_in_background` for more than about 6 parts.
- **Exit code:** 1 means a FAIL. That's the verdict, not an error.
- **Output:** partial runs never write `docs/print_inspection.md`. That file belongs to qroot-full-test.

**3. Visual review.** For each part with a FAIL or a load-bearing WARN, spawn one Agent with `model: "sonnet"`. Run several in parallel in one message. Give each one:
- the part name and STEP path
- its render paths (`<part>.png`, `<part>_holeN.png`)
- its findings from the JSON
- its `loads` text from the manifest
- the generating script (map below)
- the line "Read `.claude/skills/qroot-print-check/reviewer-brief.md`, your complete brief."

Skip coupons (`*_test*`) unless asked. If the checker reports something odd (a hole classed as an insert, an unexpected bore), probe it before reporting it. A ray probe or `shape.common()` in a scratch FreeCAD script settles most questions in one call.

**4. Report.** Answer in chat:
- **Fix before printing:** the FAILs and the CONFIRMED breakage or insert problems, each with part, problem in plain words, location, and fix.
- **Check:** the WARNs worth a look.
- **Only a print will tell:** the residuals.

A checker measurement beats a reviewer's guess.

## Reading the output

- **Walls:** near-parallel opposite faces under 1.2 mm are a FAIL, and 1.2–1.8 mm (under 4 lines) is a WARN. Two faces meeting at a shallow angle are a **knife edge**: a print problem, not a break.
- **Holes:**
  - Blind 4.0 mm is an M3 insert, through 3.2–3.6 mm is an M3 clearance, 2.5 mm is an M3 self-tap.
  - A 32.0–32.6 mm hole is a 6002Z seat.
  - A short wider hole on the same axis as a narrower one is a counterbore.
  - Ten or more identical small holes are a vent pattern.
  - Coaxial holes in opposite walls are separate holes.
- **Orientation-dependent findings** (overhang, first layer, slender, neck, sideways insert) are only as right as `print_rotation`.
- **Coordinates** are in the STEP's assembly frame, as in FreeCAD. `print z` is the height above the bed.

## Source scripts (where a fix is made)

| Parts | Script |
|---|---|
| trunk_* , rb3_bracket, fan_holder, custom_board_tunnel | `cad_parts/03_qroot_custom/curvy_trunk/source_make_trunk2.py` |
| head_*_d455, speaker_dock_test_slider | `cad_parts/03_qroot_custom/d455_head/make_d455_head.py` |
| *_6002z | `cad_parts/05_bearing_6002z/make_6002z_parts.py` |
| d455_test_strip* | `cad_parts/03_qroot_custom/d455_test_strip/make_d455_test_strip.py` |
| leg_pod*, leg_pod_cap* | no script in the repo; edit the STEP |
