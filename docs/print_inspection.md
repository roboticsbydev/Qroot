# Print inspection

Generated 2026-12-02 by `tools/print_inspect.py` for Bambu A1, 0.4 mm nozzle, PLA. Rules: `tools/print_rules.py`.
Coordinates are in each STEP's own frame (open it in FreeCAD to find them); `print z` is height above the bed in the manifest's print orientation.

## Summary

| Part | Verdict | FAIL | WARN | Top issue |
|---|---|---|---|---|
| 1x_trunk_bottom_6002z | FIX FIRST | 1 | 2 | about 27 mm2 of wall is under 1.2 mm (thinnest ~1.03 mm) |
| head_yaw_to_roll_6002z | FIX FIRST | 1 | 4 | about 77 mm2 of wall is under 1.2 mm (thinnest ~0.76 mm) |
| trunk_bottom_6002z | FIX FIRST | 1 | 3 | about 27 mm2 of wall is under 1.2 mm (thinnest ~1.03 mm) |
| trunk_lower | FIX FIRST | 6 | 9 | M3 insert hole d4.00 is 3.2 mm deep; a 3.0 mm M3 insert needs 4.0 mm (length + 1) |
| 2x_roll_motor_bottom_6002z | CHECK | 0 | 3 | no wall under 1.2 mm; 137 mm2 under 1.8 mm (under 4 lines, thinnest 1.50 mm) |
| battery2_cradle | CHECK | 0 | 1 | 5 sharp inside corners at the foot of standing walls/tabs (88 mm total): the layer lines there take all the be |
| cap_fit_test_pod | CHECK | 0 | 1 | no wall under 1.2 mm; 22 mm2 under 1.8 mm (under 4 lines, thinnest 1.76 mm) |
| custom_board_tunnel | CHECK | 0 | 3 | no wall under 1.2 mm; 25366 mm2 under 1.8 mm (under 4 lines, thinnest 1.50 mm) |
| d455_test_strip | CHECK | 0 | 4 | 721 mm2 overhang past 45 deg, 10 mm2 flat ceiling: needs supports in this orientation |
| d455_test_strip_flat | CHECK | 0 | 4 | 353 mm2 overhang past 45 deg, 0 mm2 flat ceiling: needs supports in this orientation |
| fan_holder | CHECK | 0 | 3 | 0 mm2 overhang past 45 deg, 339 mm2 flat ceiling: needs supports in this orientation |
| head_base_d455 | CHECK | 0 | 4 | 1896 mm2 overhang past 45 deg, 529 mm2 flat ceiling: needs supports in this orientation |
| head_d455 | CHECK | 0 | 16 | 5969 mm2 overhang past 45 deg, 2130 mm2 flat ceiling: needs supports in this orientation |
| head_horn_left_d455 | CHECK | 0 | 3 | 1 slender upright feature(s) (pin/tab/post under 20 mm2 section, up to 6 mm tall): they bend across layer line |
| head_horn_right_d455 | CHECK | 0 | 3 | 1 slender upright feature(s) (pin/tab/post under 20 mm2 section, up to 6 mm tall): they bend across layer line |
| leg_pod_cap_left | CHECK | 0 | 2 | 3704 mm2 overhang past 45 deg, 1194 mm2 flat ceiling: needs supports in this orientation |
| leg_pod_cap_right | CHECK | 0 | 2 | 3704 mm2 overhang past 45 deg, 1194 mm2 flat ceiling: needs supports in this orientation |
| leg_pod_left | CHECK | 0 | 5 | 5277 mm2 overhang past 45 deg, 4879 mm2 flat ceiling: needs supports in this orientation |
| leg_pod_right | CHECK | 0 | 5 | 5277 mm2 overhang past 45 deg, 4879 mm2 flat ceiling: needs supports in this orientation |
| rb3_bracket | CHECK | 0 | 3 | 0 mm2 overhang past 45 deg, 272 mm2 flat ceiling: needs supports in this orientation |
| roll_motor_bottom_6002z | CHECK | 0 | 3 | no wall under 1.2 mm; 119 mm2 under 1.8 mm (under 4 lines, thinnest 1.50 mm) |
| speaker_dock_test_slider | CHECK | 0 | 1 | 2 sharp inside corners at the foot of standing walls/tabs (60 mm total): the layer lines there take all the be |
| trunk_back_plate | CHECK | 0 | 1 | 1099 mm2 overhang past 45 deg, 173 mm2 flat ceiling: needs supports in this orientation |
| trunk_upper | CHECK | 0 | 3 | 8081 mm2 overhang past 45 deg, 1107 mm2 flat ceiling: needs supports in this orientation |
| cap_fit_test_cap | OK TO PRINT | 0 | 0 |  |

## Assembly: curvy_leg_pod

| Sev | Issue | Where | Fix |
|---|---|---|---|
| INFO | leg_pod_cap_left slides in clean along [0, -1, 0] over 6 mm |  |  |
| INFO | leg_pod_cap_right slides in clean along [0, 1, 0] over 6 mm |  |  |

## Assembly: curvy_trunk

| Sev | Issue | Where | Fix |
|---|---|---|---|
| INFO | trunk_back_plate / trunk_lower gap only 0.15 mm (intended: back-plate click: r1.4 bump in r1.55 dimple) |  | open to >= 0.2 mm sliding, 0.3+ for parts slid together |
| FAIL | battery2_cradle can't slide in along [0.0, 0.0, -1.0]: hits trunk_lower (35.7 mm3) 11 mm before it is seated |  | change the insertion path or order, or add clearance along it |
| INFO | trunk_upper slides in clean along [0, 0, -1] over 20 mm |  |  |
| INFO | fan_holder slides in clean along [1, 0, 0] over 70 mm |  |  |
| INFO | rb3_bracket slides in clean along [1, 0, 0] over 70 mm |  |  |
| INFO | custom_board_tunnel slides in clean along [1, 0, 0] over 45 mm |  |  |
| INFO | trunk_back_plate slides in clean along [0, 0, -1] over 40 mm |  |  |

## Assembly: d455_head

