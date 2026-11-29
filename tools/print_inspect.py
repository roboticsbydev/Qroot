"""Pre-print inspector for Qroot parts: will it break, do the inserts work, does it assemble, will it print.

Runs on FreeCAD 1.1's bundled Python (it reads the exact STEP geometry):

    "C:/Program Files/FreeCAD 1.1/bin/python.exe" tools/print_inspect.py              # every part in the manifest
    ... tools/print_inspect.py --parts head_d455,trunk_lower --render <scratch dir>   # some parts, with renders
    ... tools/print_inspect.py --init-manifest                                       # add new files to the manifest

Inputs: cad_parts/print_manifest.yaml (file, print_rotation, group, optional inserts / loads / skip per part).
Outputs: docs/print_inspection.md (the report) and, with --json, the raw facts and findings.
Rules and thresholds live in tools/print_rules.py. The qroot-print-check, qroot-assembly-check and qroot-full-test skills (.claude/skills/qroot-*)
runs this, then sends each assembly group to a visual reviewer for what geometry checks cannot judge.
"""

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CAD = ROOT / "cad_parts"
MANIFEST = CAD / "print_manifest.yaml"
REPORT = ROOT / "docs" / "print_inspection.md"
DEFAULT_SCOPE = ["03_qroot_custom", "05_bearing_6002z", "Design"]
SKIP_DIRS = {"reference_do_not_print", "archive", "old_trunk_design"}
PLA_DENSITY = 1.24  # g/cm3, solid

sys.path.insert(0, str(HERE))
sys.path.append(os.environ.get("FREECAD_BIN", r"C:\Program Files\FreeCAD 1.1\bin"))

import numpy as np
import print_rules as R
import yaml

try:
    import FreeCAD as App
    import Mesh
    import MeshPart
    import Part
except ImportError:  # pragma: no cover - only the FreeCAD interpreter has these
    sys.exit(
        'print_inspect.py needs FreeCAD\'s Python: "C:/Program Files/FreeCAD 1.1/bin/python.exe" '
        "tools/print_inspect.py (or set FREECAD_BIN)"
    )

V = App.Vector
RNG = np.random.default_rng(7)


# --------------------------------------------------------------------------------------------------
# geometry helpers
# --------------------------------------------------------------------------------------------------
def rot_matrix(rxyz):
    """Rotation about X, then Y, then Z (degrees, fixed axes) as a 3x3 array."""
    ax, ay, az = (math.radians(a) for a in rxyz)
    rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    rz = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]])
    return rz @ ry @ rx


def mesh_arrays(mesh):
    pts, fac = mesh.Topology
    p = np.array([(v.x, v.y, v.z) for v in pts], dtype=float)
    f = np.array(fac, dtype=np.int64)
    tri = p[f]
    cr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = 0.5 * np.linalg.norm(cr, axis=1)
    nrm = cr / np.maximum(2 * area, 1e-12)[:, None]
    return {
        "pts": p,
        "fac": f,
        "tri": tri,
        "area": area,
        "nrm": nrm,
        "cen": tri.mean(axis=1),
        "v0": tri[:, 0],
        "rad": np.linalg.norm(tri - tri.mean(axis=1)[:, None, :], axis=2).max(axis=1) + 1e-6,
        "e1": tri[:, 1] - tri[:, 0],
        "e2": tri[:, 2] - tri[:, 0],
    }


def to_print(points, rm, offset):
    return points @ rm.T + offset


def fmt_pt(p):
    return "({:.0f}, {:.0f}, {:.0f})".format(*tuple(p))


_INSIDE_DIRS = np.array([[0.267, 0.534, 0.802], [-0.816, 0.408, -0.408], [0.371, -0.928, 0.0]])


def inside(m, p):
    """Point-in-solid by ray votes: the first facet hit faces away from the point when the point is inside.

    Exact Part.Shape.isInside costs ~0.1 s per call on these curved parts; this costs a few ms.
    """
    votes = 0
    for d in _INSIDE_DIRS:
        t, j = ray_hit(m, p, d)
        votes += t is not None and float(np.dot(m["nrm"][j], d)) > 0
    return votes >= 2


def ray_hit(m, origin, direction):
    """Distance and facet index of the first hit along a ray (Moller-Trumbore), or (None, None).

    Facets are pre-filtered by bounding sphere, so only those near the ray get the full test.
    FreeCAD's Mesh.nearestFacetOnRay treats the ray as a line in both directions, so it is not used.
    """
    o = np.asarray(origin, dtype=float)
    d = np.asarray(direction, dtype=float)
    rel = m["cen"] - o
    along = rel @ d
    perp2 = np.einsum("ij,ij->i", rel, rel) - along * along
    near = np.flatnonzero((along > -m["rad"]) & (perp2 <= m["rad"] ** 2))
    if not len(near):
        return None, None
    e1, e2, v0 = m["e1"][near], m["e2"][near], m["v0"][near]
    pvec = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, pvec)
    ok = np.abs(det) > 1e-12
    inv = np.zeros_like(det)
    inv[ok] = 1.0 / det[ok]
    tvec = o - v0
    u = np.einsum("ij,ij->i", tvec, pvec) * inv
    qvec = np.cross(tvec, e1)
    v = (qvec @ d) * inv
    t = np.einsum("ij,ij->i", e2, qvec) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)
    if not hit.any():
        return None, None
    k = np.flatnonzero(hit)[np.argmin(t[hit])]
    return float(t[k]), int(near[k])


def loop_regions(polylines):
    """Closed slice loops -> [(area mm2, centroid xy)] per solid region (outer loop minus its holes)."""
    from matplotlib.path import Path as MPath

    loops = []
    for pl in polylines:
        xy = np.array([(v.x, v.y) for v in pl])
        if len(xy) < 4:
            continue
        x, y = xy[:, 0], xy[:, 1]
        a = 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
        if a > 1e-3:
            loops.append((a, xy))
    loops.sort(key=lambda t: -t[0])
    paths = [MPath(xy) for _, xy in loops]
    depth = []
    for i, (a, xy) in enumerate(loops):
        probe = xy[0]
        depth.append(sum(1 for j in range(i) if paths[j].contains_point(probe)))
    regions = []
    for i, (a, xy) in enumerate(loops):
        if depth[i] % 2:
            continue
        area = a
        for j in range(i + 1, len(loops)):
            if depth[j] == depth[i] + 1 and paths[i].contains_point(loops[j][1][0]):
                area -= loops[j][0]
        regions.append((area, xy.mean(axis=0)))
    return regions


def mesh_slices(mesh_p, zs):
    planes = [((0.0, 0.0, float(z)), (0.0, 0.0, 1.0)) for z in zs]
    out = mesh_p.crossSections(planes, 1e-4, True)
    return [loop_regions(pls) for pls in out]


