"""Qroot curvy leg pods + caps: print fixes applied to the original STEPs (FreeCAD 1.1 Python).

Run:  "C:/Program Files/FreeCAD 1.1/bin/python.exe" cad_parts/03_qroot_custom/curvy_leg_pod/source_fix_leg_pods.py

There is no parametric source for the pods. This script reads the ORIGINAL STEPs from
cad_parts/archive/old_leg_pod_2026-12-02/ (copied there on first run, never overwritten), applies the
fixes as booleans, and writes next to itself, in the assembly frame (mm, x forward, y left, z up):
    leg_pod_left/right.step + .stl + _print.stl
    leg_pod_cap_left/right.step + .stl + _print.stl
The left parts are fixed; the right parts are the left mirrored in y (the originals were exact mirrors).
Running it again gives the same result (it always starts from the archived originals).

What the parts are (read from the geometry, 2026-12-02)
- leg_pod_*: curved shell over the leg. Mounted with 2x M3 socket-head screws along -y through
  d3.5 holes at (-43.1 / -27.1, ±113.1..115.1, -20.4); heads sit in d6.5 counterbores (floor y ±115.1),
  bosses r7 bear on the stock knee plate face at y ±113.1. Screws are driven from outside BEFORE the cap.
- leg_pod_cap_*: hollow curved cover, seats on the pod's flat face y ±121.3. Held by ONE snap pin, not a
  screw: the pod's slotted pin (d5.0, barb d5.5 at y 125.0..125.4, 1.2 mm slot from y 122.6) snaps
  through the cap's d5.2 hole into a blind d5.9 catch pocket (roof y 126.6, under ~2.9 mm of shell).
  The cap's d8.4 spigot sits in the pod's d9 pocket (floor y 121.1). The checker reads the d5.2/d5.9 pair
  as an "M5 clearance + counterbore": there is nothing to drive, so no driver tunnel is cut.
  The pin/hole/pocket/spigot region is the one the user fit-tested (cap_fit_test_*.stl): UNCHANGED.

Fixes (left frame; right is the mirror)
1. P1-6 pocket floor: the d9 pocket floor (y 121.1) over the 2 mm gap between the two r7 bosses was
   1.10 mm (inner face y 120.0). FLOOR_FILL: r4.5 disc on the pocket axis, y 118.6..120.0 -> 2.5 mm
   floor. Stays clear of the d6.5 counterbores (centre distance 8.0 > 4.5 + 3.25).
2. Pocket/counterbore partition: the d9 pocket and each d6.5 counterbore left a 0.25 mm sliver
   (y 121.1..122.5). PARTITION_WINDOWS: 3.2 mm (z) windows remove it where it is under ~1 mm; the wall
   left at the window sides is >= 0.96 mm and thickens outward. The pin still locates the cap.
3. P3 cap knife edge: the cap dome met the seat plane y 121.3 at a shallow angle all round (tips
   0.05..0.2 mm). CAP_LAND: the cap is trimmed back to the dome contour at y 121.3 + CAP_LAND, leaving a
   CAP_LAND-high flat land all round. The seat plane does not move; outside it a reveal strip of the
   pod's flat seat (a few mm wide) is now visible. Pod unchanged there.
4. P3 pod knife edge: the tongue at the pod's bottom (y 120..dome, z -96..-92, x -41..-19) tapered to
   0.1..0.4 mm. TONGUE_FILL: its inner face (y 120) is thickened inward by TONGUE_FILL, so the tip is a
   flat land; outside shape unchanged.
6. Hip-pitch clearance (full review 2026-12-02): the pod's inner wall (x -38..7, y 103..111, z 6..43)
   touched the stock left_roll_to_pitch bracket (outer top-front corner, about (4, 110, 14)) at
   neutral, and grazed it over the whole hip-pitch swing. The pod rides the hip-pitch output (MJCF
   left_hip_pitch: axis -y through (-35.06, 109.15, -0.07), range -70..+30 deg = -30..+70 about +y);
   the bracket stays with the hip roll. bracket_relief(): the bracket's outboard part (y > 80), grown
   RELIEF_GROW in 14 directions, swept over the relative range in 2.5 deg steps, cut from the pod
   below y RELIEF_Y_MAX only (mount bosses start at y 112, the fit-tested pin at 120.5). Measured gap
   afterwards: >= 1.00 mm over the full range (3.4 mm at -30 deg); about 834 mm3 removed. The right pod
   is the mirror; the right joint has the same range about +y, so it gets the same clearance.
   Needs cad_parts/04_reference_assembly (design machine), like make_d455_head.py.
5. Housekeeping: STL exported finer (LinearDeflection STL_DEFL) so the volume matches the STEP; the
   *_print.stl copies are the same rigid transform as the user's originals (worked out from the archived
   STL/_print.stl pair), checked point-for-point.

Not changed (reasons in the hand-back): the pin slot root corners (slot is 1.2 mm wide; a >= 1 mm fillet
cannot fit, and it is fit-tested geometry), the 1.3 mm seat flange (covered by the cap), mounting holes.

Assembly: 1) pod onto the stock knee plate, 2x M3 (socket head) along -y (left) / +y (right), driven
through the open pod face; 2) cap pressed on along -y (left) / +y (right) until the pin clicks.
Print orientation: as the user's _print.stl copies (outer face down, pin tip on the bed).
"""

