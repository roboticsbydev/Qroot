---
name: qroot-full-test
description: 'Full pre-print test of the Qroot robot design, end to end: refresh the parts manifest, set print orientations with Bambu Studio auto-orient, run the per-part print check and the per-group assembly check on every part, send each group to visual reviewers, merge everything into docs/print_inspection.md, write the designer work list docs/print_design_fixes.md, and (when asked) send the fixes to the designer session and re-test after they report back. Use for "full test", "test the whole design", "inspect everything before printing", "run all checks", or a release / print-day gate. For one part use qroot-print-check; for one group qroot-assembly-check.'
---

# Qroot full test (run everything)

It drives the other skills' checks across every printable part. The engine is `tools/print_inspect.py` (FreeCAD Python), with `tools/print_rules.py` (Bambu A1, PLA) and `cad_parts/print_manifest.yaml`.

## Steps

**0. Inventory.**
- **Find new parts:** `--init-manifest` adds new STEP/STL files from `03_qroot_custom`, `05_bearing_6002z` and `Design`. Drafts and `source_*` get `skip: true`.
- **Set orientations:** `--bambu-orient` uses Bambu Studio's auto-orient for every part that isn't confirmed, and leaves confirmed ones alone.
- **Tell the user** about parts that were added, parts still unconfirmed, and groups that have no `assembly` order.

**1. Full checker run.** It takes 15–20 minutes, so always use `run_in_background` and wait for the notice:
```sh
"C:/Program Files/FreeCAD 1.1/bin/python.exe" tools/print_inspect.py --render "<scratchpad>/ft/renders" --json "<scratchpad>/ft/inspect.json"
```
This one writes `docs/print_inspection.md`, the official full report. Exit 1 means FAILs exist.

**2. Visual review, in parallel, all in one message.**
- **Part reviewers:** one per part with a FAIL or a load-bearing WARN, using the qroot-print-check brief.
- **Group reviewers:** one per multi-part group, using the qroot-assembly-check brief.
- **Model:** `model: "sonnet"` for every reviewer. Skip `_tests` coupon groups.
- **Inputs:** follow those skills' instructions for what each agent receives.

**3. Triage.**
- **Probe disagreements:** when a reviewer and the checker disagree, probe in FreeCAD. The measurement wins.
- **Merge:** add the reviewer findings into `docs/print_inspection.md` under `## Visual review`, one section per group, keeping each CONFIRMED or PLAUSIBLE tag.
- **Record confirmed facts:** write facts the designer or user confirmed into the manifest (`features`, `intended_contacts`, `assembly`, confirmed orientations), so the next run doesn't repeat them.

**4. Designer work list: `docs/print_design_fixes.md`.**
- **Ground rules:** PLA rules, the orientation source, the frame, the source-script map, never write `Design/`, and the recheck command.
- **P1:** FAILs, each with where, measured, required and the change.
- **P2:** design-intent questions.
- **P3:** robustness items, grouped.
- **Housekeeping** and the **hole appendix.**

Mark items from earlier runs that are now fixed as resolved; don't delete them silently.

**5. Hand-off (only when the user asks to send it).**
- **Find the designer:** use `ListAgents` to find the designer session. It's the one working on the CAD files and `cad_parts/`.
- **Send:** use SendMessage with the P1 and P2 items for the parts concerned: the location, the measured value, the required value and the change. Point to `docs/print_design_fixes.md` and give the recheck command.
- **Never ask a peer** to write into `cad_parts/Design/`.
- **When the designer replies:**
  - Record the answers in the manifest.
  - Rerun the affected groups with `--group <g>`, writing the report to the scratchpad.
  - Send back only what's still open.
  - Then update the work list.

**6. Summary to the user.**
- **Fix before printing:** the parts, in plain words.
- **Decide:** the design questions that are still open.
- **Only a print will tell:** the residuals, such as click feel, rail fit and insert pull-out.
- **Housekeeping:** stale `Design/` copies the user may want to replace.

Lead with what they're about to print.

## Extending

A real print that disproves a rule (an insert pulled out, a fit was too tight) is evidence. Change the number in `tools/print_rules.py` with a comment giving the date and the part, then update `tests/test_print_inspect.py`.