# --------------------------------------------------------------------------------------------------
# per-part checks
# --------------------------------------------------------------------------------------------------
def wall_check(m, n_samples=1500):
    """Ray-cast inward from sampled facets to the opposite face; returns findings + facts.

    Opposite faces that are near-parallel (normals within ~8 deg) are a wall; a sharper angle between them is a
    wedge, i.e. a knife edge tapering to nothing, reported separately (prints ragged and chips, but is not a
    thin load-bearing wall).
    """
    p = m["area"] / m["area"].sum()
    idx = RNG.choice(len(p), size=min(n_samples, len(p)), p=p)
    per = m["area"].sum() / len(idx)
    ts, where, feathers = [], [], []
    for i in idx:
        n = m["nrm"][i]
        o = m["cen"][i] - n * 0.02
        d, j = ray_hit(m, o, -n)
        if d is None:
            continue
        cosang = float(np.dot(m["nrm"][j], n))
        if cosang > -0.85:
            continue
        t = d + 0.02
        if cosang > R.WEDGE_COS and t < R.WALL_FAIL:
            feathers.append((t, m["cen"][i]))
            continue
        ts.append(t)
        where.append((t, m["cen"][i]))
    out = []
    if feathers:
        fs = sorted(feathers, key=lambda w: w[0])
        sp = []
        for t, c in fs:
            if len(sp) >= 3:
                break
            if all(np.linalg.norm(c - q[1]) > 8 for q in sp):
                sp.append((t, c))
        out += R.feather_findings(len(feathers) * per, fs[0][0], "; ".join(f"{t:.2f} mm at {fmt_pt(c)}" for t, c in sp))
    if not ts:
        return out, {}
    ts = np.array(ts)
    thin_fail = float((ts < R.WALL_FAIL).sum() * per)
    thin_warn = float((ts < R.WALL_WARN).sum() * per)
    spots = []
    for t, c in sorted(where, key=lambda w: w[0]):
        if t >= R.WALL_WARN or len(spots) >= 3:
            break
        if all(np.linalg.norm(c - s[1]) > 8 for s in spots):
            spots.append((t, c))
    spot_txt = "; ".join(f"{t:.2f} mm at {fmt_pt(c)}" for t, c in spots)
    p1 = float(np.percentile(ts, 1))
    facts = {
        "wall_p1_mm": round(p1, 2),
        "wall_median_mm": round(float(np.median(ts)), 2),
        f"thin_under_{R.WALL_FAIL:.1f}_mm2": round(thin_fail),
        f"thin_under_{R.WALL_WARN:.1f}_mm2": round(thin_warn),
    }
    return out + R.wall_findings(thin_fail, thin_warn, float(ts.min()), spot_txt), facts


def find_holes(shape, m):
    """Round holes (concave cylinders covering >= 240 deg, d <= 40) grouped by axis: list of dicts."""
    groups = {}
    for f in shape.Faces:
        s = f.Surface
        if s.__class__.__name__ != "Cylinder" or s.Radius > 20:
            continue
        u0, u1, v0, v1 = f.ParameterRange
        p = f.valueAt((u0 + u1) / 2, (v0 + v1) / 2)
        n = f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
        a = s.Axis.normalize()
        c = s.Center
        w = (p - c) - a * ((p - c).dot(a))
        if n.dot(w) >= 0:  # normal points away from the axis: a boss, not a hole
            continue
        ad = np.array([a.x, a.y, a.z])
        if ad[np.argmax(np.abs(ad))] < 0:
            ad = -ad
        cv = np.array([c.x, c.y, c.z])
        foot = cv - ad * np.dot(cv, ad)
        key = (round(s.Radius, 2), tuple(np.round(ad, 2)), tuple(np.round(foot, 1)))
        g = groups.setdefault(key, {"r": s.Radius, "axis": ad, "foot": foot, "faces": []})
        pts = np.array([(q.x, q.y, q.z) for q in f.tessellate(0.5)[0]])
        if len(pts):
            tt = (pts - foot) @ ad
            g["faces"].append((float(tt.min()), float(tt.max()), abs(u1 - u0)))
    # split each axis line into separate holes where the cylinder faces don't touch (two coaxial pockets in
    # opposite walls are two holes, not one long bore)
    segs = []
    for g in groups.values():
        cur = None
        for t0, t1, span in sorted(g["faces"]):
            if cur and t0 <= cur["t1"] + 0.3:
                cur["t1"] = max(cur["t1"], t1)
                cur["span_by_t"].append((t0, t1, span))
            else:
                cur = {
                    "r": g["r"],
                    "axis": g["axis"],
                    "foot": g["foot"],
                    "t0": t0,
                    "t1": t1,
                    "span_by_t": [(t0, t1, span)],
                }
                segs.append(cur)
    for sg in segs:  # angular coverage: the most any slice along the hole is wrapped (split faces add up)
        mids = [(a + b) / 2 for a, b, _ in sg["span_by_t"]]
        sg["span"] = max(sum(sp for a, b, sp in sg["span_by_t"] if a - 1e-6 <= mt <= b + 1e-6) for mt in mids)
        sg["t"] = [sg["t0"], sg["t1"]]
    holes = []
    real = [g for g in segs if g["span"] >= math.radians(240)]
    per_d = {}
    for g in real:
        per_d[round(2 * g["r"], 2)] = per_d.get(round(2 * g["r"], 2), 0) + 1
    for g in real:
        t0, t1 = min(g["t"]), max(g["t"])
        ax, foot = g["axis"], g["foot"]
        pattern = R.is_pattern(per_d[round(2 * g["r"], 2)], 2 * g["r"])
        if pattern:  # vents / dot fields: no open-end test (the slow part), never treated as fasteners
            open0 = open1 = True
        else:
            open0 = not inside(m, foot + ax * (t0 - 0.3))
            open1 = not inside(m, foot + ax * (t1 + 0.3))
        holes.append(
            {
                "d": round(2 * g["r"], 3),
                "axis": ax,
                "foot": foot,
                "t0": t0,
                "t1": t1,
                "depth": t1 - t0,
                "open": (open0, open1),
                "through": open0 and open1,
                "pattern": pattern,
                "center": foot + ax * ((t0 + t1) / 2),
            }
        )
    return holes


def mark_counterbores(holes):
    """A short, wider hole stacked on the same axis as a narrower one is a counterbore/step, not an insert."""
    for h in holes:
        for g in holes:
            if g is h or g["d"] >= h["d"] or abs(abs(float(np.dot(g["axis"], h["axis"]))) - 1) > 1e-3:
                continue
            if h["d"] > R.COUNTERBORE_MAX_D or R.classify_hole(h["d"], True)[0] == "bearing":
                continue  # a bearing seat over its shoulder, or a big step, is not a screw-head counterbore
            off = (g["foot"] - h["foot"]) - h["axis"] * float(np.dot(g["foot"] - h["foot"], h["axis"]))
            if np.linalg.norm(off) > 0.1:
                continue
            gt = sorted(float(np.dot(g["foot"] + g["axis"] * t - h["foot"], h["axis"])) for t in (g["t0"], g["t1"]))
            touches = min(abs(gt[0] - h["t1"]), abs(gt[1] - h["t0"])) < 0.3
            if touches and h["depth"] <= max(3.0, 0.8 * h["d"]):
                h["counterbore_for"] = g["d"]
                break


def hole_wall(m, h):
    ax = h["axis"]
    ref = np.array([1.0, 0, 0]) if abs(ax[0]) < 0.9 else np.array([0, 1.0, 0])
    e1 = np.cross(ax, ref)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(ax, e1)
    best = None
    for frac in (0.25, 0.5, 0.75) if h["depth"] > 6 else (0.5,):
        c = h["foot"] + ax * (h["t0"] + frac * h["depth"])
        for k in range(12):
            ang = 2 * math.pi * k / 12
            d = math.cos(ang) * e1 + math.sin(ang) * e2
            dist, _ = ray_hit(m, c + d * (h["d"] / 2 + 0.02), d)
            if dist is not None and (best is None or dist < best):
                best = dist
    return None if best is None else best + 0.02