import shutil
from pathlib import Path

import FreeCAD as App
import Mesh
import MeshPart
import numpy as np
import Part

HERE = Path(__file__).resolve().parent
CAD = HERE.parents[1]
ARCH = CAD / "archive" / "old_leg_pod_2026-12-02"
NAMES = ["leg_pod_left", "leg_pod_right", "leg_pod_cap_left", "leg_pod_cap_right"]

PIN_X, PIN_Z = -35.1, -20.4  # pin / pocket axis (along y)
BORE_X = (-43.1, -27.1)  # M3 counterbores d6.5 on the same z
POCKET_R, POCKET_FLOOR_Y = 4.5, 121.1
INNER_Y = 120.0  # pod inner face under the seat flange
FLOOR_FILL_Y0 = 118.6  # floor fill bottom -> pocket floor 121.1 - 118.6 = 2.5 mm
WINDOW_HALF_Z = 1.6  # partition window half-height (z)
SEAT_Y = 121.3  # pod/cap seat plane
CAP_LAND = 1.25  # flat land left on the cap rim (>= 0.8; >= 1.2 clears the checker's wedge rule)
TONGUE_FILL = 1.3  # inward thickening of the pod's bottom tongue
STL_DEFL, STL_ANG = 0.02, 0.2

# 6. hip-pitch clearance to the stock left_roll_to_pitch bracket
REF = CAD / "04_reference_assembly" / "jero_rb3_d455_lipo_design_reference.FCStd"
BRACKET = "left_roll_to_pitch"
PITCH_AXIS = App.Vector(-35.06, 109.15, -0.07)  # left_hip_pitch anchor (trunk frame, mm); rotation about +y
PITCH_REL = (-70.0, 30.0)  # bracket relative to the pod, deg about +y (pod: -30..+70)
RELIEF_GROW = 1.5  # 14-direction grow; gives >= 1.0 mm true gap
RELIEF_Y_MAX = 111.1  # never cut at or beyond the mount bosses (y 112+) and the pin (120.5+)
MIN_GAP = 0.95

R_LEFT = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)  # user's print copy: x'=x, y'=z, z'=-y
R_RIGHT = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)


def archive_originals():
    ARCH.mkdir(parents=True, exist_ok=True)
    for n in NAMES:
        for suf in (".step", ".stl", "_print.stl"):
            src, dst = HERE / (n + suf), ARCH / (n + suf)
            if not dst.exists():
                shutil.copy2(src, dst)


def read_step(path):
    s = Part.Shape()
    s.read(str(path))
    assert len(s.Solids) == 1 and s.isValid(), path
    return s.Solids[0]


def single(shape, what):
    # no removeSplitter(): refining merges the B-spline faces badly (shape.Volume drifts ~2%)
    sol = shape.Solids
    assert len(sol) == 1, f"{what}: {len(sol)} solids"
    s = sol[0]
    assert s.isValid(), f"{what}: invalid"
    return s


def cyl_y(r, y0, y1, x=PIN_X, z=PIN_Z):
    return Part.makeCylinder(r, y1 - y0, App.Vector(x, y0, z), App.Vector(0, 1, 0))


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))