| Sev | Issue | Where | Fix |
|---|---|---|---|
| INFO | head_d455 / head_horn_left_d455 gap only 0.12 mm (intended: horn detent click (head_report: running gap 0.3, click excepted)) |  | open to >= 0.2 mm sliding, 0.3+ for parts slid together |
| INFO | head_d455 / head_horn_right_d455 gap only 0.12 mm (intended: horn detent click (head_report: running gap 0.3, click excepted)) |  | open to >= 0.2 mm sliding, 0.3+ for parts slid together |
| WARN | head_d455 overlaps reference part head_roll_mount by 1.5 mm3 |  | check the fit in the reference assembly |
| INFO | head_horn_left_d455 slides in clean along [0, 0, -1] over 30 mm |  |  |
| INFO | head_horn_right_d455 slides in clean along [0, 0, -1] over 30 mm |  |  |
| WARN | no straight screw/tool path into head_d455's M3 insert hole: head_base_d455 in line within 60 mm | (76, 28, 227) axis (0.00, 0.00, 1.00) | add an access hole, or change assembly order |
| WARN | no straight screw/tool path into head_d455's M3 insert hole: head_base_d455 in line within 60 mm | (76, -27, 227) axis (0.00, 0.00, 1.00) | add an access hole, or change assembly order |
| WARN | no straight screw/tool path into head_d455's M3 insert hole: head_base_d455 in line within 60 mm | (46, 28, 227) axis (0.00, 0.00, 1.00) | add an access hole, or change assembly order |
| WARN | no straight screw/tool path into head_d455's M3 insert hole: head_base_d455 in line within 60 mm | (46, -27, 227) axis (0.00, 0.00, 1.00) | add an access hole, or change assembly order |

## Assembly: d455_test_strip_tests

| Sev | Issue | Where | Fix |
|---|---|---|---|
| INFO | d455_test_strip / d455_test_strip_flat overlap 94%: not saved in one assembly frame, fit not checked |  |  |
| INFO | no assembly order in the manifest: slide-in paths not checked, screw access judged against every part |  | add groups.<g>.assembly (part, insert direction, travel, bench_screws) from the script header |

## Assembly: 05_bearing_6002z

| Sev | Issue | Where | Fix |
|---|---|---|---|
| INFO | no assembly order in the manifest: slide-in paths not checked, screw access judged against every part |  | add groups.<g>.assembly (part, insert direction, travel, bench_screws) from the script header |

## Parts

### 1x_trunk_bottom_6002z: FIX FIRST

`05_bearing_6002z/bambu_hip_6002z/1x_trunk_bottom_6002z.stl` · print size 54.4 x 108.0 x 73.7 mm · 81.5 cm3 (101 g solid PLA) · rotation [-0.0, 0.0, 0.0] · walls median 25.26 mm, 1st pct 1.5 mm

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 131 mm2 overhang past 45 deg, 569 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | print | about 41 mm2 of knife edge tapers below 1.2 mm (down to 1.09 mm): prints ragged, curls and chips | 1.09 mm at (-10, 12, -78); 1.17 mm at (10, 12, -73) | blunt the edge to >= 0.8 mm flat or round it off |
| FAIL | break | about 27 mm2 of wall is under 1.2 mm (thinnest ~1.03 mm) | 1.03 mm at (10, 12, -78); 1.05 mm at (-10, 12, -78); 1.45 mm at (-9, -11, -78) | thicken to >= 1.8 mm (4 lines) where it carries load |

<details><summary>1 notes</summary>

- STL only: hole, insert and sharp-corner checks need the STEP

</details>

### 2x_roll_motor_bottom_6002z: CHECK

`05_bearing_6002z/bambu_hip_6002z/2x_roll_motor_bottom_6002z.stl` · print size 33.4 x 30.7 x 32.0 mm · 7.9 cm3 (10 g solid PLA) · rotation [0.0, 90.0, 0.0] · walls median 2.9 mm, 1st pct 1.5 mm

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | break | no wall under 1.2 mm; 137 mm2 under 1.8 mm (under 4 lines, thinnest 1.50 mm) | 1.50 mm at (-16, 24, -59); 1.50 mm at (-16, 45, -54) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | break | cross-section narrows to 35 mm2 at print height 30.3 mm (median 213 mm2): every layer line there carries everything above it | print z 30.3 | thicken the neck or reorient so the load runs along the layers |
| WARN | print | only 2.0 cm2 on the bed for a 32 mm tall part: may tip or lift |  | brim, or a flatter orientation |

<details><summary>2 notes</summary>

- STL only: hole, insert and sharp-corner checks need the STEP
- small overhang 83 mm2 / ceiling 70 mm2 (short bridges are fine)

</details>

### battery2_cradle: CHECK

`03_qroot_custom/curvy_trunk/battery2_cradle.step` · print size 33.2 x 105.0 x 97.0 mm · 30.5 cm3 (38 g solid PLA) · rotation [0, 0, 0] · walls median 2.4 mm, 1st pct 2.0 mm

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | break | 5 sharp inside corners at the foot of standing walls/tabs (88 mm total): the layer lines there take all the bending | (21, -20, -19); (30, -3, -19); (30, -37, -19) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>2 notes</summary>

- small overhang 2 mm2 / ceiling 66 mm2 (short bridges are fine)
- 48 other sharp inside corners (1034 mm total)

</details>

### cap_fit_test_cap: OK TO PRINT

`03_qroot_custom/curvy_leg_pod/cap_fit_test_cap.stl` · print size 10.0 x 10.0 x 6.6 mm · 0.6 cm3 (1 g solid PLA) · rotation [180.0, -0.0, 0.0] · walls median 6.6 mm, 1st pct 2.09 mm

<details><summary>2 notes</summary>

- STL only: hole, insert and sharp-corner checks need the STEP
- small overhang 0 mm2 / ceiling 6 mm2 (short bridges are fine)

</details>

### cap_fit_test_pod: CHECK

`03_qroot_custom/curvy_leg_pod/cap_fit_test_pod.stl` · print size 10.0 x 10.0 x 6.4 mm · 0.3 cm3 (0 g solid PLA) · rotation [-0.0, -0.0, 0.0] · walls median 6.4 mm, 1st pct 1.76 mm

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | break | no wall under 1.2 mm; 22 mm2 under 1.8 mm (under 4 lines, thinnest 1.76 mm) | 1.76 mm at (4, 4, 6) | fine for a cover; thicken anything that takes a screw or a fall |

<details><summary>2 notes</summary>

- STL only: hole, insert and sharp-corner checks need the STEP
- small overhang 0 mm2 / ceiling 4 mm2 (short bridges are fine)

</details>

### custom_board_tunnel: CHECK