def concave_edges(shape, rm, m):
    """Sharp (unfilleted) inside corners between flat faces; 'roots' are the foot of a standing wall/tab."""
    roots, others = [], []
    for e in shape.Edges:
        try:
            if e.Length < 3 or e.Curve.__class__.__name__ != "Line":
                continue
        except Exception:  # noqa: BLE001, S112 - FreeCAD raises "undefined curve type" on some degenerate edges
            continue
        faces = shape.ancestorsOfType(e, Part.Face)
        if len(faces) != 2 or any(f.Surface.__class__.__name__ != "Plane" for f in faces):
            continue
        mid = e.valueAt((e.FirstParameter + e.LastParameter) / 2)
        n1, n2 = (f.normalAt(*f.Surface.parameter(mid)) for f in faces)
        if abs(n1.dot(n2)) > 0.9:
            continue
        k = n1 - n2
        if k.Length < 1e-6:
            continue
        k = k.normalize() * 0.05
        pm, kk = np.array(tuple(mid)), np.array(tuple(k))
        if not (inside(m, pm + kk) and inside(m, pm - kk)):
            continue
        tz = abs((rm @ np.array(tuple(e.Curve.Direction)))[2])
        nz = sorted((rm @ np.array(tuple(n)))[2] for n in (n1, n2))
        item = (e.Length, np.array(tuple(mid)))
        if tz < 0.2 and abs(nz[0]) < 0.2 and nz[1] > 0.95:
            roots.append(item)
        else:
            others.append(item)
    out = []
    if roots:
        roots.sort(key=lambda t: -t[0])
        out.append(
            R.finding(
                "WARN",
                "break",
                f"{len(roots)} sharp inside corners at the foot of standing walls/tabs "
                f"({sum(r[0] for r in roots):.0f} mm total): the layer lines there take all the bending",
                "; ".join(fmt_pt(r[1]) for r in roots[:3]),
                "add a >= 1 mm fillet or a 45 deg gusset at the root",
            )
        )
    if others:
        out.append(
            R.finding(
                "INFO",
                "break",
                f"{len(others)} other sharp inside corners ({sum(o[0] for o in others):.0f} mm total)",
                "",
                "fillet the ones that carry load",
            )
        )
    return out, {"sharp_roots": len(roots), "sharp_other": len(others)}


def slice_checks(mesh_p, height):
    """Slender vertical features and necks, from horizontal cross-sections in print orientation."""
    step = max(0.5, height / 160)
    zs = np.arange(0.3, height - 0.2, step)
    if len(zs) < 3:
        return [], {}
    sl = mesh_slices(mesh_p, zs)
    totals = np.array([sum(a for a, _ in regs) for regs in sl])
    out = []
    # slender features: chains of small regions stacked over consecutive slices
    chains = []  # [z_start, z_last, centroid, max_area]
    done = []
    for z, regs in zip(zs, sl):
        live = []
        for a, c in regs:
            if a >= R.SLENDER_AREA_MM2:
                continue
            for ch in chains:
                if abs(ch[1] - (z - step)) < 1e-6 and np.linalg.norm(ch[2] - c) < 3:
                    ch[1], ch[2], ch[3] = z, c, max(ch[3], a)
                    live.append(ch)
                    break
            else:
                live.append([z, z, c, a])
        done += [ch for ch in chains if not any(ch is lv for lv in live)]  # identity: chains hold arrays
        chains = live
    done += chains
    slender = [ch for ch in done if ch[1] - ch[0] >= R.SLENDER_HEIGHT]
    if slender:
        slender.sort(key=lambda ch: -(ch[1] - ch[0]))
        out.append(
            R.finding(
                "WARN",
                "break",
                f"{len(slender)} slender upright feature(s) (pin/tab/post under "
                f"{R.SLENDER_AREA_MM2:.0f} mm2 section, up to {slender[0][1] - slender[0][0]:.0f} mm "
                "tall): they bend across layer lines and snap off",
                "; ".join(f"print xy ({ch[2][0]:.0f}, {ch[2][1]:.0f}) z {ch[0]:.0f}-{ch[1]:.0f}" for ch in slender[:3]),
                "lay the part so the feature lies flat, thicken it, or use a metal pin",
            )
        )
    med = float(np.median(totals[totals > 0])) if (totals > 0).any() else 0.0
    worst = None
    for i, t in enumerate(totals):
        if t <= 0 or t >= R.NECK_RATIO * med:
            continue
        necked = totals[:i].max(initial=0) > 2 * t and totals[i + 1 :].max(initial=0) > 2 * t
        if necked and (worst is None or t < totals[worst]):
            worst = i
    if worst is not None:
        out.append(
            R.finding(
                "WARN",
                "break",
                f"cross-section narrows to {totals[worst]:.0f} mm2 at print height "
                f"{zs[worst]:.1f} mm (median {med:.0f} mm2): every layer line there carries "
                "everything above it",
                f"print z {zs[worst]:.1f}",
                "thicken the neck or reorient so the load runs along the layers",
            )
        )
    first = sl[0] if zs[0] < 0.35 else []
    return out, {
        "min_section_mm2": round(float(totals.min())),
        "median_section_mm2": round(med),
        "first_layer_cm2": [round(a / 100, 2) for a, _ in sorted(first, key=lambda r: -r[0])],
    }


def orient(m, rm):
    """Print-frame mesh points, offset, overhang/ceiling areas and bed contact for rotation rm."""
    pts = m["pts"] @ rm.T
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    offset = np.array([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    nz = (m["nrm"] @ rm.T)[:, 2]
    zc = (m["cen"] @ rm.T)[:, 2] + offset[2]
    ztop = (m["tri"] @ rm.T)[:, :, 2].max(axis=1) + offset[2]  # highest corner of each facet
    down = nz < -math.cos(math.radians(R.OVERHANG_DEG))
    bed = down & (ztop < 0.05)
    ceiling = (nz < -0.985) & ~bed & (zc > 0.3)
    over = down & ~bed & ~ceiling & (zc > 0.3)
    return {
        "offset": offset,
        "size": hi - lo,
        "overhang": float(m["area"][over].sum()),
        "ceiling": float(m["area"][ceiling].sum()),
        "contact": float(m["area"][bed].sum()),
        "over_mask": over | ceiling,
    }


BAMBU = os.environ.get("BAMBU_STUDIO", "C:/Program Files/Bambu Studio/bambu-studio.exe")


def matrix_to_euler(rmat):
    """3x3 rotation -> [rx, ry, rz] degrees for rot_matrix (X then Y then Z, fixed axes)."""
    ry = -math.asin(max(-1.0, min(1.0, rmat[2, 0])))
    if abs(rmat[2, 0]) < 0.9999:
        rx = math.atan2(rmat[2, 1], rmat[2, 2])
        rz = math.atan2(rmat[1, 0], rmat[0, 0])
    else:  # gimbal lock: fold everything into rx
        rz = 0.0
        rx = math.atan2(-rmat[1, 2], rmat[1, 1])
    return [round(math.degrees(a), 2) for a in (rx, ry, rz)]


def register_rotation(src, dst):
    """Rotation taking point set src onto dst (same points, any order): PCA starts, then ICP."""
    from scipy.spatial import cKDTree

    a = src - src.mean(axis=0)
    b = dst - dst.mean(axis=0)
    tree = cKDTree(b)
    sample = a[RNG.choice(len(a), size=min(4000, len(a)), replace=False)]
    ua = np.linalg.svd(a - 0, full_matrices=False)[2]
    ub = np.linalg.svd(b - 0, full_matrices=False)[2]
    best = (1e18, np.eye(3))
    for sx in (1, -1):
        for sy in (1, -1):
            for sz in (1, -1):
                r = ub.T @ np.diag([sx, sy, sz]) @ ua
                if np.linalg.det(r) < 0:
                    continue
                for _ in range(30):
                    _, idx = tree.query(sample @ r.T)
                    h = sample.T @ b[idx]
                    u, _, vt = np.linalg.svd(h)
                    dfix = np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))])
                    r = vt.T @ dfix @ u.T
                err = float(np.mean(tree.query(sample @ r.T)[0]))
                if err < best[0]:
                    best = (err, r)
    return best[1], best[0]


def bambu_orientation(mesh, workdir):
    """Run Bambu Studio's auto-orient on a mesh; return ([rx, ry, rz], fit error mm) or (None, reason)."""
    import re
    import subprocess
    import zipfile

    if not Path(BAMBU).exists():
        return None, "Bambu Studio not found (set BAMBU_STUDIO)"
    workdir.mkdir(parents=True, exist_ok=True)
    src = workdir / "part.stl"
    mesh.write(str(src))
    out = workdir / "oriented.3mf"
    if out.exists():
        out.unlink()
    subprocess.run(
        [BAMBU, "--orient", "1", "--outputdir", str(workdir), "--export-3mf", out.name, str(src)],
        capture_output=True,
        timeout=600,
        check=False,
    )
    if not out.exists():
        return None, "Bambu Studio produced no output"
    z = zipfile.ZipFile(out)
    pts = []
    for n in z.namelist():
        if n.startswith("3D/Objects/") and n.endswith(".model"):
            pts += re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', z.read(n).decode())
    dst = np.array(pts, dtype=float)
    # Bambu keeps the mesh as loaded and stores its rotation in the component, then build-item, transforms
    # (3MF row-vector convention: p' = p @ M + t)
    for t in re.findall(r'transform="([^"]+)"', z.read("3D/3dmodel.model").decode()):
        tv = np.array(t.split(), dtype=float)
        dst = dst @ tv[:9].reshape(3, 3) + tv[9:]
    srcp = np.array([(v.x, v.y, v.z) for v in mesh.Topology[0]])
    r, err = register_rotation(srcp, dst)
    return matrix_to_euler(r), err


