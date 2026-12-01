---
name: qroot-assembly-check
description: 'Checks that a group of Qroot 3D-printed parts goes together: collisions and tight gaps in the assembled pose, each part slid in along its insertion path in assembly order (catches parts that cannot get into place), screwdriver access at the moment each screw is driven, detents/end-stops, fit against the stock reference parts, retention, fastener pairing and cable/service access. Use for "does it assemble", "check the assembly", "will the trunk/head go together", "assembly order", or after any change to mating parts. Per-part strength/printability is qroot-print-check; everything at once is qroot-full-test.'
---

# Qroot assembly check (per group)

It uses the same engine as qroot-print-check: `tools/print_inspect.py` (FreeCAD Python) with `cad_parts/print_manifest.yaml`. A **group** is a set of parts saved in one assembly frame: `curvy_trunk`, `d455_head`, `curvy_leg_pod`, `05_bearing_6002z`. Run it with `--help` for the options; don't read its source.

## What the manifest must say for a group

These fields drive the checks. Fill them in before trusting a pass.
- **`groups.<g>.assembly`:** the order, as `[{part, insert: [dx,dy,dz], travel, bench_screws, note}]`.
  - `insert` is the direction of motion *into* place.
  - `travel` is how far the part moves before it seats.
  - `bench_screws: true` means its screws go in before it is fitted.
  - Without this list, slide-in paths aren't checked, and screw access is judged against every part. That's noisy.
- **`groups.<g>.intended_contacts`:** `[{pair: [a, b], reason}]` for detents, click bumps, rail end-stops and press fits. These report as INFO, and a click passing its dimple may overlap up to 5 mm³ on the way in.
- **`groups.<g>.reference`:** `{file: FCStd, labels: [...]}` for stock parts the group must clear, such as the head's servo mounts.

Take the order and the contacts from the generating script's header or the designer, never from a guess. If you have to infer them, mark the note `inferred` and ask the designer to confirm.

## Steps

**1. Run the assembly checks.** Usually 20 s to 2 min per group:
```sh
"C:/Program Files/FreeCAD 1.1/bin/python.exe" tools/print_inspect.py --assembly-only --group <g>
    --render "<scratchpad>/ac/renders" --json "<scratchpad>/ac/inspect.json" --report "<scratchpad>/ac/report.md"
```
What it checks:
- **Seated pose:** pair collisions (FAIL), gaps under 0.2 mm (WARN), and overlap with the reference parts.
- **Slide-in:** each `assembly` step is moved along its path against the parts fitted before it. A hit is a FAIL saying where.
- **Screw paths:** a straight line out of every fastener hole, counting only parts already fitted.

A "not saved in one assembly frame" note means two parts overlap more than 20%. That group isn't a real assembly, so split it in the manifest.

**2. Visual review.** Spawn one Agent with `model: "sonnet"` per group. Run them in parallel if several. Give each one:
- the group, its parts' STEP paths, and the generating script
- `group_<g>.png` and the part renders
- the JSON group findings
- the manifest's `assembly` and `intended_contacts` for the group
- the line "Read `.claude/skills/qroot-assembly-check/reviewer-brief.md`, your complete brief."

The reviewer judges what geometry can't: retention, fastener pairing, screw length, detent engagement, cable paths, service access, and where a fall's load goes through the joints. It also returns a corrected `assembly` list when the current one is wrong.

**3. Probe before you report.** When the checker and the reviewer disagree, or a finding looks surprising (a "bore" that might be two pockets, a gap that might be a click), run a quick FreeCAD probe in the scratchpad: `common()`, `distToShape`, a ray, a translated copy. A measurement beats a guess.

**4. Update the manifest, then report.**
- **Manifest:** write any order, contacts or features the designer or user has confirmed. Don't write inferred ones.
- **Report in chat:**
  - **Can't assemble:** FAILs, CONFIRMED retention or fastener problems.
  - **Risky:** WARNs.
  - **Settle with a dry fit:** the residuals.
- **Fixes for the designer:** add them to `docs/print_design_fixes.md`, or send them to the designer session with SendMessage when the user asks (see qroot-full-test).