`03_qroot_custom/curvy_trunk/custom_board_tunnel.step` · print size 46.0 x 56.9 x 77.0 mm · 23.2 cm3 (29 g solid PLA) · rotation [0.0, -90.0, 0.0] · walls median 1.5 mm, 1st pct 1.5 mm

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | break | no wall under 1.2 mm; 25366 mm2 under 1.8 mm (under 4 lines, thinnest 1.50 mm) | 1.50 mm at (-113, -40, 88); 1.50 mm at (-113, -11, 60); 1.50 mm at (-87, -26, 60) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | print | only 2.7 cm2 on the bed for a 77 mm tall part: may tip or lift |  | brim, or a flatter orientation |
| WARN | break | 1 sharp inside corners at the foot of standing walls/tabs (14 mm total): the layer lines there take all the bending | (-75, -42, 73) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>3 notes</summary>

- small overhang 0 mm2 / ceiling 89 mm2 (short bridges are fine)
- 11 other sharp inside corners (502 mm total)
- print copy Design/5_inside_electronics/custom_board_tunnel.stl is 46 mm tall as saved, 77 mm in the manifest's print orientation: lay it the manifest's way in the slicer

</details>

### d455_test_strip: CHECK

`03_qroot_custom/d455_test_strip/d455_test_strip.step` · print size 128.0 x 33.0 x 5.0 mm · 6.7 cm3 (8 g solid PLA) · rotation [90.0, 0.0, 0.0] · walls median 2.0 mm, 1st pct 1.25 mm
Holes: 214x pattern d1.20

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 721 mm2 overhang past 45 deg, 10 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | print | about 27 mm2 of knife edge tapers below 1.2 mm (down to 0.77 mm): prints ragged, curls and chips | 0.77 mm at (18, -1, 6); 1.06 mm at (19, 0, -6) | blunt the edge to >= 0.8 mm flat or round it off |
| WARN | break | no wall under 1.2 mm; 1930 mm2 under 1.8 mm (under 4 lines, thinnest 1.23 mm) | 1.23 mm at (44, 0, 15); 1.23 mm at (-43, 0, 15); 1.23 mm at (-1, -1, 15) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | break | 1 sharp inside corners at the foot of standing walls/tabs (95 mm total): the layer lines there take all the bending | (0, 0, -15) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>1 notes</summary>

- 214 identical d1.20 holes: a vent / grill / dot pattern, not checked as fasteners

</details>

### d455_test_strip_flat: CHECK

`03_qroot_custom/d455_test_strip/d455_test_strip_flat.step` · print size 128.0 x 33.0 x 4.2 mm · 5.0 cm3 (6 g solid PLA) · rotation [90.0, 0.0, -0.0] · walls median 1.2 mm, 1st pct 1.2 mm

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 353 mm2 overhang past 45 deg, 0 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | print | about 58 mm2 of knife edge tapers below 1.2 mm (down to 0.46 mm): prints ragged, curls and chips | 0.46 mm at (16, -0, -8); 0.46 mm at (-19, -0, 6); 0.92 mm at (18, -1, 7) | blunt the edge to >= 0.8 mm flat or round it off |
| WARN | break | no wall under 1.2 mm; 7626 mm2 under 1.8 mm (under 4 lines, thinnest 1.20 mm) | 1.20 mm at (26, -1, 5); 1.20 mm at (33, -1, -3); 1.20 mm at (-57, 0, -7) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | break | 2 sharp inside corners at the foot of standing walls/tabs (190 mm total): the layer lines there take all the bending | (0, 0, 15); (0, 0, -15) | add a >= 1 mm fillet or a 45 deg gusset at the root |

### fan_holder: CHECK

`03_qroot_custom/curvy_trunk/fan_holder.step` · print size 61.4 x 104.8 x 14.2 mm · 11.9 cm3 (15 g solid PLA) · rotation [0.0, -0.0, 0.0] · walls median 2.5 mm, 1st pct 1.25 mm
Holes: 4x M4 clearance d4.30

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 0 mm2 overhang past 45 deg, 339 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | break | no wall under 1.2 mm; 422 mm2 under 1.8 mm (under 4 lines, thinnest 1.25 mm) | 1.25 mm at (-102, 46, -2); 1.25 mm at (-102, -45, -1); 1.25 mm at (-92, 46, -2) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | break | 2 sharp inside corners at the foot of standing walls/tabs (60 mm total): the layer lines there take all the bending | (-97, -45, -12); (-97, 45, -12) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>1 notes</summary>

- 10 other sharp inside corners (300 mm total)

</details>

### head_base_d455: CHECK

`03_qroot_custom/d455_head/head_base_d455.step` · print size 217.2 x 196.8 x 57.1 mm · 130.1 cm3 (161 g solid PLA) · rotation [0.0, 0.0, 0.0] · walls median 3.0 mm, 1st pct 1.68 mm
Holes: 8x M3 clearance d3.20, 2x M4 clearance d4.40, 8x counterbore d6.50, 1x other d15.00, 1x other d20.00, 1x other d5.00, 910x pattern d1.20

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 1896 mm2 overhang past 45 deg, 529 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | print | about 1500 mm2 of knife edge tapers below 1.2 mm (down to 0.35 mm): prints ragged, curls and chips | 0.35 mm at (-16, -43, 175); 0.35 mm at (-44, -12, 175); 0.35 mm at (-5, -46, 175) | blunt the edge to >= 0.8 mm flat or round it off |
| WARN | break | no wall under 1.2 mm; 1705 mm2 under 1.8 mm (under 4 lines, thinnest 1.39 mm) | 1.39 mm at (-43, -23, 176); 1.39 mm at (36, -35, 176); 1.39 mm at (-2, -49, 176) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | break | 51 sharp inside corners at the foot of standing walls/tabs (798 mm total): the layer lines there take all the bending | (116, -42, 178); (25, -69, 178); (25, -63, 178) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>11 notes</summary>

- 43 other sharp inside corners (373 mm total)
- 910 identical d1.20 holes: a vent / grill / dot pattern, not checked as fasteners
- hole d5.00 matches no standard screw, insert or bearing: what goes here? ((-78, 0, 176) axis (0.00, 0.00, 1.00))
- counterbore d6.50 x 1.0 mm over a d3.20 hole (screw head seat) ((-15, -62, 175))
- counterbore d6.50 x 1.0 mm over a d3.20 hole (screw head seat) ((-87, -44, 175))
- counterbore d6.50 x 1.0 mm over a d3.20 hole (screw head seat) ((61, -84, 175))
- counterbore d6.50 x 1.0 mm over a d3.20 hole (screw head seat) ((86, -69, 175))
- counterbore d6.50 x 1.0 mm over a d3.20 hole (screw head seat) ((-87, 45, 175))
- counterbore d6.50 x 1.0 mm over a d3.20 hole (screw head seat) ((-15, 62, 175))
- counterbore d6.50 x 1.0 mm over a d3.20 hole (screw head seat) ((61, 84, 175))
- counterbore d6.50 x 1.0 mm over a d3.20 hole (screw head seat) ((86, 69, 175))

