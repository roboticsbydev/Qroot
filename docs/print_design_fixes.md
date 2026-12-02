# Qroot print design fixes: brief for the designer agent

Generated 2026-11-30 from `tools/print_inspect.py` (full run) and the qroot-full-test skill. The raw report with every measurement is in `docs/print_inspection.md`. This file is the **work list**: what to change, where, and how to check it's done.

## Ground rules for the designer

- **Printer and material:** Bambu A1 (256³), 0.4 nozzle, **PLA**. A wall needs at least 1.8 mm (4 lines) wherever load passes. Sliding fits need 0.2 mm or more, parts slid together 0.3 mm. PLA holes print about 0.2 mm small.
- **Print orientation:** every part's orientation is **Bambu Studio's auto-orient** result, stored as `print_rotation` in `cad_parts/print_manifest.yaml`. The leg pods instead use the user's own `*_print.stl` orientation. "Print z" below means height above the bed in that orientation. If a fix only works in a different orientation, say so and update the manifest (`rotation_source: confirmed`).
- **Coordinates** `(x, y, z)` are in each part's STEP/assembly frame, the same as in FreeCAD and the generating script.
- **Edit the generating script, not the STEP.** Then re-export:

  | Parts | Source |
  |---|---|
  | trunk_lower, trunk_upper, trunk_back_plate, rb3_bracket, fan_holder, custom_board_tunnel | `cad_parts/03_qroot_custom/curvy_trunk/source_make_trunk2.py` |
  | head_d455, head_base_d455, head_horn_left/right_d455, speaker_dock_test_slider | `cad_parts/03_qroot_custom/d455_head/make_d455_head.py` (FreeCAD 1.1 Python) |
  | head_6002z, head_yaw_to_roll_6002z, roll_motor_bottom_6002z, trunk_bottom_6002z | `cad_parts/05_bearing_6002z/make_6002z_parts.py` |
  | d455_test_strip(_flat) | `cad_parts/03_qroot_custom/d455_test_strip/make_d455_test_strip.py` |
  | leg_pod_left/right, leg_pod_cap_left/right | **no generating script in the repo.** Edit the STEP in FreeCAD, or ask the user where the source lives. |

- **Never write into `cad_parts/Design/`.** It's the user's print-only folder. When a part is fixed and passes, tell the user, and they decide whether to replace the Design copy.
- **Re-check after each fix.** Partial runs write to a scratch report, so the full report isn't overwritten:
  ```sh
  "C:/Program Files/FreeCAD 1.1/bin/python.exe" tools/print_inspect.py --parts <names> --report <scratch>/check.md
  ```
  - **Done** for a part means no FAIL, and every WARN below is fixed or answered with a reason.
  - Run a whole group with `--group curvy_trunk | d455_head | curvy_leg_pod | 05_bearing_6002z` to recheck collisions and gaps.

---

## Full review 2026-12-02 (latest): print batch and test fit

The full checker run and the visual review are in `docs/print_inspection.md`, under `## Visual review (2026-12-02)`. The parts in **bold** are in the print batch `cad_parts/qroot_print_batch_2026-12-02.zip`. Everything else is printed, and the items on it are test-fit checks.

**P1: decide before printing**

1. **head_horn_left/right_d455: the tip prints as one extrusion line.** The section goes 22 → 9 → 2.3 mm² at print z 70–76, generator point (−9, 78) in `HORN_UP`.
   - End the blade in a ≥ 3 mm flat or a ≥ r1.5 round at about z 74–75.
   - Fillet the 4 blade-root corners at (62, 101, 203), (72, 102, 202) and (72, 103, 203) to 1.5–2 mm. That touches only the horn, so it still fits the printed shell.
   - The alternative is to print as is and accept a ragged, fragile tip.