def fix_pod(pod):
    # 1. pocket floor fill (only adds where the gap between the bosses is open)
    fill = cyl_y(POCKET_R, FLOOR_FILL_Y0, INNER_Y)
    # 4. bottom tongue: planar face at y 120 facing -y, z below -92, thickened inward
    tongue = [
        f
        for f in pod.Faces
        if f.Surface.__class__.__name__ == "Plane"
        and abs(f.CenterOfMass.y - INNER_Y) < 1e-3
        and f.normalAt(*f.Surface.parameter(f.CenterOfMass)).y < -0.99
        and f.BoundBox.ZMax < -91.9
    ]
    assert len(tongue) == 1, f"tongue face: {len(tongue)}"
    tfill = tongue[0].extrude(App.Vector(0, -TONGUE_FILL, 0))
    out = single(pod.fuse([fill, tfill]), "pod fills")
    # 2. partition windows between the d9 pocket and each d6.5 counterbore
    cuts = []
    for bx in BORE_X:
        sgn = 1 if bx > PIN_X else -1
        xa = PIN_X + sgn * (POCKET_R - 0.4)  # inside the pocket
        xb = bx - sgn * (3.25 - 0.4)  # inside the counterbore
        cuts.append(
            box(min(xa, xb), max(xa, xb), POCKET_FLOOR_Y, 122.5 + 0.5, PIN_Z - WINDOW_HALF_Z, PIN_Z + WINDOW_HALF_Z)
        )
    # only remove material between the circles: the pocket and counterbore volumes are taken out of the
    # boxes, so the pocket floor, pin and counterbore floors are untouched
    tool = cuts[0].fuse(cuts[1]).cut(cyl_y(POCKET_R, 110, 130)).cut(cyl_y(3.25, 110, 130, x=BORE_X[0])).cut(cyl_y(3.25, 110, 130, x=BORE_X[1]))
    out = single(out.cut(tool), "pod windows")
    return out


def load_bracket():
    doc = App.openDocument(str(REF))
    try:
        found = [o.Shape.copy() for o in doc.Objects if o.Label == BRACKET]
    finally:
        App.closeDocument(doc.Name)
    assert len(found) == 1, f"{BRACKET}: {len(found)} found in the reference"
    return found[0]


def bracket_relief(pod, bracket):
    import itertools

    crop = bracket.common(box(-45, 35, 80, 112, -20, 20))
    dirs = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    dirs += [tuple(s / 3 ** 0.5 for s in d) for d in itertools.product((1, -1), repeat=3)]
    grown = []
    for d in dirs:
        c = crop.copy()
        c.translate(App.Vector(*(RELIEF_GROW * x for x in d)))
        grown.append(c)
    grown = crop.fuse(grown).removeSplitter()
    sweep = None
    n = int(round((PITCH_REL[1] - PITCH_REL[0]) / 2.5))
    for i in range(n + 1):
        c = grown.copy()
        c.rotate(PITCH_AXIS, App.Vector(0, 1, 0), PITCH_REL[0] + 2.5 * i)
        sweep = c if sweep is None else sweep.fuse(c)
    tool = sweep.removeSplitter().common(box(-100, 100, 80, RELIEF_Y_MAX, -100, 100))
    out = pod.cut(tool)
    # the boolean also returns zero-volume leftovers; keep the real body
    real = [s for s in out.Solids if s.Volume > 1.0]
    assert len(real) == 1 and real[0].isValid(), f"relief: {[round(s.Volume, 2) for s in out.Solids]}"
    return real[0]


def pitch_gaps(pod, bracket, angles=(-30, 0, 35, 70)):
    gaps = {}
    for a in angles:  # pod rotation about +y (left hip pitch -70..+30 about -y)
        m = pod.copy()
        m.rotate(PITCH_AXIS, App.Vector(0, 1, 0), a)
        gaps[a] = round(m.distToShape(bracket)[0], 2)
    return gaps


def fix_cap(cap):
    y = SEAT_Y + CAP_LAND
    wires = cap.slice(App.Vector(0, 1, 0), y)
    outer = max(wires, key=lambda w: Part.Face(w).Area)
    keep = Part.Face(outer).extrude(App.Vector(0, 40, 0))
    keep.translate(App.Vector(0, -20, 0))
    tool = box(-200, 200, SEAT_Y - 1, y + 1.0, -200, 200).cut(keep)
    return single(cap.cut(tool), "cap trim")


def mirror_y(s):
    return single(s.mirror(App.Vector(0, 0, 0), App.Vector(0, 1, 0)), "mirror")


def pts(mesh):
    return np.array([tuple(p.Vector) for p in mesh.Points])