def bambu_orient_manifest(names=None):
    """Write Bambu Studio's auto-orient result into print_rotation for unconfirmed parts."""
    import tempfile

    data = load_manifest()
    for name, e in data["parts"].items():
        if e.get("skip") or (names and name not in names):
            continue
        src = str(e.get("rotation_source", ""))
        if not names and not src.startswith(("guessed", "bambu")):
            continue  # keep confirmed and print-copy-matched orientations unless named explicitly
        p = CAD / e["file"]
        mesh = (
            MeshPart.meshFromShape(Shape=Part.read(str(p)), LinearDeflection=0.1, AngularDeflection=0.4)
            if p.suffix.lower() in (".step", ".stp")
            else Mesh.Mesh(str(p))
        )
        with tempfile.TemporaryDirectory() as td:
            rot, err = bambu_orientation(mesh, Path(td))
        if rot is None:
            print(f"{name}: {err}")
            continue
        if err > 0.05:
            print(f"{name}: could not match Bambu's result (fit error {err:.3f} mm), left as is")
            continue
        e["print_rotation"] = rot
        e["rotation_source"] = "bambu studio auto-orient"
        print(f"{name}: {rot} (fit {err:.4f} mm)", flush=True)
    MANIFEST.write_text(
        MANIFEST.read_text(encoding="utf-8").split("groups:")[0]
        + yaml.dump(data, Dumper=_ManifestDumper, sort_keys=False, width=110),
        encoding="utf-8",
    )


CANDIDATE_ROTATIONS = [[0, 0, 0], [180, 0, 0], [90, 0, 0], [-90, 0, 0], [0, 90, 0], [0, -90, 0]]


def guess_rotation(m, copy_z=None, fastener_axes=()):
    """Pick the axis-aligned orientation that needs the least support, keeps insert/tap holes vertical,
    and has the most flat bed contact. Only a starting point: the user confirms it in the manifest."""
    best = None
    for rot in CANDIDATE_ROTATIONS:
        rm = rot_matrix(rot)
        o = orient(m, rm)
        if copy_z is not None and abs(o["size"][2] - copy_z) > 0.5:
            continue
        sideways = sum(1 for a in fastener_axes if R.tilt_deg(rm @ a) > 30)
        score = o["contact"] - o["overhang"] - 0.5 * o["ceiling"] - 200 * sideways
        if best is None or score > best[0]:
            best = (score, rot)
    return best[1] if best else [0, 0, 0]


def orient_dep(findings):
    """Mark findings that change with print orientation (overhang, first layer, layer-direction ones)."""
    for f in findings:
        f["orientation"] = True
    return findings


def inspect_part(name, entry, render_dir=None, assembly_only=False):
    path = CAD / entry["file"]
    rot = entry.get("print_rotation", [0, 0, 0])
    rm = rot_matrix(rot)
    findings, facts = (
        [],
        {"file": entry["file"], "print_rotation": rot, "rotation_source": entry.get("rotation_source", "")},
    )
    shape = None
    if path.suffix.lower() in (".step", ".stp"):
        shape = Part.read(str(path))
        if len(shape.Solids) != 1:
            findings.append(
                R.finding(
                    "FAIL",
                    "print",
                    f"{len(shape.Solids)} separate solids in one part file",
                    "",
                    "fuse them, or split into separate parts",
                )
            )
        if not shape.isValid():
            findings.append(
                R.finding(
                    "FAIL",
                    "print",
                    "invalid solid (bad B-rep): booleans and slicing may fail",
                    "",
                    "rebuild; check with Part > Check geometry",
                )
            )
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.3)
        facts["volume_cm3"] = round(shape.Volume / 1000, 1)
    else:
        mesh = Mesh.Mesh(str(path))
        facts["volume_cm3"] = round(mesh.Volume / 1000, 1)
        findings.append(
            R.finding(
                "INFO",
                "insert",
                "STL only: hole, insert and sharp-corner checks need the STEP",
                "",
                "export a STEP next to it",
            )
        )
    if mesh.hasNonManifolds() or not mesh.isSolid():
        findings.append(
            R.finding(
                "FAIL",
                "print",
                "mesh is not watertight / has non-manifold edges",
                "",
                "repair in the CAD source and re-export",
            )
        )
    if mesh.countComponents() > 1:
        findings.append(
            R.finding(
                "WARN",
                "print",
                f"{mesh.countComponents()} separate bodies in the mesh",
                "",
                "floating pieces print as loose bits; fuse or split",
            )
        )
    facts["mass_g_solid"] = round(facts["volume_cm3"] * PLA_DENSITY)
    m = mesh_arrays(mesh)
    o = orient(m, rm)
    facts["print_size_mm"] = [round(float(s), 1) for s in o["size"]]
    if any(s > b for s, b in zip(o["size"], R.PRINTER["bed"])):
        findings.append(
            R.finding(
                "FAIL",
                "print",
                "%.0f x %.0f x %.0f mm does not fit the %s bed" % (tuple(o["size"]) + (R.PRINTER["name"],)),
                "",
                "split the part",
            )
        )
    findings += orient_dep(R.overhang_findings(o["overhang"], o["ceiling"]))
    facts["overhang_mm2"], facts["ceiling_mm2"] = round(o["overhang"]), round(o["ceiling"])

    if assembly_only:  # only what the group checks need: shape, mesh, holes
        findings = [f for f in findings if f["category"] != "print" or "watertight" in f["issue"]]
    else:
        f, fa = wall_check(m)
        findings += f
        facts.update(fa)
        f, fa = part_print_checks(mesh, o, rm)
        findings += f
        facts.update(fa)
    holes = []
    if shape is not None and not assembly_only:
        f, fa = concave_edges(shape, rm, m)
        findings += orient_dep([x for x in f if x["severity"] != "INFO"]) + [x for x in f if x["severity"] == "INFO"]
        facts.update(fa)
    if shape is not None:
        f, holes = hole_checks(shape, m, rm, entry)
        if not assembly_only:
            findings += f
        facts["holes"] = summarize_holes(holes)
    return finish_part(name, entry, findings, facts, shape, holes, mesh, m, o, rm, render_dir)


def part_print_checks(mesh, o, rm):
    """Slices (slender features, necks) and first layer, in print orientation."""
    findings = []
    mesh_p = mesh.copy()
    mat = App.Matrix()
    for i in range(3):
        for j in range(3):
            setattr(mat, f"A{i + 1}{j + 1}", float(rm[i, j]))
    mat.A14, mat.A24, mat.A34 = (float(c) for c in o["offset"])
    mesh_p.transform(mat)
    f, fa = slice_checks(mesh_p, float(o["size"][2]))
    findings += orient_dep(f)
    findings += orient_dep(R.first_layer_findings(fa.get("first_layer_cm2", []), float(o["size"][2])))
    return findings, fa