</details>

### head_d455: CHECK

`03_qroot_custom/d455_head/head_d455.step` · print size 166.9 x 166.9 x 217.2 mm · 156.7 cm3 (194 g solid PLA) · rotation [-45.0, -90.0, 0.0] · walls median 2.0 mm, 1st pct 1.53 mm
Holes: 1x 6002Z bearing d32.20, 12x M3 insert d4.00, 1x other d28.00, 121x pattern d1.20

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 5969 mm2 overhang past 45 deg, 2130 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | print | about 95 mm2 of knife edge tapers below 1.2 mm (down to 0.64 mm): prints ragged, curls and chips | 0.64 mm at (-47, 3, 178) | blunt the edge to >= 0.8 mm flat or round it off |
| WARN | break | no wall under 1.2 mm; 19075 mm2 under 1.8 mm (under 4 lines, thinnest 1.35 mm) | 1.35 mm at (-46, -5, 179); 1.45 mm at (-90, 67, 206); 1.48 mm at (-87, -71, 207) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | break | 8 slender upright feature(s) (pin/tab/post under 20 mm2 section, up to 10 mm tall): they bend across layer lines and snap off | print xy (-78, -58) z 120-129; print xy (-75, -63) z 120-129; print xy (-67, -70) z 120-129 | lay the part so the feature lies flat, thicken it, or use a metal pin |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (86, 69, 182) axis (0.00, 0.00, 1.00) | turn the hole vertical in print orientation, or use a captive nut |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (61, 84, 182) axis (0.00, 0.00, 1.00) | turn the hole vertical in print orientation, or use a captive nut |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (86, -69, 182) axis (0.00, 0.00, 1.00) | turn the hole vertical in print orientation, or use a captive nut |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (76, 28, 227) axis (0.00, 0.00, 1.00) | turn the hole vertical in print orientation, or use a captive nut |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (76, -27, 227) axis (0.00, 0.00, 1.00) | turn the hole vertical in print orientation, or use a captive nut |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (46, 28, 227) axis (0.00, 0.00, 1.00) | turn the hole vertical in print orientation, or use a captive nut |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (46, -27, 227) axis (0.00, 0.00, 1.00) | turn the hole vertical in print orientation, or use a captive nut |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (61, -84, 182) axis (0.00, 0.00, 1.00) | turn the hole vertical in print orientation, or use a captive nut |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (-15, 62, 182) axis (0.00, 0.00, 1.00) | turn the hole vertical in print orientation, or use a captive nut |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (-15, -62, 182) axis (0.00, 0.00, 1.00) | turn the hole vertical in print orientation, or use a captive nut |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (-87, 45, 182) axis (0.00, 0.00, 1.00) | turn the hole vertical in print orientation, or use a captive nut |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (-87, -44, 182) axis (0.00, 0.00, 1.00) | turn the hole vertical in print orientation, or use a captive nut |

<details><summary>4 notes</summary>

- 8 other sharp inside corners (112 mm total)
- 121 identical d1.20 holes: a vent / grill / dot pattern, not checked as fasteners
- 6002Z seat d32.20 vs OD 32.0 (+0.20): snug slip fit ((-45, 0, 194) axis (1.00, 0.00, 0.00))
- print copy Design/3_head/head_d455.stl is 57 mm tall as saved, 217 mm in the manifest's print orientation: lay it the manifest's way in the slicer

</details>

### head_horn_left_d455: CHECK

`03_qroot_custom/d455_head/head_horn_left_d455.step` · print size 24.0 x 16.5 x 77.1 mm · 6.6 cm3 (8 g solid PLA) · rotation [-0.0, -0.0, 0.0] · walls median 5.0 mm, 1st pct 2.5 mm

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | break | 1 slender upright feature(s) (pin/tab/post under 20 mm2 section, up to 6 mm tall): they bend across layer lines and snap off | print xy (-8, 4) z 71-77 | lay the part so the feature lies flat, thicken it, or use a metal pin |
| WARN | print | only 1.1 cm2 on the bed for a 77 mm tall part: may tip or lift |  | brim, or a flatter orientation |
| WARN | break | 4 sharp inside corners at the foot of standing walls/tabs (32 mm total): the layer lines there take all the bending | (62, 101, 203); (72, 102, 202); (72, 103, 203) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>2 notes</summary>

- small overhang 2 mm2 / ceiling 42 mm2 (short bridges are fine)
- 14 other sharp inside corners (120 mm total)

</details>

### head_horn_right_d455: CHECK

`03_qroot_custom/d455_head/head_horn_right_d455.step` · print size 24.0 x 16.5 x 77.1 mm · 6.6 cm3 (8 g solid PLA) · rotation [0.0, -0.0, -0.0] · walls median 5.0 mm, 1st pct 2.5 mm

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | break | 1 slender upright feature(s) (pin/tab/post under 20 mm2 section, up to 6 mm tall): they bend across layer lines and snap off | print xy (-8, -4) z 71-77 | lay the part so the feature lies flat, thicken it, or use a metal pin |
| WARN | print | only 1.1 cm2 on the bed for a 77 mm tall part: may tip or lift |  | brim, or a flatter orientation |
| WARN | break | 4 sharp inside corners at the foot of standing walls/tabs (32 mm total): the layer lines there take all the bending | (62, -101, 203); (72, -102, 202); (72, -103, 203) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>2 notes</summary>

- small overhang 2 mm2 / ceiling 42 mm2 (short bridges are fine)
- 14 other sharp inside corners (120 mm total)

</details>

### head_yaw_to_roll_6002z: FIX FIRST