2. **leg_pod / leg_pod_cap, orientation.** Flip both 180° about X: open face on the bed, manifest `[90, 0, 0]`. That hides all supports, gives 6.6 / 11 cm² of bed contact, and prints the pin tip-up as in the fit test. The cost is ~3× the support inside the pod's hidden cavity. The user's call.
3. **leg_pod clearance to the stock left/right_roll_to_pitch bracket: FIXED (2026-12-02).** The pod touched the bracket at neutral (0.0 mm at (4, ±110, 14)) and grazed it over the whole hip-pitch swing. `source_fix_leg_pods.py` fix 6 cuts the bracket's swept envelope plus 1.5 mm from the pod below y 111.1 (834 mm³). Measured gap is now ≥ 1.00 mm from −30° to +70°, on both sides. The pin, mount bosses and print copies are unchanged; 0 FAIL. Side effect: a 0.30 mm knife edge on the hidden inner wall at the cut (4, ±110, 20); deburr it.
4. **battery2_cradle: battery 2 can lift out (17–19 mm to the roof).** Either add a 17–18 mm foam block on the pack top (no reprint), or a strap or bar across the top of the cradle.

**P2: optional design tweaks (cheap, before printing)**
- battery2_cradle: crush-rib interference 0.25 → ~0.1 mm per side (a swollen pack still fits), and `ARM_GUSSET` 2 → 3 mm.
- leg_pod_cap: an anti-rotation peg on the rim. The cap is held against twisting only by friction on the land.
- head horn: a 0.4 mm lead-in chamfer at the dovetail mouth (elephant foot).

**Test fit (printed or about to be)**
- **Neck shaft:** 0.1 mm/side in the 6002Z. Sand the supported underside; never press the bearing on. Confirm the roll-servo coupling holds the head in x (1.3 mm of float), or add a washer.
- **Head:**
  - Crown inserts take head_roll_mount with M3×6–8 driven from below, **before** head_base_d455.
  - Ream the sideways insert pockets with a 4.0 mm drill.
  - Slide one horn on the printed rail before printing the pair.
- **Trunk:**
  - back-plate click pull-off force
  - rb3_bracket against battery 1 (0.2 mm)
  - whether the six M3×5 bottom out in the 3.2 mm pockets
  - battery 1's side play (a foam shim helps)
  - battery 2 leads: 200–220 mm extensions, routed inboard of the seam tabs
- **Leg pods:**
  - What grips the M3 in the stock sheet's d3.2 through-holes: a nut on the inboard face, or a thread-forming screw. Use M3×10–12.
  - The snap pin catches by 0.15 mm with about 5 % slot strain, so print spare caps.

## Open items (2026-12-01): what keeps each group out of `cad_parts/Design/`

`Design/` is sorted as `1_body_stock`, `2_trunk`, `3_head`, `4_leg_tops`, `5_inside_electronics`. See `cad_parts/README.md`.

- **Trunk (`2_trunk`): final.** No open FAILs.
- **Inside electronics (`5_inside_electronics`): final, with items to check in the test fit.**
  - battery2_cradle (new):
    - snap hooks: going in, holding and releasing
    - 0.3 mm arm fit on the printed front tabs
    - crush-rib grip on the real pack
    - base sitting flat on the printed floor
    - 2 mm foam pad on the pack front
    - extension leads to the back door (12 V, charge, balance)
    - don't invert trunk_lower with the pack in
  - rb3_bracket: standoff thread gender, side-edge plugs, and the leftmost back port next to battery 1.
  - custom_board_tunnel: to be **replaced** by the straight custom-board plate, which isn't designed yet. Space: 90 mm long, 108 wide at the front with a 35 × 34 notch for battery 1, 40–45 mm of component height, dropped in before trunk_upper. It also carries the two step-down converters (~100 g).
- **Head (`3_head`): final. The shell and base were printed 2026-11-27; the two horns and the neck shaft are still to print.** The printed STLs are byte-identical to the current export, including the speaker-dock rail. Fixed geometry: the head P2/P3 items below are now things to check on the printed part, not changes to make.
  - Check: the 12 sideways M3 inserts hold, the screws into the crown inserts can be driven, the horns slide and click (0.12 mm at the click), and no edges have chipped.
  - The stock head and expression parts are not needed (user, 2026-12-02).