def hole_checks(shape, m, rm, entry):
    """Find, classify and judge every round hole; manifest `features` name known non-fastener holes."""
    findings, holes = [], []
    known = entry.get("features") or []
    if True:
        spec = {k: tuple(v) for k, v in (entry.get("inserts") or {}).items()}
        found = find_holes(shape, m)
        same = {}
        for h in found:
            if h["pattern"]:
                same.setdefault(round(h["d"], 2), []).append(h)
        for d, hs in same.items():
            findings.append(
                R.finding(
                    "INFO",
                    "print",
                    f"{len(hs)} identical d{d:.2f} holes: a vent / grill / dot pattern, not checked as fasteners",
                )
            )
            for h in hs:
                h.update(kind="pattern", size=None, cands=[])
                holes.append(h)
        mark_counterbores([h for h in found if h.get("kind") != "pattern"])
        for h in found:
            if h.get("kind") == "pattern":
                continue
            feat = next((k for k in known if np.linalg.norm(np.array(k["at"], float) - h["center"]) < 3.0), None)
            if feat:
                h.update(kind="known", size=None, cands=[])
                findings.append(
                    R.finding(
                        "INFO",
                        "insert",
                        f"d{h['d']:.2f} hole is the {feat.get('kind', 'known feature')} (manifest): "
                        f"{feat.get('note', '')}".rstrip(": "),
                        fmt_pt(h["center"]),
                    )
                )
                holes.append(h)
                continue
            if h.get("counterbore_for"):
                inner = h["counterbore_for"]
                h.update(kind="counterbore", size=None, cands=[])
                findings.append(
                    R.finding(
                        "INFO",
                        "insert",
                        f"counterbore d{h['d']:.2f} x {h['depth']:.1f} mm over a d{inner:.2f} hole (screw head seat)",
                        fmt_pt(h["center"]),
                    )
                )
                holes.append(h)
                continue
            kind, size, cands = R.classify_hole(h["d"], h["through"], h["depth"])
            h.update(
                kind=kind,
                size=size,
                cands=cands,
                axis_tilt_deg=R.tilt_deg(rm @ h["axis"]),
                where="{} axis ({:.2f}, {:.2f}, {:.2f})".format(fmt_pt(h["center"]), *h["axis"]),
            )
            if kind in ("insert", "tap", "clearance"):
                h["wall"] = hole_wall(m, h)
            hf = R.hole_findings(h, spec)
            findings += orient_dep([x for x in hf if "layer lines" in x["issue"] or "on its side" in x["issue"]])
            findings += [x for x in hf if not ("layer lines" in x["issue"] or "on its side" in x["issue"])]
            holes.append(h)
    return findings, holes


def finish_part(name, entry, findings, facts, shape, holes, mesh, m, o, rm, render_dir):
    for cp in entry.get("print_copies") or []:
        findings += check_copy(cp, facts["volume_cm3"], o["size"])

    result = {
        "name": name,
        "group": entry.get("group"),
        "facts": facts,
        "findings": findings,
        "loads": entry.get("loads", ""),
    }
    result["verdict"], result["counts"] = R.summarize(findings)
    result["_mr"] = m
    if render_dir and shape is not None:
        bb = mesh.BoundBox
        defl = max(0.05, math.sqrt(bb.XLength**2 + bb.YLength**2 + bb.ZLength**2) / 600)
        result["_mr"] = mesh_arrays(MeshPart.meshFromShape(Shape=shape, LinearDeflection=defl, AngularDeflection=0.5))
    result["_shape"], result["_holes"], result["_mesh"], result["_m"], result["_o"], result["_rm"] = (
        shape,
        holes,
        mesh,
        m,
        o,
        rm,
    )
    if render_dir:
        render_part(result, Path(render_dir))
    return result


def summarize_holes(holes):
    cnt = {}
    for h in holes:
        k = "{} {} d{:.2f}".format(h["size"] or "", h["kind"], h["d"])
        cnt[k.strip()] = cnt.get(k.strip(), 0) + 1
    return cnt


def check_copy(rel, vol_cm3, print_size):
    p = CAD / rel
    if not p.exists():
        return [R.finding("WARN", "print", f"print copy {rel} is listed but missing")]
    cm = Mesh.Mesh(str(p))
    out = []
    diff = abs(cm.Volume / 1000 - vol_cm3) / max(vol_cm3, 1e-6)
    if diff > 0.005:
        out.append(
            R.finding(
                "WARN",
                "print",
                f"print copy {rel} differs from the STEP by {100 * diff:.1f}% volume: stale export?",
                "",
                "re-export it from the current source",
            )
        )
    if cm.hasNonManifolds() or not cm.isSolid():
        out.append(R.finding("FAIL", "print", f"print copy {rel} is not watertight"))
    bb = cm.BoundBox
    if abs(bb.ZLength - print_size[2]) > 1.0:
        out.append(
            R.finding(
                "INFO",
                "print",
                f"print copy {rel} is {bb.ZLength:.0f} mm tall as saved, {print_size[2]:.0f} mm in the manifest's print "
                "orientation: lay it the manifest's way in the slicer",
            )
        )
    return out


# --------------------------------------------------------------------------------------------------
# assembly checks (per group, assembly frame)
# --------------------------------------------------------------------------------------------------
def reference_shapes(ref):
    if not ref:
        return {}
    d = App.openDocument(str(CAD / ref["file"]))
    try:
        want = set(ref.get("labels", []))
        return {o.Label: o.Shape.copy() for o in d.Objects if o.Label in want and hasattr(o, "Shape")}
    finally:
        App.closeDocument(d.Name)


def bbox_near(a, b, margin=1.0):
    a = a.BoundBox
    b = b.BoundBox
    return not (
        a.XMax + margin < b.XMin
        or b.XMax + margin < a.XMin
        or a.YMax + margin < b.YMin
        or b.YMax + margin < a.YMin
        or a.ZMax + margin < b.ZMin
        or b.ZMax + margin < a.ZMin
    )


def group_checks(gname, results, ginfo):
    parts = [r for r in results if r["_shape"] is not None]
    refs = reference_shapes((ginfo or {}).get("reference"))
    intended = {
        frozenset(c["pair"]): c.get("reason", "listed in manifest") for c in (ginfo or {}).get("intended_contacts", [])
    }
    out, facts = [], {"pairs": []}
    for i, a in enumerate(parts):
        for b in parts[i + 1 :]:
            sa, sb = a["_shape"], b["_shape"]
            if not bbox_near(sa, sb):
                continue
            vol = sa.common(sb).Volume
            small = min(sa.Volume, sb.Volume)
            pair = "{} / {}".format(a["name"], b["name"])
            why = intended.get(frozenset((a["name"], b["name"])))
            if vol > R.FRAME_MISMATCH_SHARE * small:
                out.append(
                    R.finding(
                        "INFO",
                        "assembly",
                        f"{pair} overlap {100 * vol / small:.0f}%: not saved in one assembly frame, fit not checked",
                    )
                )
                continue
            if vol > R.INTERFERENCE_MM3:
                out.append(
                    R.finding(
                        "INFO" if why else "FAIL",
                        "assembly",
                        f"{pair} collide by {vol:.1f} mm3 when assembled" + (f" (intended: {why})" if why else ""),
                        fmt_pt(tuple(sa.common(sb).BoundBox.Center)),
                        "add clearance (PLA 0.2 mm)",
                    )
                )
                continue
            gap = sa.distToShape(sb)[0]
            facts["pairs"].append({"pair": pair, "gap_mm": round(gap, 3)})
            if 1e-3 < gap < R.TIGHT_GAP - 0.005:
                out.append(
                    R.finding(
                        "INFO" if why else "WARN",
                        "assembly",
                        f"{pair} gap only {gap:.2f} mm" + (f" (intended: {why})" if why else ": binds in PLA"),
                        "",
                        "open to >= 0.2 mm sliding, 0.3+ for parts slid together",
                    )
                )
    for r in parts:
        for rn, rs in refs.items():
            if not bbox_near(r["_shape"], rs):
                continue
            vol = r["_shape"].common(rs).Volume
            if vol > R.INTERFERENCE_MM3:
                out.append(
                    R.finding(
                        "FAIL" if vol > 20 else "WARN",
                        "assembly",
                        "{} overlaps reference part {} by {:.1f} mm3".format(r["name"], rn, vol),
                        "",
                        "check the fit in the reference assembly",
                    )
                )
    # screw paths: a straight line out of each fastener hole's open end must reach free air
    meshes = {r["name"]: r["_m"] for r in parts}
    for rn, rs in refs.items():
        meshes[rn] = mesh_arrays(MeshPart.meshFromShape(Shape=rs, LinearDeflection=0.2, AngularDeflection=0.5))
    seq = (ginfo or {}).get("assembly") or []
    order = {st["part"]: k for k, st in enumerate(seq)}
    bench = {st["part"] for st in seq if st.get("bench_screws")}
    if seq:
        f, fa = sequence_checks(seq, parts, refs, intended)
        out += f
        facts["sequence"] = fa
    for r in parts:
        if r["name"] in bench:
            continue  # its screws go in on the bench, before it is fitted
        for h in r["_holes"]:
            if h["kind"] not in ("insert", "tap", "clearance"):
                continue
            ends = [(h["t0"], -1.0), (h["t1"], 1.0)]
            clear_any, opened, blockers = False, False, set()
            for (t, sgn), is_open in zip(ends, h["open"]):
                if not is_open:
                    continue
                opened = True
                start = h["foot"] + h["axis"] * (t + sgn * 0.5)
                hits = {
                    n
                    for n, mm in meshes.items()
                    # with an assembly order, only parts already fitted (or this one, or stock refs) can block
                    if (not order or n in refs or order.get(n, 1e9) <= order.get(r["name"], 1e9))
                    and (ray_hit(mm, start, h["axis"] * sgn)[0] or 1e9) < R.TOOL_REACH
                }
                if not hits:
                    clear_any = True
                    break
                blockers |= hits
            if opened and not clear_any:
                out.append(
                    R.finding(
                        "WARN",
                        "assembly",
                        f"no straight screw/tool path into {r['name']}'s {h['size']} {h['kind']} hole: "
                        f"{', '.join(sorted(blockers))} in line within {R.TOOL_REACH:.0f} mm",
                        h["where"],
                        "add an access hole, or change assembly order",
                    )
                )
    if not seq and len(parts) > 1:
        out.append(
            R.finding(
                "INFO",
                "assembly",
                "no assembly order in the manifest: slide-in paths not checked, screw access judged against every part",
                "",
                "add groups.<g>.assembly (part, insert direction, travel, bench_screws) from the script header",
            )
        )
    return out, facts