`05_bearing_6002z/head_yaw_to_roll_6002z.step` · print size 80.0 x 79.9 x 42.2 mm · 28.8 cm3 (36 g solid PLA) · rotation [0.0, 0.0, -135.69] · walls median 6.0 mm, 1st pct 1.84 mm

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 185 mm2 overhang past 45 deg, 282 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | print | about 60 mm2 of knife edge tapers below 1.2 mm (down to 0.81 mm): prints ragged, curls and chips | 0.81 mm at (57, 3, 129); 1.04 mm at (47, -10, 148); 1.13 mm at (47, 11, 148) | blunt the edge to >= 0.8 mm flat or round it off |
| FAIL | break | about 77 mm2 of wall is under 1.2 mm (thinnest ~0.76 mm) | 0.76 mm at (58, 4, 129); 0.86 mm at (49, 12, 146); 0.86 mm at (49, -12, 146) | thicken to >= 1.8 mm (4 lines) where it carries load |
| WARN | break | cross-section narrows to 121 mm2 at print height 35.3 mm (median 439 mm2): every layer line there carries everything above it | print z 35.3 | thicken the neck or reorient so the load runs along the layers |
| WARN | break | 6 sharp inside corners at the foot of standing walls/tabs (83 mm total): the layer lines there take all the bending | (55, 0, 113); (50, 0, 111); (-9, -6, 113) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>1 notes</summary>

- 9 other sharp inside corners (59 mm total)

</details>

### leg_pod_cap_left: CHECK

`03_qroot_custom/curvy_leg_pod/leg_pod_cap_left.step` · print size 58.9 x 106.5 x 8.2 mm · 12.2 cm3 (15 g solid PLA) · rotation [-90, 0, 0] · walls median 2.47 mm, 1st pct 1.5 mm
Holes: 1x known d5.20, 1x known d5.90

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 3704 mm2 overhang past 45 deg, 1194 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | break | no wall under 1.2 mm; 924 mm2 under 1.8 mm (under 4 lines, thinnest 1.25 mm) | 1.25 mm at (-36, 125, -16); 1.25 mm at (-35, 125, -25); 1.42 mm at (-26, 123, -85) | fine for a cover; thicken anything that takes a screw or a fall |

<details><summary>2 notes</summary>

- d5.20 hole is the snap pin seat (manifest): not a screw; d5.2 hole + blind d5.9 catch pocket (roof y 126.6) for the pod's slotted d5.0 pin (barb d5.5); cap is pressed on along the pin axis, nothing to drive (source_fix_leg_pods.py) ((-35, 123, -20))
- d5.90 hole is the snap pin seat (manifest): not a screw; d5.2 hole + blind d5.9 catch pocket (roof y 126.6) for the pod's slotted d5.0 pin (barb d5.5); cap is pressed on along the pin axis, nothing to drive (source_fix_leg_pods.py) ((-35, 126, -20))

</details>

### leg_pod_cap_right: CHECK

`03_qroot_custom/curvy_leg_pod/leg_pod_cap_right.step` · print size 58.9 x 106.5 x 8.2 mm · 12.2 cm3 (15 g solid PLA) · rotation [90, 0, 0] · walls median 2.47 mm, 1st pct 1.6 mm
Holes: 1x known d5.20, 1x known d5.90

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 3704 mm2 overhang past 45 deg, 1194 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | break | no wall under 1.2 mm; 745 mm2 under 1.8 mm (under 4 lines, thinnest 1.25 mm) | 1.25 mm at (-33, -125, -24); 1.47 mm at (-31, -123, -85); 1.54 mm at (-41, -123, -80) | fine for a cover; thicken anything that takes a screw or a fall |

<details><summary>2 notes</summary>

- d5.20 hole is the snap pin seat (manifest): not a screw; d5.2 hole + blind d5.9 catch pocket (roof y -126.6) for the pod's slotted d5.0 pin (barb d5.5); cap is pressed on along the pin axis, nothing to drive (source_fix_leg_pods.py) ((-35, -123, -20))
- d5.90 hole is the snap pin seat (manifest): not a screw; d5.2 hole + blind d5.9 catch pocket (roof y -126.6) for the pod's slotted d5.0 pin (barb d5.5); cap is pressed on along the pin axis, nothing to drive (source_fix_leg_pods.py) ((-35, -126, -20))

</details>

### leg_pod_left: CHECK

`03_qroot_custom/curvy_leg_pod/leg_pod_left.step` · print size 104.0 x 146.1 x 41.9 mm · 42.4 cm3 (53 g solid PLA) · rotation [-90, 0, 0] · walls median 2.47 mm, 1st pct 1.3 mm
Holes: 2x M3 clearance d3.50, 2x known d6.50, 1x known d9.00

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 5277 mm2 overhang past 45 deg, 4879 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | break | no wall under 1.2 mm; 2571 mm2 under 1.8 mm (under 4 lines, thinnest 1.30 mm) | 1.30 mm at (-19, 121, 16); 1.30 mm at (-3, 121, -32); 1.30 mm at (-56, 121, -44) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | print | only 0.1 cm2 on the bed for a 42 mm tall part: may tip or lift |  | brim, or a flatter orientation |
| WARN | print | 2 tiny first-layer islands (0.07, 0.07 cm2) can lift |  | brim, or join them to the main footprint |
| WARN | break | 4 sharp inside corners at the foot of standing walls/tabs (25 mm total): the layer lines there take all the bending | (-24, 119, -92); (-36, 119, -92); (-66, 114, -55) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>4 notes</summary>

- 2 other sharp inside corners (10 mm total)
- d9.00 hole is the cap snap pin + spigot pocket (manifest): slotted d5.0 pin with d5.5 barb in a d9 pocket for the cap's d8.4 spigot; fit-tested, unchanged ((-35, 122, -20))
- d6.50 hole is the M3 head counterbore (manifest): d6.5 counterbore (floor y 115.1) over the d3.5 M3 mounting hole, not an M5 insert ((-27, 119, -20))
- d6.50 hole is the M3 head counterbore (manifest): d6.5 counterbore (floor y 115.1) over the d3.5 M3 mounting hole, not an M5 insert ((-43, 119, -20))

</details>

### leg_pod_right: CHECK

`03_qroot_custom/curvy_leg_pod/leg_pod_right.step` · print size 104.0 x 146.1 x 41.9 mm · 42.4 cm3 (53 g solid PLA) · rotation [90, 0, 0] · walls median 2.47 mm, 1st pct 1.3 mm
Holes: 2x M3 clearance d3.50, 2x known d6.50, 1x known d9.00

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 5277 mm2 overhang past 45 deg, 4879 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | break | no wall under 1.2 mm; 2447 mm2 under 1.8 mm (under 4 lines, thinnest 1.30 mm) | 1.30 mm at (-45, -121, 13); 1.30 mm at (-2, -121, -27); 1.30 mm at (-58, -121, -20) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | print | only 0.1 cm2 on the bed for a 42 mm tall part: may tip or lift |  | brim, or a flatter orientation |
| WARN | print | 2 tiny first-layer islands (0.07, 0.07 cm2) can lift |  | brim, or join them to the main footprint |
| WARN | break | 4 sharp inside corners at the foot of standing walls/tabs (25 mm total): the layer lines there take all the bending | (-24, -119, -92); (-36, -119, -92); (-66, -114, -55) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>4 notes</summary>

