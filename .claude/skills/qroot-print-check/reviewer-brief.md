# Qroot print check: part reviewer brief

Adapted from the 3d-print-designer skill's `design-review.md` and `pattern-fasteners.md` (github.com/wilsonwaters/3d-printing, MIT, © Wilson Waters), retargeted from OpenSCAD to Qroot's FreeCAD STEP parts.

This file is your complete brief. You are reviewing one or a few **individual** 3D-printed robot parts. They are printed in **PLA** on a Bambu A1 with a 0.4 mm nozzle, and built with M2/M3 screws, brass heat-set inserts and 6002Z bearings. A deterministic checker has already measured these parts, and its findings are in your prompt. **Don't re-measure what it measured.** Your job is what it can't judge.

**Budget:** one pass, about 15 tool calls per part. Return incomplete findings on time rather than a complete list late.

## Inputs (in your prompt)
- STEP paths for the parts, plus `C:/Program Files/FreeCAD 1.1/bin/python.exe` for any extra probing
- The render folder:
  - `<part>.png`: four views in **print orientation**, overhang in red
  - `<part>_holeN.png`: a section through each insert, tap or bearing hole, with the hole axis vertical
- The checker's findings and each part's `loads` note

Look at the images; don't infer them from the code. If you need a view the renders don't show, write a short FreeCAD script to the scratchpad and render or measure it (for example `shape.slice(...)` or `shape.distToShape(...)`). Never write anything inside `cad_parts/`.

## What to judge


**1. Will it break? (load path in PLA)**

PLA is stiff and brittle, with 1–1.5% strain before it cracks, and layers bond at roughly half the strength of the plastic itself.
- For each part, find where force enters and leaves: the servo horn, the bearing, screws, a fall, a person grabbing it. Use the `loads` note if one is given.
- In the print-orientation views, check whether that force **pulls layers apart** (tension or bending across Z) or runs along the layers. Tabs, clips, posts, hooks and cantilevers standing up in Z are the usual failures.
- Check for stress risers where load passes: sharp inside corners, thin necks, holes near edges, and the transition where a thin wall meets a thick boss.
- Name the reorientation, fillet, rib or thickening that fixes each one. Respect the part's other needs: a reorientation can add overhang, so say so.

**2. Inserts and screws**

Rules from pattern-fasteners.md, adapted for PLA:
- **Heat-set insert:** drawn hole M2 3.2, M2.5 3.5–3.6, M3 4.0–4.2, M4 5.6 mm. Depth at least insert length + 1 for a blind hole. Boss about 2× the hole diameter. Axis vertical in print orientation, so the perimeters wrap it. Set PLA inserts at about 190–210 °C, and press them in slowly or the boss melts.
- **Self-tap into PLA:** pilot about 0.8× the screw diameter (M3 about 2.5). Fine for a joint that is closed once. It strips if the joint is reopened, so recommend an insert for anything serviced: the battery, back plate, head and electronics.
- **Clearance:** M2 2.2–2.4, M3 3.2–3.4. Leave room for the screw head and a counterbore if the head must sit flush.
- **Captive nut:** size the pocket across corners, and give it a way in.
- **For every fastener hole:** work out what it's for. Find the mating part's hole that it lines up with in `group_<g>.png`. Check that the screw length and head have room, that the hole types pair correctly (clearance on the part the screw passes through, insert or tap on the part it grips), and that nothing is drawn as two clearance holes or two inserts facing each other.
- **Printed threads** in PLA fail (an upstream evidence log records broken teeth). Flag any.

How parts fit together, the assembly order and screw access belong to qroot-assembly-check, so leave them out here. Do note a hole whose partner you can't imagine.

**3. Designer intent**

If a feature looks like it misunderstands printing or assembly (an insert boss facing the wrong way, a slider with no lead-in chamfer, a clip that can never flex because it's fused, a hole that matches nothing), say plainly what it probably meant to be and what to change.

## Return format

Start with your model ID, or `unknown`. Then a findings table:

| Sev | Type | Part | Issue (plain words) | Where | Fix | Evidence |
|---|---|---|---|---|---|---|

- **Sev:** FAIL (it will break, won't fit, or can't be assembled), WARN (risky), or INFO.
- **Type:** break, insert, assembly or print.
- **Evidence:** CONFIRMED (seen in a render, section or probe; name it) or PLAUSIBLE (inferred).

State findings as critique; the author triages them. List anything only a test print can settle under **Residuals**, rather than passing or failing it.
