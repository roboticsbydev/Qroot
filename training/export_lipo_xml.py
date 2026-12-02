"""Export the current provisional LiPo model as a portable MuJoCo XML bundle."""

import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np
import qroot_sim
import servo_model


def main():
    root = Path(__file__).resolve().parents[1]
    source = root / "upstream/Open_Duck_Playground/playground/open_duck_mini_v2/xmls"
    config = root / "cad/rb3_realsense/lipo"
    out = config / "mujoco_export"
    out.mkdir(parents=True, exist_ok=True)
    payloads = [servo_model.Payload(**p) for p in json.loads((config / "lipo_payloads.json").read_text())]
    xml = servo_model.apply((source / "open_duck_mini_v2_backlash.xml").read_text(), servo_model.STS3235)
    xml = servo_model.add_payloads(xml, payloads)
    xml = qroot_sim.add_visuals(xml, json.loads((config / "lipo_visuals.json").read_text()))
    robot = ET.fromstring(xml)
    scene = ET.parse(source / "scene_flat_terrain_backlash.xml").getroot()
    # Embed scene contents so the exported entry point needs no XML includes.
    for child in scene:
        if child.tag != "include":
            robot.append(child)
    robot.set("model", "jero_rb3_d455_lipo_provisional")
    assets = {}
    (out / "assets").mkdir(exist_ok=True)
    for mesh in robot.findall(".//asset/mesh"):
        name = mesh.get("file")
        src = source / "assets" / name
        dest = out / "assets" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        assets[name] = src.read_bytes()
    xml_text = ET.tostring(robot, encoding="unicode")
    expected = mujoco.MjModel.from_xml_string(xml_text, assets)
    ET.indent(robot)
    target = out / "jero_rb3_d455_lipo.xml"
    ET.ElementTree(robot).write(target, encoding="utf-8", xml_declaration=True)
    actual = mujoco.MjModel.from_xml_path(str(target))
    for name in (
        "body_mass",
        "body_ipos",
        "body_inertia",
        "body_iquat",
        "actuator_forcerange",
        "geom_size",
        "geom_pos",
    ):
        np.testing.assert_allclose(getattr(actual, name), getattr(expected, name), rtol=0, atol=1e-12)
    data = mujoco.MjData(actual)
    mujoco.mj_resetDataKeyframe(actual, data, 0)
    mujoco.mj_forward(actual, data)
    assert np.isfinite(data.qacc).all()
    result = {
        "xml": target.name,
        "mass_kg": float(actual.body_mass.sum()),
        "actuators": actual.nu,
        "mesh_files": len(assets),
        "validation": "Compiled from disk; inertial, actuator and geometry arrays match in-memory export; home pose forward dynamics finite.",
        "status": "Snapshot of current provisional model, not corrected or manufacturing-ready CAD.",
        "controller_max_motor_velocity_rad_s": servo_model.max_motor_velocity(servo_model.STS3235),
        "limitations": [
            "Pi mass placement remains incorrect; requested head-to-trunk relocation is pending.",
            "RB3 visual thickness is 29 mm; payload inertia box thickness is 47 mm.",
            "Servo torque limit remains optimistic at approximately 4.97 Nm.",
            "Battery packaging conflicts and new mount mass remain unresolved.",
            "Walking policy, keyboard pushes and controller speed limiting are Python behavior, not included in XML.",
        ],
    }
    (out / "export_info.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
