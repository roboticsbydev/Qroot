"""Configure measured battery masses, then run a visible and repeatable battery A/B test."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "cad/rb3_realsense/lipo"
sys.path.insert(0, str(ROOT / "training"))
import servo_model


def build_cases(original_g, lipo_g, cells, *, estimated=False):
    if not (0 < original_g < 1000 and 0 < lipo_g < 1000 and 1 <= cells <= 6):
        raise ValueError("Enter measured pack masses between 0 and 1000 g and a cell count from 1 to 6")
    OUT.mkdir(exist_ok=True)
    spec = json.loads((OUT / "battery_spec.json").read_text())
    reference = json.loads((OUT.parent / "results/internal_rb3_combined_payloads.json").read_text())
    xml = (
        ROOT / "upstream/Open_Duck_Playground/playground/open_duck_mini_v2/xmls/open_duck_mini_v2_backlash.xml"
    ).read_text()
    profiled = servo_model.apply(xml, servo_model.STS3235)
    com = servo_model._vec(ET.fromstring(profiled).find(".//body[@name='trunk_assembly']/inertial").get("pos"))
    # Reference = previous proposed setup (+60 g battery increment), not the bare baseline robot.
    proposed = [p for p in reference if not (p["body"] == "trunk_assembly" and abs(p["kg"]) == 0.06)]
    proposed.append({"body": "trunk_assembly", "kg": -0.06, "offset": [0, 0, 0], "size": [0.07, 0.04, 0.02]})
    for mass, center, size in [
        (-original_g / 1000, [-129.62, 0, 32.51], [20, 41, 76]),
        (lipo_g / 1000, spec["center_mm"], spec["size_mm"]),
    ]:
        proposed.append(
            {
                "body": "trunk_assembly",
                "kg": mass,
                "offset": [v / 1000 - c for v, c in zip(center, com)],
                "size": [v / 1000 for v in size],
            }
        )
    # Verify the signed replacement produces a physically valid modeled inertia.
    changed = ET.fromstring(servo_model.add_payloads(profiled, [servo_model.Payload(**p) for p in proposed]))
    for name, payloads, center, size, color in [
        ("reference", reference, [-129.62, 0, 32.51], [20, 41, 76], [0.95, 0.55, 0.1, 0.9]),
        ("lipo", proposed, spec["center_mm"], spec["size_mm"], [0.15, 0.8, 0.3, 0.9]),
    ]:
        (OUT / f"{name}_payloads.json").write_text(json.dumps(payloads, indent=2))
        visuals = {
            "transparent_trunk": True,
            "boxes": [
                {
                    "name": "comparison_battery",
                    "body": "trunk_assembly",
                    "pos": [v / 1000 for v in center],
                    "size": [v / 1000 for v in size],
                    "rgba": color,
                },
                {
                    "name": "comparison_rb3",
                    "body": "trunk_assembly",
                    "pos": [-0.082, 0, 0.036],
                    "size": [0.029, 0.066, 0.104],
                    "rgba": [0.1, 0.55, 0.9, 0.65],
                },
            ],
        }
        (OUT / f"{name}_visuals.json").write_text(json.dumps(visuals, indent=2))
    config = {
        "mass_basis": "estimated, not measured" if estimated else "user supplied",
        "original_2s_pack_g": original_g,
        "lipo_pack_g": lipo_g,
        "lipo_cells": cells,
        "mass_difference_vs_previous_proposal_g": lipo_g - original_g - 60,
        "total_model_mass_kg": sum(float(i.get("mass")) for i in changed.iter("inertial")),
        "trunk_inertial": changed.find(".//body[@name='trunk_assembly']/inertial").attrib,
        "geometry_warning": spec["status"],
        "mount_mass_delta_g": 0,
        "mount_mass_warning": "Revised battery bay/retention hardware mass is unknown and not included.",
        "electrical_warning": "Cell count is recorded only. The servo model still assumes STS3235 at 12 V; supply compatibility is not validated.",
    }
    if estimated:
        config["estimate_sources"] = [
            "https://hobbyking.com/en_us/turnigy-2200mah-3s-40c-lipo-pack.html",
            "https://hobbyking.com/en_us/zippy-compact-2200mah-3s-40c-lipo-pack.html",
        ]
        config["estimate_note"] = (
            "LiPo 200 g approximates comparable published 196/204 g packs; original 2S pack 100 g is an engineering assumption."
        )
    (OUT / "battery_config.json").write_text(json.dumps(config, indent=2))
    spec.update(mass_g=lipo_g, cell_count=cells, mass_basis=config["mass_basis"])
    (OUT / "battery_spec.json").write_text(json.dumps(spec, indent=2))
    return config


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--configure", action="store_true", help="prompt for measured pack masses and cell count")
    p.add_argument(
        "--use-estimates", action="store_true", help="use labelled estimates: original 2S 100 g, new 3S LiPo 200 g"
    )
    p.add_argument("--prepare-only", action="store_true", help="save configuration without starting simulation")
    p.add_argument("--original-g", type=float, help="original 2S pack represented by the base CAD, grams")
    p.add_argument("--lipo-g", type=float)
    p.add_argument("--cells", type=int)
    p.add_argument("--case", choices=["reference", "lipo"], default="lipo")
    p.add_argument("--manual", action="store_true", help="manual keys instead of automatic seeded pushes")
    p.add_argument("--headless", action="store_true")
    p.add_argument("--no-push", action="store_true")
    p.add_argument("--seed", type=int, default=2)
    p.add_argument("--push-mag", type=float, default=0.3)
    args = p.parse_args()
    if args.manual and (args.headless or args.no_push):
        p.error("--manual requires a viewer and cannot be combined with --no-push")
    supplied = (args.original_g, args.lipo_g, args.cells)
    if args.use_estimates:
        if args.configure or any(v is not None for v in supplied):
            p.error("--use-estimates cannot be combined with supplied weights or --configure")
        supplied = (100, 200, 3)
    if args.configure:
        supplied = (
            float(input("Original 2S pack represented by base CAD, grams: ")),
            float(input("New LiPo pack, grams: ")),
            int(input("LiPo cell count (e.g. 3 for 3S): ")),
        )
    if any(v is not None for v in supplied):
        if any(v is None for v in supplied):
            p.error("Supply --original-g, --lipo-g and --cells together")
        try:
            print(json.dumps(build_cases(*supplied, estimated=args.use_estimates), indent=2))
        except ValueError as e:
            p.error(str(e))
        if args.configure or args.prepare_only:
            return 0
    cfg = OUT / "battery_config.json"
    if not cfg.exists():
        p.error("Battery masses are unknown. Run with --configure first; dimensions alone do not set inertia.")
    print(cfg.read_text(), flush=True)
    if args.prepare_only:
        return 0
    command = [
        sys.executable,
        str(ROOT / "training/qroot_sim.py"),
        "--payload-file",
        str(OUT / f"{args.case}_payloads.json"),
        "--visuals-file",
        str(OUT / f"{args.case}_visuals.json"),
        "gate",
        "-o",
        str(ROOT / "upstream/Open_Duck_Mini/BEST_WALK_ONNX_2.onnx"),
        "--seed",
        str(args.seed),
        "--push-mag",
        str(args.push_mag),
    ]
    if not args.headless:
        command.append("--viewer")
    if args.manual:
        command.append("--manual-push")
    elif not args.no_push:
        command.append("--push")
    print("Orange = previous battery envelope; green = LiPo; blue = RB3. Overlays have no contact forces.", flush=True)
    logs = OUT / "logs"
    logs.mkdir(exist_ok=True)
    mode = "manual" if args.manual else "no_push" if args.no_push else "seeded"
    log = logs / f"{args.case}_{mode}_seed{args.seed}_{time.time_ns()}.log"
    print(f"Saving this run to {log}", flush=True)
    with log.open("w", encoding="utf-8") as handle:
        handle.write(cfg.read_text() + "\n" + json.dumps(command) + "\n")
        with subprocess.Popen(
            command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1
        ) as process:
            for line in process.stdout:
                print(line, end="", flush=True)
                handle.write(line)
            code = process.wait()
            handle.write(f"\nProcess exit code: {code}\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