def sequence_checks(seq, parts, refs, intended):
    """Slide each part in along its insertion direction, in order, against everything fitted before it.

    Manifest: groups.<g>.assembly = [{part, insert: [dx, dy, dz] (direction of motion into place), travel: mm,
    bench_screws: bool}]. A detent bump passing a listed intended contact may overlap up to DETENT_PASS_MM3.
    """
    shapes = {r["name"]: r["_shape"] for r in parts}
    out, facts, fitted = [], [], list(refs)
    allshapes = dict(shapes)
    allshapes.update(refs)
    for step in seq:
        name = step["part"]
        if name not in shapes:
            out.append(R.finding("INFO", "assembly", f"assembly step names {name}, which is not in this group"))
            continue
        d = np.array(step.get("insert", [0, 0, 0]), dtype=float)
        travel = float(step.get("travel", 0))
        worst = {}
        if travel > 0 and np.linalg.norm(d) > 0:
            d /= np.linalg.norm(d)
            n = math.ceil(travel / max(2.0, travel / 40))
            for sdist in np.linspace(travel, 0.0, n + 1)[:-1]:  # the seated pose is the pair check's job
                moved = shapes[name].copy()
                moved.translate(V(*(-d * sdist)))
                for other in fitted:
                    os_ = allshapes[other]
                    if not bbox_near(moved, os_, 0):
                        continue
                    v = moved.common(os_).Volume
                    limit = R.DETENT_PASS_MM3 if frozenset((name, other)) in intended else R.INTERFERENCE_MM3
                    if v > limit and v > worst.get(other, (0, 0))[0]:
                        worst[other] = (v, float(sdist))
        for other, (v, sd) in worst.items():
            out.append(
                R.finding(
                    "FAIL",
                    "assembly",
                    f"{name} can't slide in along {list(np.round(d, 2))}: hits {other} ({v:.1f} mm3) "
                    f"{sd:.0f} mm before it is seated",
                    "",
                    "change the insertion path or order, or add clearance along it",
                )
            )
        facts.append({"part": name, "insert": step.get("insert"), "travel": travel, "clear": not worst})
        if not worst and travel > 0:
            out.append(
                R.finding("INFO", "assembly", f"{name} slides in clean along {step.get('insert')} over {travel:.0f} mm")
            )
        fitted.append(name)
    return out, facts


# --------------------------------------------------------------------------------------------------
# renders (for the visual reviewer)
# --------------------------------------------------------------------------------------------------
def _plot_mesh(ax, tri, colors, elev, azim, title):
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    ax.add_collection3d(Poly3DCollection(tri, facecolors=colors, edgecolors="none"))
    lo, hi = tri.reshape(-1, 3).min(axis=0), tri.reshape(-1, 3).max(axis=0)
    c, r = (lo + hi) / 2, (hi - lo).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r)
    ax.set_ylim(c[1] - r, c[1] + r)
    ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1))
    ax.set_proj_type("ortho")
    ax.view_init(elev=elev, azim=azim)
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_zlabel("z")


def _shade(nrm, base, light=(0.4, -0.5, 0.75)):
    li = np.array(light) / np.linalg.norm(light)
    k = 0.35 + 0.65 * np.clip(nrm @ li, 0, 1)
    return np.clip(np.array(base)[None, :] * k[:, None], 0, 1)


def render_part(res, out_dir):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir.mkdir(parents=True, exist_ok=True)
    m, o, rm = res["_mr"], res["_o"], res["_rm"]
    over_mask = orient(m, rm)["over_mask"]
    keep = np.arange(len(m["area"]))
    if len(keep) > 30000:
        keep = RNG.choice(len(keep), 30000, replace=False, p=m["area"] / m["area"].sum())
    tri = to_print(m["tri"][keep].reshape(-1, 3), rm, o["offset"]).reshape(-1, 3, 3)
    nrm = m["nrm"][keep] @ rm.T
    col = _shade(nrm, (0.75, 0.75, 0.78))
    col[over_mask[keep]] = _shade(nrm[over_mask[keep]], (0.9, 0.25, 0.2))
    fig = plt.figure(figsize=(10, 10))
    for k, (el, az, t) in enumerate([(25, -60, "iso"), (0, -90, "front (-y)"), (0, 0, "right (+x)"), (90, -90, "top")]):
        _plot_mesh(fig.add_subplot(2, 2, k + 1, projection="3d"), tri, col, el, az, t)
    fig.suptitle("{} in print orientation (red = overhang > 45 deg)".format(res["name"]), fontsize=11)
    fig.tight_layout()
    fig.savefig(out_dir / ("{}.png".format(res["name"])), dpi=80)
    plt.close(fig)
    # sections through fastener holes
    shape = res["_shape"]
    for n, h in enumerate([h for h in res["_holes"] if h["kind"] in ("insert", "tap", "bearing")][:6]):
        ax_ = h["axis"]
        ref = np.array([0, 0, 1.0]) if abs(ax_[2]) < 0.9 else np.array([1.0, 0, 0])
        nrm_p = np.cross(ax_, ref)
        nrm_p /= np.linalg.norm(nrm_p)
        wires = shape.slice(V(*nrm_p), float(np.dot(nrm_p, h["center"])))
        u = ax_
        v = np.cross(nrm_p, u)
        fig, ax = plt.subplots(figsize=(5, 5))
        win = max(15.0, h["d"] * 2.5)
        for w in wires:
            pts = np.array([tuple(p) for p in w.discretize(Deflection=0.05)]) - h["center"]
            ax.plot(pts @ v, pts @ u, "k-", lw=1)
        ax.set_xlim(-win, win)
        ax.set_ylim(-win, win)
        ax.set_aspect("equal")
        ax.grid(alpha=0.3)
        ax.set_title(
            f"{res['name']}: section through {h['size'] or ''} {h['kind']} hole d{h['d']:.2f}\n"
            "(vertical axis = hole axis)",
            fontsize=9,
        )
        fig.savefig(out_dir / f"{res['name']}_hole{n}.png", dpi=80)
        plt.close(fig)


