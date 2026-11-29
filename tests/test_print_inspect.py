"""Rules behind tools/print_inspect.py (the FreeCAD-side geometry is exercised by the skill's sample parts)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import print_rules as R


@pytest.mark.parametrize(
    "d,through,kind,size",
    [
        (4.0, False, "insert", "M3"),  # blind 4.0: M3 heat-set insert
        (3.4, True, "clearance", "M3"),
        (2.5, False, "tap", "M3"),
        (3.2, False, "insert", "M2"),  # blind 3.2 reads as an M2 insert ...
        (3.2, True, "clearance", "M3"),  # ... through 3.2 as an M3 clearance
        (32.1, True, "bearing", "6002Z"),
        (10.0, True, "other", None),
    ],
)
def test_classify_hole(d, through, kind, size):
    k, s, _ = R.classify_hole(d, through)
    assert (k, s) == (kind, size)


def _hole(**kw):
    h = {"d": 4.0, "depth": 6.0, "through": False, "kind": "insert", "size": "M3", "wall": 3.0, "axis_tilt_deg": 0.0}
    h.update(kw)
    return h


def sev(findings):
    return sorted(f["severity"] for f in findings if f["severity"] != "INFO")


def test_good_insert_passes():
    assert sev(R.hole_findings(_hole())) == []


def test_insert_too_shallow_fails():
    f = R.hole_findings(_hole(depth=3.0))
    assert sev(f) == ["FAIL"] and "deep" in f[0]["issue"]


def test_insert_depth_uses_manifest_spec():
    assert sev(R.hole_findings(_hole(depth=6.0), {"M3": (4.0, 5.7)})) == ["FAIL"]  # 5.7 + 1 > 6
    assert sev(R.hole_findings(_hole(depth=7.0), {"M3": (4.0, 5.7)})) == []


def test_insert_thin_boss():
    assert sev(R.hole_findings(_hole(wall=1.0))) == ["FAIL"]
    assert sev(R.hole_findings(_hole(wall=1.7))) == ["WARN"]  # under d/2 = 2.0


def test_horizontal_insert_warns():
    assert sev(R.hole_findings(_hole(axis_tilt_deg=90.0))) == ["WARN"]


def test_bearing_fit_verdicts():
    def b(d):
        return R.hole_findings({"d": d, "depth": 9, "through": True, "kind": "bearing", "size": "6002Z"})[0]["severity"]

    assert b(31.9) == "FAIL"
    assert b(32.05) == "WARN"
    assert b(32.2) == "INFO"
    assert b(32.6) == "WARN"


def test_tap_hole_wall_and_orientation():
    t = {"d": 2.5, "kind": "tap", "size": "M3"}
    assert sev(R.hole_findings(_hole(wall=0.8, **t))) == ["FAIL"]
    assert sev(R.hole_findings(_hole(wall=2.0, axis_tilt_deg=80, **t))) == ["WARN"]


def test_wall_findings_thresholds():
    assert sev(R.wall_findings(50.0, 80.0, 0.8, "")) == ["FAIL"]
    assert sev(R.wall_findings(5.0, 10.0, 1.0, "")) == ["WARN"]
    assert R.wall_findings(0.0, 5.0, 1.9, "") == []


def test_first_layer():
    assert sev(R.first_layer_findings([], 10)) == ["FAIL"]
    assert sev(R.first_layer_findings([2.0], 50)) == ["WARN"]
    assert sev(R.first_layer_findings([20.0, 0.3], 20)) == ["WARN"]
    assert R.first_layer_findings([20.0], 50) == []


def test_tilt_and_summary():
    assert R.tilt_deg((0, 0, -1)) == pytest.approx(0)
    assert R.tilt_deg((1, 0, 0)) == pytest.approx(90)
    assert R.summarize([R.finding("WARN", "print", "x")])[0] == "CHECK"
    assert R.summarize([])[0] == "OK TO PRINT"


def test_long_through_insert_size_is_a_bore():
    assert R.classify_hole(4.0, True, 110.0)[0] == "bore"
    assert R.classify_hole(4.0, True, 8.0)[0] == "insert"  # short through insert hole stays an insert
    assert R.classify_hole(3.4, True, 113.0)[0] == "clearance"  # long M3 screw channel


def test_hole_patterns():
    assert R.is_pattern(127, 1.6)  # trunk vent field
    assert R.is_pattern(12, 1.2)
    assert not R.is_pattern(12, 4.0)  # a dozen M3 inserts are real fasteners
    assert R.is_pattern(25, 4.0)


def test_feathered_edges_are_print_warnings_not_breaks():
    f = R.feather_findings(500.0, 0.1, "")
    assert f[0]["severity"] == "WARN" and f[0]["category"] == "print"
    assert R.feather_findings(5.0, 0.1, "")[0]["severity"] == "INFO"
