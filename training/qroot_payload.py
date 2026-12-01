#!/usr/bin/env python3
"""Build the payload file that turns the stock Open Duck Mini v2 model into Qroot (RB3 Gen 2 build).

    python training/qroot_payload.py                # writes training/payloads/qroot_v2.json, prints the summary
    python training/qroot_payload.py --check        # also prints total mass / trunk and head CoM after the change

Every row is a signed mass change at an absolute position in the TRUNK FRAME, mm, zero pose
(x forward, y left, z up; the CAD assembly frame of cad_parts/03_qroot_custom/curvy_trunk and d455_head).
Upstream STLs (cad_parts/01_printed_parts_upstream) sit at trunk frame = (x - 19, y, z + 64.8).
The script converts each row to servo_model.Payload (offset from the body's CoM *before* any payload,
as jero_sim.py expects) by loading the patched model, so the numbers stay right if the profile changes.

Mass sources: "scale" = user's kitchen scale; "est" = CAD volume, 2 perimeters (0.84 mm) + 15 % infill,
PLA 1.24 g/cm3 (the slicer method the upstream MJCF masses were made with). Replace "est" rows with scale
weights of the printed parts whenever you have them; this table is the single source of truth for retraining.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "payloads" / "qroot_v2.json"

T, H = "trunk_assembly", "head_assembly"
_UPSTREAM: dict = {}

# (body, grams, (x, y, z) mm trunk frame or None = at the body CoM, (sx, sy, sz) box mm, source, note)
ROWS = [
    # --- stock parts that are gone ------------------------------------------------------------------
    (T, -100.0, (-129.6, 0.0, 32.5), (20, 41, 76), "prior study", "stock 2S battery pack"),
    (T, -10.0, (-85.0, 0.0, 60.0), (65, 30, 5), "prior study", "Raspberry Pi Zero 2 W"),
    (T, -60.0, None, (70, 40, 20), "profile", "cancel the sts3235 extra_trunk_kg placeholder (batteries are below)"),
    (T, -56.9, (41.0, 0.0, 36.3), (10, 110, 143), "est", "body_front (replaced by the curvy trunk)"),
    (T, -62.0, (-134.0, 0.0, 45.3), (40, 110, 125), "est", "body_back"),
    (T, -79.8, (-39.0, 0.0, 7.9), (150, 110, 86), "est", "body_middle_bottom"),
    (T, -61.9, (-39.0, 0.0, 79.4), (150, 110, 57), "est", "body_middle_top"),
    (T, -13.5, (-117.8, 0.0, 32.8), (8, 51, 86), "est", "battery_pack_lid"),
    (H, -162.8, (1.1, 0.0, 204.2), (200, 197, 59), "est", "stock head shell"),
    (H, -56.4, (1.0, 0.0, 176.0), (194, 192, 3), "est", "stock head_bot_sheet"),
    (H, -13.5, (100.0, 0.0, 204.2), (20, 90, 20), "est", "stock eyes + bulb (7.9 g) and flash parts (5.6 g)"),
    (H, -9.6, (23.0, -58.0, 201.0), (30, 30, 30), "est", "stock speaker stand + interface"),
    (H, -12.0, (-82.8, 63.4, 195.4), (25, 25, 30), "est", "left antenna holder + SG90 + rod (if the MJCF has them)"),
    (H, -12.0, (-82.8, -63.4, 195.4), (25, 25, 30), "est", "right antenna holder + SG90 + rod"),
    # --- new printed parts --------------------------------------------------------------------------
    (T, 125.0, (-57.5, 0.0, 15.8), (219, 116, 87), "est", "trunk_lower  (printed: weigh it)"),
    (T, 94.3, (-48.9, 0.0, 81.1), (202, 116, 60), "est", "trunk_upper  (printed: weigh it)"),
    (T, 51.8, (-155.1, 0.0, 44.6), (28, 115, 133), "est", "trunk_back_plate  (printed: weigh it)"),
    (T, 16.1, (-90.2, 0.0, 51.9), (51, 104, 14), "est", "rb3_bracket  (printed: weigh it)"),
    (T, 11.8, (-82.8, 0.0, -7.8), (61, 105, 14), "est", "fan_holder  (printed: weigh it)"),
    (T, 28.8, (-100.2, -24.0, 81.3), (77, 57, 46), "est", "custom_board_tunnel; stand-in for the custom-board plate"),
    (T, 30.3, (32.4, -20.0, 23.5), (33, 105, 97), "est", "battery2_cradle"),
    (H, 155.8, (9.8, 0.0, 206.0), (217, 205, 57), "est", "head_d455 shell  (printed: weigh it)"),
    (H, 114.7, (9.8, 0.0, 203.1), (217, 197, 57), "est", "head_base_d455  (printed: weigh it)"),
    (H, 4.8, (61.0, 106.7, 217.6), (24, 16, 77), "est", "head_horn_left"),
    (H, 4.8, (61.0, -106.7, 217.6), (24, 16, 77), "est", "head_horn_right"),
    # --- electronics and batteries ------------------------------------------------------------------
    (T, 135.0, (-83.35, 0.0, 18.0), (64, 104, 31), "scale", "RB3 Gen 2 board stack"),
    (T, 42.0, (-98.9, -18.5, 76.8), (74, 42, 34), "scale", "custom board with Pico (moves to the plate)"),
    (T, 32.0, (-82.8, 0.0, -4.9), (60, 60, 15), "scale", "60 mm fan"),
    (T, 178.0, (-132.5, 37.5, 32.2), (33, 25, 108), "scale", "battery 1, 3S 108x33x25, back-left (servos)"),
    (T, 178.0, (34.0, -23.0, 34.0), (25, 33, 108), "scale", "battery 2, same pack, front-right (RB3 12 V)"),
    (T, 100.0, (-99.0, 15.0, 77.0), (60, 25, 30), "scale (approx)", "two step-down converters, on the custom-board plate"),
    (H, 116.0, (103.1, 0.0, 204.2), (26, 124, 29), "scale", "RealSense D455"),
    (H, 14.0, (25.0, -71.0, 195.0), (30, 20, 30), "scale", "speaker on the dock rail"),
    # --- 6002Z bearings (31 g each, measured) replacing the stock 20x32x7 (~19 g) --------------------
    (T, 12.0, (-19.0, 35.0, -18.0), (32, 32, 9), "scale - est", "left hip 6002Z minus stock bearing"),
    (T, 12.0, (-19.0, -35.0, -18.0), (32, 32, 9), "scale - est", "right hip 6002Z minus stock bearing"),
    (H, 12.0, (-44.5, 0.1, 193.9), (9, 32, 32), "scale - est", "neck 6002Z minus stock bearing"),
    # --- leg pods: replace the stock leg covers left/right_cache (49.2 g est each) -------------------
    # The pods screw (2x M3) to the knee_to_ankle sheet on the hip-pitch output horn, so they move with
    # knee_and_ankle_assembly (right: _3). Pod 40.7 g + cap 11.8 g (fixed 2026-12-02, source_fix_leg_pods.py).
    ("knee_and_ankle_assembly", -49.2, (-21.5, 103.0, -28.9), (40, 30, 90), "est", "stock left_cache"),
    ("knee_and_ankle_assembly_3", -49.2, (-21.5, -103.0, -28.9), (40, 30, 90), "est", "stock right_cache"),
    ("knee_and_ankle_assembly", 52.5, (-30.2, 113.1, -16.9), (104, 42, 146), "est", "leg_pod_left + cap"),
    ("knee_and_ankle_assembly_3", 52.5, (-30.2, -113.1, -16.9), (104, 42, 146), "est", "leg_pod_right + cap"),
]


def load_model(payloads=()):
    """The patched (sts3235) model; returns (MjModel, MjData, {body: CoM mm in trunk frame})."""
    sys.path.insert(0, str(HERE))
    import jero_sim
    import servo_model

    sys.path.insert(0, str(jero_sim.PG))
    from playground.open_duck_mini_v2 import base

    # install() wraps base.get_assets; restore the upstream one so a second call doesn't patch twice
    base.get_assets = _UPSTREAM.setdefault("get_assets", base.get_assets)
    jero_sim.install(servo_model.STS3235, payloads=payloads)  # cds into upstream/Open_Duck_Playground
    import mujoco

    m = mujoco.MjModel.from_xml_path(jero_sim.SCENE, base.get_assets())
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    t = m.body(T).id
    rot, org = d.xmat[t].reshape(3, 3), d.xpos[t]
    com = {m.body(i).name: rot.T @ (d.xipos[i] - org) * 1000 for i in range(m.nbody)}
    com["<robot>"] = rot.T @ (d.subtree_com[0] - org) * 1000
    return m, d, com


def build(com):
    rows = []
    for body, g, at, size, _src, _note in ROWS:
        c = com[body]
        off = [0.0, 0.0, 0.0] if at is None else [(at[i] - c[i]) / 1000 for i in range(3)]
        rows.append({"body": body, "kg": round(g / 1000, 5), "offset": [round(v, 5) for v in off],
                     "size": [s / 1000 for s in size]})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="reload with the payload and print mass / CoM")
    ap.add_argument("-o", "--out", type=Path, default=OUT)
    a = ap.parse_args()
    out = a.out.resolve()
    m, _d, com = load_model()
    rows = build(com)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, indent=1) + "\n")
    for body in (T, H):
        print(f"{body}: net {sum(g for b, g, *_ in ROWS if b == body):+.1f} g over the sts3235 model")
    print(f"wrote {out} ({len(rows)} rows)")
    if a.check:
        import numpy as np
        import servo_model

        m2, _d2, com2 = load_model([servo_model.Payload(**r) for r in rows])
        print(f"total mass {float(m.body_subtreemass[0]):.3f} -> {float(m2.body_subtreemass[0]):.3f} kg")
        for b in (T, H):
            print(f"{b}: {m.body_mass[m.body(b).id]:.3f} -> {m2.body_mass[m2.body(b).id]:.3f} kg, "
                  f"CoM {np.round(com[b], 1)} -> {np.round(com2[b], 1)} mm")
        print(f"whole-robot CoM (trunk frame, mm): {np.round(com['<robot>'], 1)} -> {np.round(com2['<robot>'], 1)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
