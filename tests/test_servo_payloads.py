"""Mass accounting tests independent of the walking policy."""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training"))
from servo_model import Payload, add_payload, add_payloads

XML = """<mujoco><worldbody><body name="trunk_assembly">
<inertial mass="2" pos="0 0 0" fullinertia="1 1 1 0 0 0"/>
<body name="head" quat="0.7071067811865476 0 0 0.7071067811865476">
<inertial mass="1" pos="0 0 0" fullinertia="0.1 0.1 0.1 0 0 0"/>
</body></body></worldbody></mujoco>"""


def inertial(xml, body):
    el = ET.fromstring(xml).find(f".//body[@name='{body}']/inertial")
    return float(el.get("mass")), np.fromstring(el.get("pos"), sep=" "), np.fromstring(el.get("fullinertia"), sep=" ")


def test_same_body_offsets_do_not_follow_changing_com():
    changes = [Payload("trunk_assembly", 1, (1, 0, 0)), Payload("trunk_assembly", 1, (-1, 0, 0))]
    a = inertial(add_payloads(XML, changes), "trunk_assembly")
    b = inertial(add_payloads(XML, changes[::-1]), "trunk_assembly")
    assert a[0] == 4
    np.testing.assert_allclose(a[1], 0, atol=1e-9)
    for x, y in zip(a, b):
        np.testing.assert_allclose(x, y, atol=1e-8)


def test_simultaneous_trunk_and_rotated_head():
    xml = add_payloads(XML, [Payload("trunk_assembly", 0.2), Payload("head", 0.1, (0.05, 0, 0))])
    assert inertial(xml, "trunk_assembly")[0] == 2.2
    mass, com, _ = inertial(xml, "head")
    assert mass == 1.1
    np.testing.assert_allclose(com, [0, -0.005 / 1.1, 0], atol=1e-9)


def test_relocation_preserves_mass_and_first_moment():
    xml = add_payloads(
        XML, [Payload("trunk_assembly", -0.1, (-0.1, 0, 0)), Payload("trunk_assembly", 0.1, (0.1, 0, 0))]
    )
    mass, com, _ = inertial(xml, "trunk_assembly")
    assert mass == 2
    np.testing.assert_allclose(com, [0.01, 0, 0])


def test_box_inertia_rotates_with_trunk_axes():
    _, _, inertia = inertial(add_payload(XML, 0.12, size=(0.2, 0.1, 0.04), body="head"), "head")
    np.testing.assert_allclose(inertia[:3], [0.100416, 0.100116, 0.1005], atol=1e-8)


@pytest.mark.parametrize(
    "p",
    [
        Payload("absent", 1),
        Payload("head", -2),
        Payload("head", float("nan")),
        Payload("head", 1, (float("nan"), 0, 0)),
        Payload("head", 1, size=(-1, 1, 1)),
    ],
)
def test_bad_payloads_rejected(p):
    with pytest.raises(ValueError):
        add_payloads(XML, [p])