- **Leg tops (`4_leg_tops`): final 2026-12-02, to print.** Fixed by `curvy_leg_pod/source_fix_leg_pods.py`, which starts from the originals archived in `archive/old_leg_pod_2026-12-02/`. Print check: 0 FAIL.
  - **P1-6:** pocket floor 1.10 → 2.50 mm.
  - **P3:** the pod tongue edge goes from ~0 to a 1.30 mm land, and the cap rim from 0.10 mm to a 1.25 mm land. The 0.25 mm sliver between the pocket and the counterbores is removed, which opens 3.2 mm windows.
  - **P2-6 is not a screw:** it's the pod's barbed d5 snap pin into a catch pocket in the cap. There's nothing to drive, so no tunnel was cut.
  - The pin, slot, catch pocket, spigot and M3 feet are unchanged versus the fit-tested originals. Left and right are exact mirrors. Print copies are fresh.
  - **Mounting:** each pod screws (2× M3 socket head) to the knee_to_ankle sheet on the hip-pitch horn, before the cap goes on. The cap then presses on until the pin clicks.
  - **Check in the test print:**
    - The barb catches by only 0.15 mm on radius, and it sits in layers 1–3 in your orientation (elephant's foot).
    - The cap rim trim leaves a 2.9–5 mm strip of the pod's seat showing.
    - Use a brim on the caps: the dome apex is the only bed contact.
  - **Design copies** are your print orientation, outer face down. The manifest's `print_rotation` is the opposite flip, so its overhang numbers don't describe your copies.
- **Body bearing parts (6002Z):**
  - Hip: `trunk_bottom_6002z` and 2× `roll_motor_bottom_6002z` are **printed, fitted and good** (user, 2026-12-01), and in `1_body_stock`. P1 item 4 is closed by the real part.
  - `head_6002z` is **not used**: the printed D455 head has its own 6002Z seat. P1 item 5 is dropped.
  - **`head_yaw_to_roll_6002z`: ready to print, in `Design/3_head/`** (2026-12-01). P1 item 3 is closed. Checked side by side with the stock `head_yaw_to_roll.stl`:
    - The 0.76 / 0.86 mm walls, the knife edge at (49, ±12, 148) and the narrow section at print z 35 are the same in the stock part. The "0.12 mm" was the knife-edge tip read as a wall.
    - Only the shaft is re-cut: Ø14.8, 8 mm into the 9 mm bearing. Regenerated: single valid solid, same volume (28.84 cm³).
    - Print the shaft solid (100% infill, or 6+ walls). In Bambu's orientation it lies flat, so the layers run along the shaft.
    - The stock part (Ø19.8 shaft) doesn't fit the head's 6002Z.
- **Policy:** retrain with the final masses: battery 2 at the front-right, the converters, and the plate. First remove the 0.06 kg placeholder from the sts3235 profile.

## Trunk: status after the full test (2026-11-30, latest)

The full report is in `docs/print_inspection_trunk.md`. **No open FAILs.** The only checker FAILs left are the six accepted 3.2 mm insert pockets and their 0.8 mm floor. Everything in P1–P3 below that concerns the trunk is **resolved** or superseded: the mic seat is named, the seam is redesigned with a lip and six screws, and the click, fan, tunnel, floor, pocket and dot-web items are all done.

Still open for the parts not yet printed (rb3_bracket, trunk_back_plate; the shells only cosmetically):
- **rb3_bracket**
  - Thicken the end wall to 3.0–3.5 mm or rib it, and chamfer its root 0.5 mm. It's the weakest load path in a forward knock.
  - Widen the far M2.5 slots in y (the hole positions came from a photo), and widen the +y plate edge.
  - Lip undersides are 0.2 mm over the tongue. Do a test slice first, and raise them to 0.4 mm if they bind.
  - **Superseded by the real-board check below (2026-12-01):** the far holes are 5.2 mm off, not just narrow.

### rb3_bracket vs the real RB3 Gen 2 CAD (2026-12-01)

**Status: DONE (2026-12-01).** The designer applied P1 items 1–5 and the tongue fix in `source_make_trunk2.py`. Print check: 0 FAIL. Assembly check: 0 FAIL. The user measured the printed tongue at about 50 mm along its whole length, so the 0.4 mm sleeve clearance holds. The new STL is copied to `cad_parts/Design/5_inside_electronics/rb3_bracket.stl`, and the previous version is archived in `cad_parts/archive/old_trunk_design/`. Still open: the standoff thread gender, the side-edge plugs and the leftmost back port next to the battery. Check these in the dry fit.

Source: `C:/Users/Devansh/Downloads/jero.FCStd`, kit `ROBOTICS_6490_INTENTION_230322__ASM`. The stock camera bracket there (`MIURA-CAMERA-BRACKET`) bolts to the vision mezzanine through four holes. These are the holes our bracket must use. Kit frame → trunk frame: x_t = y_k − 108.9, y_t = HC + 42.6 − x_k, z_t = z_k + (45.1 − standoff − 11.57). The mezzanine top is at kit z 11.57.

| Hole (kit x, y) | Trunk (x, y) with HC 2 | Bracket today |
|---|---|---|
| (4.1, 18.5), (81.1, 18.5): 77.0 apart | (−90.4, 40.5), (−90.4, −36.5) | round holes: **correct** |
| (−4.1, −3.5), (89.3, −3.5): 93.4 apart | (−112.4, 48.7), (−112.4, −44.7) | slots at x −107.2: **5.2 mm too far forward**. An M2.5 screw at the real hole hits 8–10 mm³ of plastic. |

The rows are 22.0 mm apart, not 16.8 mm.

**P1 fixes (the board can't be screwed on as drawn):**
1. Move EAR_X to −112.4 (= −114 + 1.6). The holes can then be round, d 3.0, since the CAD gives the exact positions. Extend the plate back to x ≈ −116.5 on both sides, so each ear hole keeps a ≥ 2.5 mm wall. Today the plate ends at −113, only 0.6 mm behind the hole centre.
2. Raise the stack 4 mm: **10 mm standoffs, not 14.** The real stack is 31.1 mm from the mezzanine top to the heatsink bottom, not 27. With 14 mm standoffs, the heatsink (z 0.03–6.5) sinks 2.6 mm into the fan (top z 2.6), across the whole fan face.
   - With 10 mm: the heatsink clears the fan by 1.4 mm.
   - The tallest parts on the mezzanine top (the 40-pin header, 4.5 mm) still clear the plate by 5.5 mm.
   - The edge connector at kit x 87–95 reaches about 1 mm under the plate. Check it in the dry fit.
3. The heatsink's rear edge (x −117.4) overlaps the battery's front face (x −116) by 1.4 mm across y 25–50. Fix one of two ways:
   - Shift the whole RB3 hole pattern 2 mm forward (NEAR_X −88.4, ear row −110.4) and re-run the slide-out check.
   - Or move the battery and its runners back 2 mm.
   - Keep the battery tab touching the battery either way.
4. HC = 2 leaves the heatsink 0.9 mm from the left wall and 5.1 mm from the right. **HC = 0** centres it with 2.9 mm each side. The "49 left / 55 right" photo figure included plugs.
5. The six M2.5 × 14 hex feet under the heatsink **must come off**. They would go through the fan and fan_holder and into the floor. Put that in the assembly note.

**P2 to settle with a calliper:**
- **Tongue width: CONFIRMED by the user (2026-12-01), now P1.** The real tongue is **50 mm** wide, and the printed sleeve is loose on it. The CAD sections give 50.2. The script uses TY = 27.3 (54.6 wide).
  - Today the hook lips (inner edge ±24.3) catch the tongue by only 0.8 mm per side, with 2.6 mm of play.
  - Fix: TY = 25.0, keep 0.4 mm sleeve clearance per side (inner ±25.4). The lips' inner edge goes to ±22.0, a 3 mm hook. Move the end wall, the left lip and the gussets with TY.
  - The user **cut the four screw heads off** the stock trunk_top, because they fouled the slider. The stock STL still has them, so a sleeve-vs-trunk_top overlap near them is not a real hit.
- **Side-edge plugs.** The kit CAD has cables plugged into both short edges. In the trunk these point at the side walls: y −78 … +74 against walls at ±55, at z ≈ 3–13 and 27–40. Only the back (port) edge has room. List which connectors the robot uses: 12 V in, the Pico's USB-A and the D455's USB-C. Any that sit on a short edge need a right-angle plug or a wall cut-out.
- **Mezzanine posts.** The stock camera bracket is held by M2.5 male-female hex standoffs. Their male end screws into the posts under the mezzanine (the 26.5 mm ear posts and the 8 mm posts), and that is also what clamps the mezzanine at those four holes. Check the thread on the real board before ordering.

**Other trunk items, unchanged:**
- **Denied by the user (2026-11-30); leave these as they are:**
  - back-plate switch/XT window and finger scoop
  - shortening the battery rib by 1 mm
  - specifying the floor-screw length or changing the floor mounts
- **trunk_upper (cosmetic):** the head recesses leave a 0.3 mm sliver at the seam edge. Optionally move the holes up 0.7 mm or more, or slot the recesses open to the seam.
- **Optional:** round the lip segment ends, add a foam pad behind the tunnel, add a rear tie or drop-test the floor mounts.

---

## P1 — must fix before printing (FAIL)

### 1. trunk_upper: M5 insert hole too shallow, thin boss, sideways (resolved: it's the microphone seat, now named in the manifest)
- **Where:** hole d6.30 at (47, 24, 70), axis X.
- **Measured:** 5.5 mm deep, while a 6 mm M5 insert needs 6.0 mm or more (blind: length + 1 = 7 mm for a 6 mm insert). Only **2.0 mm** of plastic around it, against 3.1 mm wanted (boss ≈ 2× hole). The axis lies horizontal in print orientation, so the insert presses across the layer lines.
- **Fix:** first confirm what this hole is for. It may be the back-plate click dimple or a magnet pocket, not an insert. If it is an M5 insert, deepen it to at least 7 mm and grow the boss to ≥ 12.6 mm OD. If it is a magnet or click pocket, give it a name in the script, and the user will add it to the manifest so it stops reading as an insert.

### 2. trunk_upper: thin wall (resolved in the 21:22 re-export)
- The 0.84 mm wall at (50, 14, 51) is gone in the current STEP.
- What's left there is a ~57 mm² knife edge down to 0.97 mm at (51, −26, 52). Blunt it to ≥ 0.8 mm flat (P3).

### 3. head_yaw_to_roll_6002z: near-zero wall
- **Where:** about 111 mm² under 1.2 mm, thinnest **0.12 mm**, at (49, ±12, 148). Also 0.76 mm at (59, −3, 129).
- **Context:** this part takes head yaw torque through the 6002Z, so this is a load path.
- **Fix:** a cut (likely the bearing seat or a servo-horn pocket) almost breaks through the outer surface at (49, ±12, 148). Shrink or move the cut, or add material outside, for ≥ 1.8 mm. Also check the knife edge down to 0.16 mm at the same spot.
- **Also:** the cross-section narrows to 121 mm² at print height 35 mm (median 439 mm²). Every layer there carries the whole head. Widen that neck or add ribs that bridge it.

### 4. trunk_bottom_6002z: thin wall next to the bearing seats
- **Where:** about 41 mm² under 1.2 mm, thinnest **1.04 mm**, at (10, 12, −73) and (−10, 12, −78), beside the two 6002Z seats (d32.20, snug fit).
- **Fix:** thicken the wall around the seats to ≥ 1.8 mm. The bearing loads push straight on this wall. The sliced copy `bambu_hip_6002z/1x_trunk_bottom_6002z.stl` has the same geometry, so re-export it afterwards.

### 5. head_6002z: thin wall
- **Where:** about 182 mm² under 1.2 mm, thinnest **1.01 mm**, at (38, −78, 141) and (36, −75, 151). There's also 182 mm² of knife edge there.
- **Fix:** thicken to ≥ 1.8 mm at that spot, or round over the edge. *(The bearing-seat reading for this part is in the appendix.)*

### 6. leg_pod_left: thin wall
- **Where:** about 74 mm² under 1.2 mm, thinnest 1.10 mm, at (−36, 120, −24). The mirror part, leg_pod_right, is just above the limit (1.30 mm).
- **Fix:** bring both pods to ≥ 1.8 mm there, and keep them mirror-identical.

---

## P2 — design intent: decide or answer (these change what "correct" means)

1. **Head shell inserts vs. print orientation (head_d455).**
   - Bambu's best plane prints the shell **on its back**. That lays all **12 M3 insert holes** sideways: (±62/±84/±69/±44 positions, z 182) and the 4 crown inserts at (46/76, ±27, 227). Sideways inserts in PLA pull out more easily.
   - Choose one:
     - (a) Keep the orientation and accept it. Set the inserts slowly at about 200 °C.
     - (b) Redesign the bosses so the inserts are vertical when printed on its back (rotate the bosses 90°).
     - (c) Print upright. That doubles the overhang (about 17,800 mm² plus 18,600 mm² of ceiling), so supports are needed.
   - Recommended: (a) for the 8 floor-joint inserts, which only clamp. Check (b) for any insert that takes the camera or speaker load.

2. **Crown inserts can't be reached in a straight line (head_d455).** A straight screw path out of the 4 crown inserts at (46/76, ±27, 227) runs into **head_base_d455** within 60 mm.
   - Work out what screws into them, and from where: the speaker dock? the camera bracket?
   - If the screws are driven from inside before the base goes on, write that assembly order in the script header.
   - Otherwise add access holes in the base.

3. **Detent gaps.** The checker measures **0.12 mm** between head_d455 and each horn, and **0.15 mm** between trunk_back_plate and trunk_lower. Anything under 0.2 mm binds in PLA.
   - `head_report.json` says the horn running gap is 0.3 mm with the detent click excepted, so the 0.12 mm is probably the click bump. The trunk back plate also has a click bump.
   - If both are the clicks, add them to the manifest under `groups.<g>.intended_contacts` with the reason, so they report as intended.
   - If not, open the gap to ≥ 0.2 mm.

4. **Holes with no obvious purpose:**
   - head_base_d455: d5.00 at (−78, 0, 176). It matches no screw, insert or bearing.
   - trunk_upper: d6.00 at (24, 0, 54) and (−126, 0, 54), axis Y. trunk_lower has **d4.00 bores 110 mm long** on the same two axes (hip rods or long screws?).
   - Confirm what passes through each one, and size the hole for it plus PLA clearance (+0.2–0.3 mm). A 6 mm hole over a 4 mm bore is either a counterbore for a nut or head, or a mismatch.

5. **Trunk assembly order (screw access).**
   - fan_holder's two M4 clearance holes at (−108, ±25, −12) are blocked by rb3_bracket and trunk_lower.
   - rb3_bracket's two M2.5 clearance holes at (−90, −36/40, 46) are blocked by fan_holder, trunk_upper and the custom_board_tunnel.
   - Write the order in the script header ("fan_holder screws in before rb3_bracket is placed" and so on). Where no order works, add a driver access hole through the blocking part.

6. **Leg pod cap screw (leg_pod_cap_left/right).** The M5 clearance hole at (−35, ±123, −20) has a counterbore (d5.9) but no straight path for the driver. The cap's own curved shell and the pod sit in line. Add a driver tunnel through the cap surface over the counterbore, or move the screw.

---

## P3 — robustness (WARN): fix where load passes, otherwise acknowledge

**Knife edges** (two faces meeting at a shallow angle and tapering to nothing). They print ragged, curl and chip. Blunt each one to ≥ 0.8 mm flat, or round it.

| Part | Area | Thinnest | Where |
|---|---|---|---|
| leg_pod_cap_left / right | ~1,500 mm² each | 0.11 / 0.05 mm | (−30, ±121, −91), (−54, ±122, −63) |
| head_base_d455 | ~1,570 mm² | 0.35 mm | rim at z 175 around (−16, −43), (−44, −12), (−5, −46) |
| head_d455 | ~290 mm² | 0.64 mm | (−47, 3, 178) |
| head_6002z | ~180 mm² | 1.07 mm | (37, −78, 138) |
| leg_pod_left / right | 124 / 173 mm² | 0.38 / 0.11 mm | (−32, ±120, −94) |
| trunk_lower | ~150 mm² | 1.07 mm | (51, 28, 50), (50, −8, 50) |
| head_yaw_to_roll_6002z | ~50 mm² | 0.16 mm | (49, 12, 148), already in P1 |
| d455_test_strip | ~33 mm² | 0.76 mm | (−18, −1, ±8) |

**Sharp inside corners at the foot of standing walls or tabs**, where the layer lines take all the bending. Add a fillet of 1 mm or more, or a 45° gusset, at:
- head_base_d455: 51 corners, 798 mm in total, for example (116, −42, 178) and (25, −69, 178)
- head_6002z: 31 corners, 585 mm
- trunk_lower: 23 corners, for example (−149, ±55, −1) and (−116, 34, −25)
- rb3_bracket: 6 corners, 282 mm, for example (−112, 0, 47) and (−88, 30, 47)
- trunk_bottom_6002z: 5 corners
- fan_holder: 4 corners, 120 mm, at (−97, ±42, −11)
- head horns: 4 each, at (62/72, ±101, 203)
- trunk_upper: 2 corners
- leg pods: 2 each, at (−35, ±123, −20), the cap screw boss

**Slender upright features** (under 20 mm² section, standing in print Z). They snap across the layers.
- **trunk_lower:** 18 of them, up to **25 mm tall**, at print xy (−41, −24…−14), print z 107–132. Probably a comb, grille or rail teeth. Thicken them, tie them together with a rib, or accept this as decorative.
- **head_d455:** 8 posts, 10 mm tall, at print xy (−78, −58), (−75, −63), (−67, −70), print z 120–129.
- **Horns:** one 6 mm tip at print z 71–77. It's fine if it's cosmetic.

**Necks** (the cross-section drops, then grows again):
- roll_motor_bottom_6002z (and its 2× sliced copy): the section drops to 35 mm² at print z 30.3 mm (median 213 mm²). If the roll motor load passes through it, thicken it. Its bed contact is also small (2.0 cm² for 32 mm tall), so add a brim.
- head_yaw_to_roll_6002z: covered in P1.

**Walls between 1.2 and 1.8 mm** (3 lines; fine for skins, weak for bosses): custom_board_tunnel (24,900 mm², the whole part is a 1.5 mm skin), head_d455 (19,600 mm²), trunk_lower, trunk_upper, head_base_d455, leg pods and rb3_bracket. Only thicken areas that take screws, a fall, or a hand grabbing the robot.

**Small bed contact** (add a brim, or a sacrificial mouse-ear): head horns (1.1 cm² for 77 mm tall), custom_board_tunnel (2.7 cm² for 77 mm), roll_motor_bottom_6002z (2.0 cm²), and the tiny first-layer island on the leg-pod caps (0.34 cm²).

**Overhangs in Bambu's orientation** (supports needed, or chamfer the undersides to 45°): trunk_upper 8,070 mm², head_d455 5,970 mm², head_6002z 4,690 mm², leg_pod 4,440 mm² + 5,220 mm² ceiling, leg caps 2,700 mm², head_base 1,900 mm², trunk_lower 1,840 mm², trunk_back_plate 1,160 mm². Big curved shells always need some. Chamfer the flat ceilings where it's easy.

---

## Housekeeping

- **Stale print copies:** `leg_pod_cap_left_print.stl` and `leg_pod_cap_right_print.stl` differ from their STEP by 0.6% volume. Re-export them after the cap fixes.
- **The `Design/` STLs are saved in the assembly frame,** not the print frame. trunk_lower opens 85 mm tall but prints 219 mm tall standing on end, and custom_board_tunnel prints 77 mm, not 46. Either export print copies already rotated to the manifest orientation, or remind the user to use Bambu's auto-orient when slicing. (Bambu picks the same plane, since that's where the manifest orientation came from.)
- **Known overlap:** head_d455 overlaps the stock `head_roll_mount` by 1.5 mm³, as `head_report.json` already records. Leave it if accepted, or trim it.

## Appendix: hole reading per part (for orientation)

- **head_d455:** 12× M3 insert d4.00, 6002Z seat d32.20 (+0.20, snug slip fit) over a d28 shoulder, 121-hole dot pattern.
- **head_base_d455:** 8× M3 clearance d3.20, each with a d6.50 × 1.0 counterbore, matching the shell's 8 floor inserts. Also 2× M4 clearance d4.40, d5.00 (unknown), d15, d20, and a 910-hole dot pattern.
- **trunk_lower:** 4× M3 clearance d3.20 with d6.5 × 1.6 counterbores, 2× d4.00 × 110 mm bores, 127-hole vent pattern.
- **trunk_upper:** 2× M3 clearance d3.40, 1× d6.30 "M5 insert" (P1-1), 2× d6.00 (P2-4), 131-hole vent pattern.
- **trunk_bottom_6002z:** 2× 6002Z seat d32.20 (snug slip fit).
- **head_6002z:** 6002Z seat d32.20 with a 1.4 mm d32.30 lead-in, over a d28 shoulder. Snug slip fit; fine.
- **fan_holder:** 4× M4 clearance d4.30. **rb3_bracket:** 2× M2.5 clearance d3.00.
- **leg_pod_left/right:** 2× M3 clearance d3.50, 2× M5 insert d6.50, d9.00. **leg caps:** M5 clearance d5.20 with a d5.90 counterbore.