- 2 other sharp inside corners (10 mm total)
- d9.00 hole is the cap snap pin + spigot pocket (manifest): slotted d5.0 pin with d5.5 barb in a d9 pocket for the cap's d8.4 spigot; fit-tested, unchanged ((-35, -122, -20))
- d6.50 hole is the M3 head counterbore (manifest): d6.5 counterbore (floor y -115.1) over the d3.5 M3 mounting hole, not an M5 insert ((-27, -119, -20))
- d6.50 hole is the M3 head counterbore (manifest): d6.5 counterbore (floor y -115.1) over the d3.5 M3 mounting hole, not an M5 insert ((-43, -119, -20))

</details>

### rb3_bracket: CHECK

`03_qroot_custom/curvy_trunk/rb3_bracket.step` · print size 51.3 x 104.0 x 13.6 mm · 16.1 cm3 (20 g solid PLA) · rotation [0.0, -0.0, -0.0] · walls median 2.1 mm, 1st pct 1.2 mm
Holes: 4x M2.5 clearance d3.00

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 0 mm2 overhang past 45 deg, 272 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | break | no wall under 1.2 mm; 325 mm2 under 1.8 mm (under 4 lines, thinnest 1.20 mm) | 1.20 mm at (-95, -23, 57); 1.20 mm at (-81, -24, 57) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | break | 10 sharp inside corners at the foot of standing walls/tabs (220 mm total): the layer lines there take all the bending | (-113, 0, 47); (-109, 0, 47); (-88, 25, 47) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>1 notes</summary>

- 6 other sharp inside corners (240 mm total)

</details>

### roll_motor_bottom_6002z: CHECK

`05_bearing_6002z/roll_motor_bottom_6002z.step` · print size 33.4 x 30.7 x 32.0 mm · 7.9 cm3 (10 g solid PLA) · rotation [0.0, 90.0, 0.0] · walls median 2.9 mm, 1st pct 1.5 mm

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | break | no wall under 1.2 mm; 119 mm2 under 1.8 mm (under 4 lines, thinnest 1.50 mm) | 1.50 mm at (-16, 23, -56); 1.50 mm at (-18, 47, -54) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | break | cross-section narrows to 35 mm2 at print height 30.3 mm (median 213 mm2): every layer line there carries everything above it | print z 30.3 | thicken the neck or reorient so the load runs along the layers |
| WARN | print | only 2.0 cm2 on the bed for a 32 mm tall part: may tip or lift |  | brim, or a flatter orientation |

<details><summary>4 notes</summary>

- small overhang 83 mm2 / ceiling 64 mm2 (short bridges are fine)
- 4 other sharp inside corners (70 mm total)
- print copy Design/1_body_stock/2x_roll_motor_bottom_6002z.stl is 33 mm tall as saved, 32 mm in the manifest's print orientation: lay it the manifest's way in the slicer
- print copy 05_bearing_6002z/bambu_hip_6002z/2x_roll_motor_bottom_6002z.stl is 33 mm tall as saved, 32 mm in the manifest's print orientation: lay it the manifest's way in the slicer

</details>

### speaker_dock_test_slider: CHECK

`03_qroot_custom/d455_head/speaker_dock_test_slider.step` · print size 30.0 x 22.0 x 13.7 mm · 6.7 cm3 (8 g solid PLA) · rotation [180.0, 0.0, 0.0] · walls median 5.75 mm, 1st pct 3.75 mm

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | break | 2 sharp inside corners at the foot of standing walls/tabs (60 mm total): the layer lines there take all the bending | (25, -61, 188); (25, -71, 188) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>1 notes</summary>

- 2 other sharp inside corners (60 mm total)

</details>

### trunk_back_plate: CHECK

`03_qroot_custom/curvy_trunk/trunk_back_plate.step` · print size 27.8 x 115.0 x 132.8 mm · 60.4 cm3 (75 g solid PLA) · rotation [180.0, -0.0, 0.0] · walls median 2.63 mm, 1st pct 2.0 mm

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 1099 mm2 overhang past 45 deg, 173 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |

<details><summary>1 notes</summary>

- 4 other sharp inside corners (360 mm total)

</details>

### trunk_bottom_6002z: FIX FIRST

`05_bearing_6002z/trunk_bottom_6002z.step` · print size 54.4 x 108.0 x 73.7 mm · 81.5 cm3 (101 g solid PLA) · rotation [-0.0, -0.0, 0.0] · walls median 25.26 mm, 1st pct 1.5 mm
Holes: 2x 6002Z bearing d32.20

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 131 mm2 overhang past 45 deg, 567 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | print | about 41 mm2 of knife edge tapers below 1.2 mm (down to 1.19 mm): prints ragged, curls and chips | 1.19 mm at (9, -12, -78) | blunt the edge to >= 0.8 mm flat or round it off |
| FAIL | break | about 27 mm2 of wall is under 1.2 mm (thinnest ~1.03 mm) | 1.03 mm at (10, 12, -73); 1.29 mm at (-11, -11, -73); 1.50 mm at (-1, -21, -87) | thicken to >= 1.8 mm (4 lines) where it carries load |
| WARN | break | 5 sharp inside corners at the foot of standing walls/tabs (116 mm total): the layer lines there take all the bending | (0, 13, -79); (0, -13, -79); (3, 0, -20) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>3 notes</summary>

- 5 other sharp inside corners (54 mm total)
- 6002Z seat d32.20 vs OD 32.0 (+0.20): snug slip fit ((0, 35, -86) axis (0.00, 0.00, 1.00))
- 6002Z seat d32.20 vs OD 32.0 (+0.20): snug slip fit ((0, -35, -86) axis (0.00, 0.00, 1.00))

</details>

### trunk_lower: FIX FIRST