def render_group(gname, results, out_dir):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    palette = [
        (0.85, 0.55, 0.2),
        (0.3, 0.55, 0.85),
        (0.4, 0.75, 0.4),
        (0.8, 0.4, 0.7),
        (0.9, 0.8, 0.3),
        (0.5, 0.5, 0.5),
        (0.3, 0.8, 0.8),
    ]
    tris, cols = [], []
    for k, r in enumerate(results):
        m = r["_mr"]
        keep = np.arange(len(m["area"]))
        if len(keep) > 12000:
            keep = RNG.choice(len(keep), 12000, replace=False, p=m["area"] / m["area"].sum())
        tris.append(m["tri"][keep])
        cols.append(_shade(m["nrm"][keep], palette[k % len(palette)]))
    tri, col = np.concatenate(tris), np.concatenate(cols)
    fig = plt.figure(figsize=(12, 6))
    for k, (el, az, t) in enumerate([(25, -60, "iso"), (20, 120, "back iso")]):
        _plot_mesh(fig.add_subplot(1, 2, k + 1, projection="3d"), tri, col, el, az, t)
    fig.suptitle(
        "group {} assembled: {}".format(
            gname,
            ", ".join(
                "{}={}".format(r["name"], ["orange", "blue", "green", "pink", "yellow", "grey", "cyan"][k % 7])
                for k, r in enumerate(results)
            ),
        ),
        fontsize=9,
    )
    fig.tight_layout()
    fig.savefig(out_dir / (f"group_{gname}.png"), dpi=80)
    plt.close(fig)


# --------------------------------------------------------------------------------------------------
# manifest
# --------------------------------------------------------------------------------------------------
class _ManifestDumper(yaml.SafeDumper):
    """No &id anchors; short number lists inline ([0, 90, 0])."""

    def ignore_aliases(self, data):
        return True


_ManifestDumper.add_representer(
    list,
    lambda d, v: d.represent_sequence(
        "tag:yaml.org,2002:seq", v, flow_style=all(isinstance(x, (int, float)) for x in v)
    ),
)


def load_manifest():
    if not MANIFEST.exists():
        return {"groups": {}, "parts": {}}
    data = yaml.safe_load(MANIFEST.read_text(encoding="utf-8")) or {}
    data.setdefault("groups", {})
    data.setdefault("parts", {})
    return data


def scan_files(scope):
    files = []
    for top in scope:
        for p in sorted((CAD / top).rglob("*")):
            if p.suffix.lower() not in (".step", ".stp", ".stl") or SKIP_DIRS & set(p.relative_to(CAD).parts):
                continue
            files.append(p)
    return files


def init_manifest(scope):
    data = load_manifest()
    known = {e["file"] for e in data["parts"].values()}
    known |= {c for e in data["parts"].values() for c in (e.get("print_copies") or [])}
    files = scan_files(scope)
    steps = {p.stem: p for p in files if p.suffix.lower() in (".step", ".stp")}
    added = []
    for p in files:
        rel = p.relative_to(CAD).as_posix()
        if rel in known:
            continue
        is_step = p.suffix.lower() in (".step", ".stp")
        base = p.stem.removesuffix("_print")
        if not is_step and base in steps:
            src = steps[base]
            if p.parent == src.parent and p.stem == src.stem:
                continue  # the plain export next to its STEP
            owner = next((k for k, e in data["parts"].items() if e["file"] == src.relative_to(CAD).as_posix()), None)
            if owner:
                data["parts"][owner].setdefault("print_copies", []).append(rel)
                added.append(rel)
                continue
            data.setdefault("_pending_copies", {}).setdefault(src.relative_to(CAD).as_posix(), []).append(rel)
            continue
        name = p.stem if p.stem not in data["parts"] else f"{p.parent.name}_{p.stem}"
        folder = p.parent.name if p.parent != CAD / scope[0] else "misc"
        group = folder + ("_tests" if "test" in p.stem else "")
        entry = {"file": rel, "group": group, "print_rotation": [0, 0, 0], "rotation_source": "guessed"}
        if p.stem.startswith("source_") or "draft" in p.stem:
            entry["skip"] = True
            entry["skip_reason"] = "reference/draft, not a print part (set skip: false to inspect)"
        data["parts"][name] = entry
        added.append(rel)
    pending = data.pop("_pending_copies", {})
    for src, copies in pending.items():
        owner = next(k for k, e in data["parts"].items() if e["file"] == src)
        data["parts"][owner].setdefault("print_copies", []).extend(copies)
    # orientation guesses for new entries, matching a print copy's height when there is one
    for name, e in data["parts"].items():
        # re-guess until the user confirms (sets rotation_source to anything not starting with "guessed")
        if not str(e.get("rotation_source", "")).startswith("guessed") or e.get("skip"):
            continue
        p = CAD / e["file"]
        axes = []
        if p.suffix.lower() in (".step", ".stp"):
            shape = Part.read(str(p))
            mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.2, AngularDeflection=0.5)
            for h in find_holes(shape, mesh_arrays(mesh)):
                if h["pattern"]:
                    continue
                if R.classify_hole(h["d"], h["through"], h["depth"])[0] in ("insert", "tap"):
                    axes.append(h["axis"])
        else:
            mesh = Mesh.Mesh(str(p))
        copy_z = None
        for c in e.get("print_copies") or []:
            if c.endswith("_print.stl"):
                copy_z = Mesh.Mesh(str(CAD / c)).BoundBox.ZLength
        e["print_rotation"] = guess_rotation(mesh_arrays(mesh), copy_z, axes)
        e["rotation_source"] = (
            "matched to print copy" if copy_z else "guessed (least support, inserts vertical) - CHECK"
        )
    header = (
        "# Print inspector manifest: one entry per printable part. Read by tools/print_inspect.py.\n"
        "#   file:            STEP (preferred: exact holes) or STL, relative to cad_parts/\n"
        "#   print_copies:    the STLs you actually slice (Design/, *_print.stl): checked for staleness\n"
        "#   print_rotation:  [rx, ry, rz] deg, X then Y then Z, from the file's frame to print orientation\n"
        "#   rotation_source: 'bambu studio auto-orient' = set by --bambu-orient (Bambu's best plane); 'guessed ...'\n"
        "#                    is re-guessed on every --init-manifest; write 'confirmed' to pin your own orientation\n"
        "#   group:           parts saved in one assembly frame; checked together for collisions and gaps\n"
        "#   inserts:         optional {M3: [hole_d, insert_len]} to check against your actual inserts\n"
        '#   loads:           optional plain words for the reviewer ("neck torque through the 6002Z")\n'
        "#   skip:            true for drafts / references\n"
        "#   features:        [{at: [x,y,z], kind, note}] holes that are not fasteners (mic seat, magnet pocket)\n"
        "# groups.<name>.reference: {file: FCStd, labels: [...]} stock parts to check the group against.\n"
        "# groups.<name>.intended_contacts: [{pair: [a, b], reason}] detents / end-stops reported as INFO\n"
        "# groups.<name>.assembly: ordered [{part, insert: [dx,dy,dz] motion into place, travel mm, bench_screws}]\n"
        "#   each part is slid in along insert over travel, against the parts fitted before it\n"
    )
    MANIFEST.write_text(header + yaml.dump(data, Dumper=_ManifestDumper, sort_keys=False, width=110), encoding="utf-8")
    print(f"manifest: {len(added)} entries added, {len(data['parts'])} parts total -> {MANIFEST}")


# --------------------------------------------------------------------------------------------------
# report
# --------------------------------------------------------------------------------------------------
def md_escape(s):
    return str(s).replace("|", "\\|")