def print_transform(name, rot):
    a = pts(Mesh.Mesh(str(ARCH / (name + ".stl"))))
    b = pts(Mesh.Mesh(str(ARCH / (name + "_print.stl"))))
    return b.min(0) - (a @ rot.T).min(0)


def export(name, shape, rot):
    shape.exportStep(str(HERE / (name + ".step")))
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=STL_DEFL, AngularDeflection=STL_ANG)
    mesh.write(str(HERE / (name + ".stl")))
    t = print_transform(name, rot)
    # the finer STL reaches a little further onto the bed than the old coarse one: re-seat on z = 0
    zmin = (pts(mesh) @ rot.T + t)[:, 2].min()
    assert abs(zmin) < 0.05, f"{name}: print copy bed offset {zmin:.3f}"
    t[2] -= zmin
    m = App.Matrix()
    m.A11, m.A12, m.A13, m.A14 = *rot[0], t[0]
    m.A21, m.A22, m.A23, m.A24 = *rot[1], t[1]
    m.A31, m.A32, m.A33, m.A34 = *rot[2], t[2]
    pm = mesh.copy()
    pm.transform(m)
    pm.write(str(HERE / (name + "_print.stl")))
    # checks: print copy = rigid transform of the STL, on the bed, volumes consistent
    a, b = pts(Mesh.Mesh(str(HERE / (name + ".stl")))), pts(Mesh.Mesh(str(HERE / (name + "_print.stl"))))
    from scipy.spatial import cKDTree

    err = max(cKDTree(b).query(a @ rot.T + t)[0].max(), cKDTree(a @ rot.T + t).query(b)[0].max())
    assert err < 1e-3, f"{name}: print copy mismatch {err}"
    assert b[:, 2].min() > -1e-3, f"{name}: print copy below bed"
    dv = abs(mesh.Volume - shape.Volume) / shape.Volume
    assert dv < 0.002, f"{name}: STL volume off {dv:.4f}"
    print(f"{name}: vol {shape.Volume / 1000:.3f} cm3, STL off {100 * dv:.3f}%, print z0 {b[:, 2].min():.3f}, t {np.round(t, 4)}")


def main():
    archive_originals()
    pod0 = read_step(ARCH / "leg_pod_left.step")
    cap0 = read_step(ARCH / "leg_pod_cap_left.step")
    pod, cap = fix_pod(pod0), fix_cap(cap0)
    bracket = load_bracket()
    before = pod.Volume
    pod = bracket_relief(pod, bracket)
    gaps = pitch_gaps(pod, bracket)
    print(f"hip-pitch relief: removed {before - pod.Volume:.1f} mm3; gap to {BRACKET} by angle {gaps}")
    assert min(gaps.values()) >= MIN_GAP, f"hip-pitch clearance {gaps}"

    # frozen fit-tested region (pin, slot, hole, catch pocket, spigot) must be identical
    frozen = cyl_y(POCKET_R - 0.1, POCKET_FLOOR_Y - 0.6, 130)
    for old, new, what in ((pod0, pod, "pod"), (cap0, cap, "cap")):
        a, b = old.common(frozen), new.common(frozen)
        d = a.cut(b).Volume + b.cut(a).Volume
        assert d < 1e-3, f"{what}: fit-tested region changed by {d:.4f} mm3"
    # mounting interface: boss feet, M3 holes and counterbores identical
    for bx in BORE_X:
        c = cyl_y(7.2, 112.0, 118.5, x=bx)
        a, b = pod0.common(c), pod.common(c)
        assert a.cut(b).Volume + b.cut(a).Volume < 1e-3, "mount region changed"
    # pod seat plane unchanged; pod and cap still do not overlap
    assert pod.common(cap).Volume < 0.01, "pod/cap overlap"
    print(f"pod added {pod.cut(pod0).Volume:.1f} mm3, removed {pod0.cut(pod).Volume:.2f} mm3; "
          f"cap removed {cap0.Volume - cap.Volume:.1f} mm3")

    podr, capr = mirror_y(pod), mirror_y(cap)
    export("leg_pod_left", pod, R_LEFT)
    export("leg_pod_right", podr, R_RIGHT)
    export("leg_pod_cap_left", cap, R_LEFT)
    export("leg_pod_cap_right", capr, R_RIGHT)


if __name__ == "__main__":
    main()