`03_qroot_custom/curvy_trunk/trunk_lower.step` · print size 219.3 x 115.6 x 86.5 mm · 132.8 cm3 (165 g solid PLA) · rotation [0, 0, 0] · walls median 2.5 mm, 1st pct 1.54 mm
Holes: 4x M3 clearance d3.20, 6x M3 insert d4.00, 4x counterbore d6.50, 127x pattern d1.60

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 4161 mm2 overhang past 45 deg, 877 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | break | no wall under 1.2 mm; 6196 mm2 under 1.8 mm (under 4 lines, thinnest 1.36 mm) | 1.36 mm at (51, -44, -14); 1.39 mm at (50, 40, -14); 1.47 mm at (50, -46, -3) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | break | 12 sharp inside corners at the foot of standing walls/tabs (254 mm total): the layer lines there take all the bending | (-132, 23, -25); (-133, 25, -25); (-132, 31, -25) | add a >= 1 mm fillet or a 45 deg gusset at the root |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (-56, -53, 54) axis (-0.00, 1.00, -0.00) | turn the hole vertical in print orientation, or use a captive nut |
| FAIL | insert | M3 insert hole d4.00 is 3.2 mm deep; a 3.0 mm M3 insert needs 4.0 mm (length + 1) | (-56, -53, 54) axis (-0.00, 1.00, -0.00) | deepen the hole or use a shorter insert |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (-56, 53, 54) axis (-0.00, 1.00, -0.00) | turn the hole vertical in print orientation, or use a captive nut |
| FAIL | insert | M3 insert hole d4.00 is 3.2 mm deep; a 3.0 mm M3 insert needs 4.0 mm (length + 1) | (-56, 53, 54) axis (-0.00, 1.00, -0.00) | deepen the hole or use a shorter insert |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (-126, -53, 54) axis (-0.00, 1.00, -0.00) | turn the hole vertical in print orientation, or use a captive nut |
| FAIL | insert | M3 insert hole d4.00 is 3.2 mm deep; a 3.0 mm M3 insert needs 4.0 mm (length + 1) | (-126, -53, 54) axis (-0.00, 1.00, -0.00) | deepen the hole or use a shorter insert |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (-126, 53, 54) axis (-0.00, 1.00, -0.00) | turn the hole vertical in print orientation, or use a captive nut |
| FAIL | insert | M3 insert hole d4.00 is 3.2 mm deep; a 3.0 mm M3 insert needs 4.0 mm (length + 1) | (-126, 53, 54) axis (-0.00, 1.00, -0.00) | deepen the hole or use a shorter insert |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (24, -53, 54) axis (0.00, 1.00, 0.00) | turn the hole vertical in print orientation, or use a captive nut |
| FAIL | insert | M3 insert hole d4.00 is 3.2 mm deep; a 3.0 mm M3 insert needs 4.0 mm (length + 1) | (24, -53, 54) axis (0.00, 1.00, 0.00) | deepen the hole or use a shorter insert |
| WARN | insert | M3 insert hole d4.00 lies on its side when printed: the insert presses across layer lines and pulls out more easily | (24, 53, 54) axis (0.00, 1.00, 0.00) | turn the hole vertical in print orientation, or use a captive nut |
| FAIL | insert | M3 insert hole d4.00 is 3.2 mm deep; a 3.0 mm M3 insert needs 4.0 mm (length + 1) | (24, 53, 54) axis (0.00, 1.00, 0.00) | deepen the hole or use a shorter insert |

<details><summary>6 notes</summary>

- 67 other sharp inside corners (1243 mm total)
- 127 identical d1.60 holes: a vent / grill / dot pattern, not checked as fasteners
- counterbore d6.50 x 0.8 mm over a d3.20 hole (screw head seat) ((-9, -10, -27))
- counterbore d6.50 x 0.8 mm over a d3.20 hole (screw head seat) ((-29, -10, -27))
- counterbore d6.50 x 0.8 mm over a d3.20 hole (screw head seat) ((-9, 10, -27))
- counterbore d6.50 x 0.8 mm over a d3.20 hole (screw head seat) ((-29, 10, -27))

</details>

### trunk_upper: CHECK

`03_qroot_custom/curvy_trunk/trunk_upper.step` · print size 202.2 x 115.6 x 60.2 mm · 99.9 cm3 (124 g solid PLA) · rotation [180.0, -0.07, -180.0] · walls median 2.5 mm, 1st pct 1.54 mm
Holes: 6x M3 clearance d3.40, 6x counterbore d6.00, 1x known d6.30, 131x pattern d1.60

| Sev | Type | Issue | Where | Fix |
|---|---|---|---|---|
| WARN | print | 8081 mm2 overhang past 45 deg, 1107 mm2 flat ceiling: needs supports in this orientation |  | chamfer undersides to 45 deg, change orientation, or plan supports |
| WARN | break | no wall under 1.2 mm; 3593 mm2 under 1.8 mm (under 4 lines, thinnest 1.42 mm) | 1.42 mm at (52, 37, 95); 1.44 mm at (50, -14, 51); 1.45 mm at (52, 42, 88) | fine for a cover; thicken anything that takes a screw or a fall |
| WARN | break | 2 sharp inside corners at the foot of standing walls/tabs (36 mm total): the layer lines there take all the bending | (-90, -55, 70); (-75, -52, 70) | add a >= 1 mm fillet or a 45 deg gusset at the root |

<details><summary>9 notes</summary>

- 23 other sharp inside corners (220 mm total)
- 131 identical d1.60 holes: a vent / grill / dot pattern, not checked as fasteners
- counterbore d6.00 x 0.5 mm over a d3.40 hole (screw head seat) ((24, -57, 54))
- counterbore d6.00 x 0.5 mm over a d3.40 hole (screw head seat) ((24, 57, 54))
- counterbore d6.00 x 0.5 mm over a d3.40 hole (screw head seat) ((-56, -57, 54))
- counterbore d6.00 x 0.5 mm over a d3.40 hole (screw head seat) ((-56, 57, 54))
- counterbore d6.00 x 0.5 mm over a d3.40 hole (screw head seat) ((-126, -57, 54))
- counterbore d6.00 x 0.5 mm over a d3.40 hole (screw head seat) ((-126, 57, 54))
- d6.30 hole is the microphone seat (manifest): 6 mm electret capsule, push fit; not an insert ((47, 24, 70))

</details>

## Visual review (2026-12-02)

Sonnet reviewers covered the parts about to be printed and the three assembly groups. Printed parts are fixed geometry: their items are test-fit checks, not redesigns. Tags: CONFIRMED = measured or probed; PLAUSIBLE = reasoned or hand calculation.