def write_report(results, groups, path):
    now = time.strftime("%Y-%m-%d")
    lines = [
        "# Print inspection",
        "",
        "Generated {} by `tools/print_inspect.py` for {}, {:.1f} mm nozzle, {}. Rules: `tools/print_rules.py`.".format(
            now, R.PRINTER["name"], R.PRINTER["nozzle"], R.MATERIAL
        ),
        (
            "Coordinates are in each STEP's own frame (open it in FreeCAD to find them); `print z` is height "
            "above the bed in the manifest's print orientation."
        ),
        "",
        "## Summary",
        "",
        "| Part | Verdict | FAIL | WARN | Top issue |",
        "|---|---|---|---|---|",
    ]
    guessed = [r["name"] for r in results if str(r["facts"].get("rotation_source", "")).startswith("guessed")]
    if guessed:
        lines[lines.index("## Summary") : lines.index("## Summary")] = [
            (
                f"> **Print orientation is a guess for {len(guessed)} parts** ({', '.join(guessed)}). Overhang, "
                "first-layer, slender-feature, neck and insert-orientation findings depend on it: set the real "
                "`print_rotation` in `cad_parts/print_manifest.yaml` and mark it `rotation_source: confirmed`. "
                "Those findings carry a † below."
            ),
            "",
        ]
    order = {"FIX FIRST": 0, "CHECK": 1, "OK TO PRINT": 2}
    for r in sorted(results, key=lambda r: (order[r["verdict"]], r["name"])):
        top = next((f["issue"] for s in ("FAIL", "WARN") for f in r["findings"] if f["severity"] == s), "")
        lines.append(
            f"| {r['name']} | {r['verdict']} | {r['counts']['FAIL']} | {r['counts']['WARN']} | {md_escape(top[:110])} |"
        )
    for g, (gf, _) in groups.items():
        if gf:
            lines += ["", f"## Assembly: {g}", "", "| Sev | Issue | Where | Fix |", "|---|---|---|---|"]
            lines += [
                "| {} | {} | {} | {} |".format(
                    f["severity"], md_escape(f["issue"]), md_escape(f["where"]), md_escape(f["fix"])
                )
                for f in gf
            ]
    lines += ["", "## Parts"]
    for r in sorted(results, key=lambda r: r["name"]):
        fa = r["facts"]
        lines += [
            "",
            "### {}: {}".format(r["name"], r["verdict"]),
            "",
            "`{}` · print size {} mm · {} cm3 ({} g solid PLA) · rotation {} · walls median {} mm, 1st pct {} mm".format(
                fa["file"],
                " x ".join(str(s) for s in fa["print_size_mm"]),
                fa["volume_cm3"],
                fa["mass_g_solid"],
                fa["print_rotation"],
                fa.get("wall_median_mm", "?"),
                fa.get("wall_p1_mm", "?"),
            ),
        ]
        if fa.get("holes"):
            lines.append("Holes: " + ", ".join(f"{n}x {k}" for k, n in sorted(fa["holes"].items())))
        guessed_rot = str(fa.get("rotation_source", "")).startswith("guessed")
        main = [f for f in r["findings"] if f["severity"] != "INFO"]
        if main:
            lines += ["", "| Sev | Type | Issue | Where | Fix |", "|---|---|---|---|---|"]
            lines += [
                "| {} | {} | {} | {} | {} |".format(
                    f["severity"] + ("†" if f.get("orientation") and guessed_rot else ""),
                    f["category"],
                    md_escape(f["issue"]),
                    md_escape(f["where"]),
                    md_escape(f["fix"]),
                )
                for f in main
            ]
        info = [f for f in r["findings"] if f["severity"] == "INFO"]
        if info:
            lines += ["", f"<details><summary>{len(info)} notes</summary>", ""]
            lines += ["- {}{}".format(f["issue"], " ({})".format(f["where"]) if f["where"] else "") for f in info]
            lines += ["", "</details>"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def public(r):
    return {k: v for k, v in r.items() if not k.startswith("_")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parts", help="comma-separated part names (default: every non-skipped part)")
    ap.add_argument("--group", help="only parts in this group")
    ap.add_argument("--init-manifest", action="store_true", help="add new files in scope to the manifest and exit")
    ap.add_argument(
        "--bambu-orient",
        action="store_true",
        help="set print_rotation from Bambu Studio's auto-orient for unconfirmed parts (or --parts) and exit",
    )
    ap.add_argument("--scope", default=",".join(DEFAULT_SCOPE), help="cad_parts subfolders for --init-manifest")
    ap.add_argument("--render", metavar="DIR", help="write review renders (part views, hole sections, groups) here")
    ap.add_argument("--report", default=str(REPORT), help="markdown report path (default docs/print_inspection.md)")
    ap.add_argument("--json", metavar="FILE", help="also write facts and findings as JSON")
    ap.add_argument("--no-assembly", action="store_true", help="part checks only (print-check)")
    ap.add_argument(
        "--assembly-only",
        action="store_true",
        help="group checks only (assembly-check): collisions, gaps, slide-in paths, screw access",
    )
    ap.add_argument("--manifest", help="another manifest; its files resolve against its own folder (for tests)")
    args = ap.parse_args()

    global MANIFEST, CAD
    if args.manifest:
        MANIFEST = Path(args.manifest).resolve()
        CAD = MANIFEST.parent
    if args.init_manifest:
        init_manifest(args.scope.split(","))
        return 0
    if args.bambu_orient:
        bambu_orient_manifest(set(args.parts.split(",")) if args.parts else None)
        return 0
    data = load_manifest()
    if not data["parts"]:
        sys.exit("no manifest yet: run with --init-manifest first")
    want = set(args.parts.split(",")) if args.parts else None
    results = []
    for name, e in data["parts"].items():
        if (want and name not in want) or (not want and e.get("skip")) or (args.group and e.get("group") != args.group):
            continue
        print(f"inspecting {name} ...", flush=True)
        try:
            results.append(inspect_part(name, e, args.render, args.assembly_only))
        except Exception as exc:  # noqa: BLE001 - report and keep going: one broken file must not hide the rest
            import traceback

            traceback.print_exc()
            r = {
                "name": name,
                "group": e.get("group"),
                "facts": {
                    "file": e["file"],
                    "print_size_mm": [0, 0, 0],
                    "volume_cm3": 0,
                    "mass_g_solid": 0,
                    "print_rotation": e.get("print_rotation"),
                },
                "findings": [R.finding("FAIL", "print", f"inspector could not process this file: {exc}")],
                "_shape": None,
                "_holes": [],
            }
            r["verdict"], r["counts"] = R.summarize(r["findings"])
            results.append(r)
    if want and len(results) < len(want):
        print("unknown parts: {}".format(", ".join(sorted(want - {r["name"] for r in results}))))
    groups = {}
    if not args.no_assembly:
        by = {}
        for r in results:
            by.setdefault(r.get("group") or "-", []).append(r)
        for g, rs in by.items():
            ginfo = data["groups"].get(g)
            if rs:
                print(f"assembly group {g} ...", flush=True)
                groups[g] = group_checks(g, rs, ginfo)
                if args.render and len(rs) > 1:
                    render_group(g, [r for r in rs if "_mr" in r], Path(args.render))
    write_report(results, groups, Path(args.report))
    if args.json:
        Path(args.json).write_text(
            json.dumps(
                {
                    "parts": [public(r) for r in results],
                    "groups": {g: {"findings": f, "facts": fa} for g, (f, fa) in groups.items()},
                },
                indent=1,
                default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o),
            ),
            encoding="utf-8",
        )
    fails = sum(r["counts"]["FAIL"] for r in results) + sum(
        1 for f, _ in groups.values() for x in f if x["severity"] == "FAIL"
    )
    print(f"{chr(10)}{len(results)} parts: " + ", ".join(f"{r['name']} {r['verdict']}" for r in results))
    print(f"report -> {args.report}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
