"""Battery A/B mass bookkeeping and viewer overlays must not alter contact dynamics."""

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace

import mujoco
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training"))
import battery_compare
from qroot_sim import add_visuals, apply_gate_push


def test_visual_overlay_does_not_change_mass_or_contacts():
    xml = '<mujoco><worldbody><body name="trunk_assembly"><freejoint/><inertial mass="2" pos="0 0 0" diaginertia="0.1 0.1 0.1"/></body></worldbody></mujoco>'
    spec = {
        "boxes": [
            {
                "name": "battery",
                "body": "trunk_assembly",
                "pos": [0, 0, 0],
                "size": [0.025, 0.03, 0.11],
                "rgba": [0, 1, 0, 1],
            }
        ]
    }
    before = mujoco.MjModel.from_xml_string(xml)
    after = mujoco.MjModel.from_xml_string(add_visuals(xml, spec))
    np.testing.assert_allclose(before.body_mass, after.body_mass)
    np.testing.assert_allclose(before.body_inertia, after.body_inertia)
    assert after.geom_contype[0] == after.geom_conaffinity[0] == 0


def test_kick_matches_existing_gate_and_preserves_other_velocities():
    data = SimpleNamespace(qvel=np.arange(8, dtype=float))
    apply_gate_push(data, 1, 0.3, np.pi / 2)
    np.testing.assert_allclose(data.qvel[1:3], [0, 0.3], atol=1e-12)
    np.testing.assert_array_equal(data.qvel[[0, 3, 4, 5, 6, 7]], [0, 3, 4, 5, 6, 7])


def test_battery_replacement_removes_original_and_synthetic_increment(tmp_path, monkeypatch):
    monkeypatch.setattr(battery_compare, "OUT", tmp_path)
    # Keep the reference source next to the temporary output, as in the repo layout.
    reference = json.loads(
        (battery_compare.ROOT / "cad/rb3_realsense/results/internal_rb3_combined_payloads.json").read_text()
    )
    results = tmp_path.parent / "results"
    results.mkdir(exist_ok=True)
    (results / "internal_rb3_combined_payloads.json").write_text(json.dumps(reference))
    (tmp_path / "battery_spec.json").write_text(
        json.dumps({"center_mm": [-130.5, 0, 47], "size_mm": [25, 30, 110], "status": "test fixture"})
    )
    report = battery_compare.build_cases(100, 140, 3)
    assert report["mass_difference_vs_previous_proposal_g"] == -20
    changes = json.loads((tmp_path / "lipo_payloads.json").read_text())
    assert sum(p["kg"] for p in changes) - sum(p["kg"] for p in reference) == pytest.approx(-0.02)
    # Positive and negative battery contributions use different finite dimensions.
    assert any(p["kg"] == -0.1 and p["size"] == [0.02, 0.041, 0.076] for p in changes)
    assert any(p["kg"] == 0.14 and p["size"] == [0.025, 0.03, 0.11] for p in changes)
    newxml = battery_compare.servo_model.add_payloads(
        battery_compare.servo_model.apply(
            (
                battery_compare.ROOT
                / "upstream/Open_Duck_Playground/playground/open_duck_mini_v2/xmls/open_duck_mini_v2_backlash.xml"
            ).read_text(),
            battery_compare.servo_model.STS3235,
        ),
        [battery_compare.servo_model.Payload(**p) for p in changes],
    )
    assert float(ET.fromstring(newxml).find(".//body[@name='trunk_assembly']/inertial").get("mass")) == pytest.approx(
        1.015026
    )


@pytest.mark.parametrize("mass", [0, -1, float("nan"), float("inf")])
def test_unknown_or_invalid_mass_is_not_assumed(mass):
    with pytest.raises(ValueError):
        battery_compare.build_cases(100, mass, 3)