### curvy_trunk
- **battery2_cradle slide-in FAIL: accepted.** Only the two snap hooks ride ~1 mm over the front tabs at z 48 for the last 11 mm, then click under. The hook arm flexes ~0.09 % (PLA allows 1–1.5 %); it releases by pushing the arm top in. CONFIRMED (probe) / PLAUSIBLE (strain).
- **Battery 2 can lift out of the open-topped cradle in a tumble.** There are 17–19 mm of air between the pack top (z 89) and trunk_upper's roof (z 104–108.7). The 4 crush ribs are the only hold. Fit a 17–18 mm foam block on the pack top, or add a strap. CONFIRMED (probe).
- **Crush ribs: 0.25 mm per side is stiff in PLA.** Insertion may take tens of newtons, and a swollen pack won't go in. Optional: drop to ~0.1 mm per side. PLAUSIBLE.
- **Cradle arm root:** the arm lands on the 45° base chamfer, so the neck is arm + 2 mm gusset. It's fine for the loads; optionally widen the gusset to 3 mm. PLAUSIBLE.
- **Retention relies on later parts:**
  - fan_holder backs out 2.5 mm before battery 1.
  - rb3_bracket backs out 0.2 mm, against battery 1 at x −116.
  - custom_board_tunnel backs out 2.5 mm before the plate.
  - The back plate is held down by one click per side; test the pull-off force.

  CONFIRMED (bbox) / PLAUSIBLE.
- **rb3_bracket clears battery 1 by only 0.2 mm.** Dry-fit item. CONFIRMED.
- **Battery 1 lateral:** 5–7 mm of air to the outboard wall; it tilts in a side fall. Optional foam shim. CONFIRMED.
- **Battery 2 extension leads:** the run is about 190 mm, so make them 200–220 mm, not 180. Lay them over the servos (y 28–36, z 88–98) inboard of the seam tabs before trunk_upper closes. PLAUSIBLE.
- **Battery 2 swap needs trunk_upper off,** and the tunnel and board come with it. Charge in place. PLAUSIBLE.
- **Corrected order:** cradle + battery 2 into trunk_lower's nose on the bench, then trunk_lower up onto the skeleton (4× M3 from below), then trunk_upper (6× M3×5 max), then from the back: fan_holder, rb3_bracket, tunnel, battery 1, back plate.

### d455_head
- **The crown-insert "no screw path" warnings are not a defect.** The 4 crown inserts take the stock head_roll_mount: 4× M3×6–8 driven from below **before** head_base_d455 goes on. Never M3×10. CONFIRMED (ray through the roll mount).
- **The neck shaft lines up with the head's 6002Z seat:**
  - Axis: y 0 / z 193.9, against the seat's y 0.1 / z 193.9.
  - Overlap: 0 mm³.
  - Gaps: 1.0 mm minimum to the shell, 2.9 mm to the base opening.

  CONFIRMED.
- **Axial retention of the head on the shaft:** 1.3 mm of float between the shaft shoulder and the inner ring. Confirm the roll-servo coupling locks it in x; otherwise add a washer or C-clip. PLAUSIBLE.
- **Horns:** they're held up by a 0.4 mm detent, and their down stop is positive. The measured 0.12 mm minimum gap to the shell is probably the detent bump. Print one horn and test the slide on the printed shell first. PLAUSIBLE.
- **Sideways inserts (12):** pull-out runs along the layers, which is the strong direction. Pocket tops bridge, so ream them with a 4.0 mm drill and test one insert first. PLAUSIBLE.

### head_horn (part)
- **The tip prints as a single extrusion line.** The section goes 22 → 9 → 2.3 mm² over z 70–76, so it will print ragged and snap. Blunt it to a ≥ 3 mm flat or a ≥ r1.5 round at about z 74–75, and fillet the 4 blade-root corners at 1.5–2 mm. Both changes touch only the horn, not the printed shell. CONFIRMED (slices).
- **Print it upright as saved.** The dovetail is drawn by perimeters, so the slide fit is good. Use brim **ears** on the shoe only; a full brim fills the dovetail mouth. Optionally turn it 90° about Z so the thin axis runs across the bed's y motion. Use 4+ walls, 215–220 °C, and slow down the tip layers. PLAUSIBLE.

### head_yaw_to_roll_6002z (part)
- **The FAIL is stock geometry: accepted.** Every point away from the shaft lies on the stock STL surface, and only the shaft differs. CONFIRMED.
- **The shaft is strong enough.** Layers run along the shaft, and stresses are about 1–10 MPa against ≥ 25 MPa. PLAUSIBLE.
- **The fit is the risk:** 0.1 mm per side. The underside is supported, so it comes out rough; sand it and never press the bearing on. Use 0.12–0.16 mm layers and supports with a 0.2 mm Z-gap. Don't add a fillet over 0.3–0.5 mm at the root (it would stop the inner ring from seating). PLAUSIBLE.

### curvy_leg_pod
- **Print orientation:** outer face down (your copies) puts supports on the whole visible cap dome. The pod plate then floats 3–6 mm off the bed on its pin tip, with supports scarring the flanks and the cap's seat face. **Flipping both 180° about X** (open face on the bed, manifest [90,0,0]) hides all supports inside, gives 6.6 / 11 cm² of bed contact, and prints the pin tip-up like the fit-test pod. The cost is ~3× the support in the pod's hidden cavity. CONFIRMED (sections, slope bands).
- **Snap pin:** 0.15 mm radial catch, and the slot halves strain about 5 %. It passed the fit test, but treat it as snap-once-or-twice and print spare caps. PLAUSIBLE.
- **Cap location:** the cap is held against twisting about the pin only by friction on the land. Optionally add an anti-rotation peg. PLAUSIBLE.
- **Mounting:** the stock knee_to_ankle sheet's holes at (−43.1/−27.1, −20.4) are d3.2 through-holes, so the M3 needs a nut on the inboard face, or something else to grip. Use M3×10–12. CONFIRMED (hole) / open (grip).
- **Clearance to the stock roll_to_pitch bracket: FIXED.** A B-rep check with the MJCF hip-pitch axis showed the pod touching the bracket (0.0 mm) at neutral and grazing it from 0 to +70°. The stock cover kept 1.3–9.5 mm. The pod now has a 1 mm relief (generator fix 6): gap ≥ 1.00 mm over the full swing on both sides. CONFIRMED (distToShape over −30..+70°).
