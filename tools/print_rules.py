"""Print-inspection rules for Qroot parts: thresholds, hole classification, severity logic.

Pure Python (no FreeCAD), so the rules are unit-tested under the normal venv and shared by
tools/print_inspect.py, which runs on FreeCAD's bundled Python.

Fastener and insert numbers follow the 3d-print-designer skill's pattern-fasteners.md
(github.com/wilsonwaters/3d-printing, MIT) and the CNC Kitchen / Ruthex insert datasheets.
"""

import math

# --- printer and material (Bambu A1, 0.4 nozzle, PLA) -------------------------------------------
PRINTER = {"name": "Bambu A1", "bed": (256.0, 256.0, 256.0), "nozzle": 0.4}
MATERIAL = "PLA"
EXTRUSION_W = PRINTER["nozzle"] * 1.125  # 0.45 mm line

WALL_FAIL = 1.2  # < this: under 3 lines, breaks or prints with gaps
WALL_WARN = 1.8  # < this: under 4 lines; fine for covers, weak where load passes
THIN_AREA_FAIL = 20.0
WEDGE_COS = -0.99  # opposite faces less parallel than ~8 deg: a tapering knife edge, not a wall  # mm2 of wall under WALL_FAIL before it is a FAIL rather than a WARN
OVERHANG_DEG = 45.0
OVERHANG_WARN_MM2 = 100.0
CEILING_WARN_MM2 = 150.0
FIRST_LAYER_MIN_CM2 = 3.0  # whole contact patch below this, on a part taller than 30 mm: may lift
ISLAND_MIN_CM2 = 1.0  # a separate first-layer island smaller than this can lift
SLENDER_AREA_MM2 = 20.0  # a vertical feature slimmer than this in every layer ...
SLENDER_HEIGHT = 5.0  # ... for at least this tall snaps across its layer lines
NECK_RATIO = 0.30  # cross-section drops below this share of the median, then grows again
INTERFERENCE_MM3 = 0.5
DETENT_PASS_MM3 = 5.0  # a click bump riding over its dimple on the way in (listed intended contacts)
TIGHT_GAP = 0.2  # mm: a sliding/assembly gap under this binds in PLA
FRAME_MISMATCH_SHARE = 0.20  # two parts overlap more than this share: they are not in one frame
TOOL_REACH = 60.0  # mm of straight tool path checked out of every screw hole
TOOL_RADIUS = 2.0  # mm: a #1 Phillips / 2.5 mm hex key shaft

# --- fasteners ----------------------------------------------------------------------------------
# (size, min diameter, max diameter) of the drawn hole, in priority order within a kind
INSERT_HOLES = [("M2", 3.0, 3.35), ("M2.5", 3.4, 3.75), ("M3", 3.8, 4.4), ("M4", 5.4, 5.8), ("M5", 6.2, 6.6)]
INSERT_MIN_LEN = {"M2": 3.0, "M2.5": 4.0, "M3": 4.0, "M4": 5.0, "M5": 6.0}  # shortest common insert
CLEARANCE_HOLES = [("M2", 2.2, 2.6), ("M2.5", 2.7, 3.0), ("M3", 3.1, 3.6), ("M4", 4.2, 4.7), ("M5", 5.2, 5.7)]
TAP_HOLES = [("M2", 1.5, 1.95), ("M2.5", 2.0, 2.2), ("M3", 2.4, 2.9)]
BEARINGS = {"6002Z": {"od": 32.0, "id": 15.0, "w": 9.0}, "608": {"od": 22.0, "id": 8.0, "w": 7.0}}

COUNTERBORE_MAX_D = 12.0  # mm: screw-head seats up to M6; wider steps are seats/shoulders
BORE_MIN_DEPTH = 20.0  # mm: a through hole in the insert range longer than this is a channel, not an insert
PATTERN_MIN_COUNT = 20  # this many identical holes is a pattern (vents, speaker grill, dot field) ...
PATTERN_MIN_COUNT_SMALL = 10  # ... or this many when they are smaller than 3 mm

SEVERITIES = ("FAIL", "WARN", "INFO")
CATEGORIES = ("break", "insert", "assembly", "print")


def finding(severity, category, issue, where="", fix=""):
    assert severity in SEVERITIES, severity
    assert category in CATEGORIES, category
    return {"severity": severity, "category": category, "issue": issue, "where": where, "fix": fix}


def _match(table, d):
    return [size for size, lo, hi in table if lo <= d <= hi]


def classify_hole(d, through, depth=None):
    """Return (kind, size, candidates) for a round hole of drawn diameter d (mm).

    kind is insert / clearance / tap / bearing / bore / other. A blind hole that fits an insert size is an
    insert; a through hole that fits a clearance size is a clearance hole. A through hole in the insert
    range longer than BORE_MIN_DEPTH is a bore (pin, rod or long-screw channel), not an insert. Candidates
    lists every reading, for the report, because some sizes overlap (3.2 mm is an M2 insert or an M3 clearance).
    """
    kind, size, cands = _classify(d, through)
    if kind == "insert" and through and depth is not None and depth > BORE_MIN_DEPTH:
        return "bore", None, cands
    return kind, size, cands


def is_pattern(count, d):
    """Many identical holes are a vent/grill/dot pattern, not fasteners."""
    return count >= PATTERN_MIN_COUNT or (count >= PATTERN_MIN_COUNT_SMALL and d < 3.0)


def _classify(d, through):
    cands = []
    for kind, table in (("insert", INSERT_HOLES), ("clearance", CLEARANCE_HOLES), ("tap", TAP_HOLES)):
        cands += [(kind, s) for s in _match(table, d)]
    for name, b in BEARINGS.items():
        if abs(d - b["od"]) <= 0.6:
            cands.append(("bearing", name))
    if not cands:
        return "other", None, []
    order = ("clearance", "insert", "tap", "bearing") if through else ("insert", "tap", "clearance", "bearing")
    for want in order:
        for kind, size in cands:
            if kind == want:
                return kind, size, cands
    return cands[0][0], cands[0][1], cands


def hole_findings(h, insert_spec=None):
    """Findings for one classified hole.

    h: dict with d, depth, through, kind, size, wall (min material around the hole, mm, or None),
    axis_tilt_deg (angle between the hole axis and print Z), where (text).
    insert_spec: optional {size: (hole_d, length)} from the manifest.
    """
    out = []
    d, kind, size, wall, where = h["d"], h["kind"], h["size"], h.get("wall"), h.get("where", "")
    horizontal = h.get("axis_tilt_deg", 0.0) > 30.0
    label = "{} {} hole d{:.2f}".format(size or "", kind, d)
    if kind == "insert":
        spec = (insert_spec or {}).get(size)
        need_len = spec[1] if spec else INSERT_MIN_LEN[size]
        need = need_len + (0.0 if h["through"] else 1.0)
        if h["depth"] + 1e-6 < need:
            out.append(
                finding(
                    "FAIL",
                    "insert",
                    "{} is {:.1f} mm deep; a {:.1f} mm {} insert needs {:.1f} mm{}".format(
                        label, h["depth"], need_len, size, need, "" if h["through"] else " (length + 1)"
                    ),
                    where,
                    "deepen the hole or use a shorter insert",
                )
            )
        if wall is not None:
            want = max(1.6, d / 2.0)
            if wall < WALL_FAIL:
                out.append(
                    finding(
                        "FAIL",
                        "insert",
                        f"{label} has only {wall:.1f} mm of plastic around it: the insert "
                        "will split the boss when pressed or loaded",
                        where,
                        "boss outer diameter >= 2x hole (%.1f mm)" % (2 * d),
                    )
                )
            elif wall < want:
                out.append(
                    finding(
                        "WARN",
                        "insert",
                        f"{label} has {wall:.1f} mm around it (want >= {want:.1f}, boss ~2x hole)",
                        where,
                        "thicken the boss; print 4+ walls here",
                    )
                )
        if horizontal:
            out.append(
                finding(
                    "WARN",
                    "insert",
                    f"{label} lies on its side when printed: the insert presses "
                    "across layer lines and pulls out more easily",
                    where,
                    "turn the hole vertical in print orientation, or use a captive nut",
                )
            )
        if spec and abs(spec[0] - d) > 0.15:
            out.append(
                finding(
                    "WARN",
                    "insert",
                    f"{label} does not match the listed insert hole {spec[0]:.2f} mm",
                    where,
                    "redraw to the insert datasheet",
                )
            )
    elif kind == "tap":
        if wall is not None and wall < 1.0:
            out.append(
                finding(
                    "FAIL",
                    "break",
                    f"{label} (self-tap) has {wall:.1f} mm wall: the screw will split it",
                    where,
                    "use a heat-set insert or a bigger boss",
                )
            )
        elif wall is not None and wall < 1.6:
            out.append(
                finding(
                    "WARN",
                    "break",
                    f"{label} (self-tap) has {wall:.1f} mm wall",
                    where,
                    "boss ~2.5x screw diameter, 4+ walls",
                )
            )
        if horizontal:
            out.append(
                finding(
                    "WARN",
                    "break",
                    f"{label} screws in across layer lines: it wedges the layers apart",
                    where,
                    "vertical hole or heat-set insert",
                )
            )
        out.append(
            finding(
                "INFO",
                "insert",
                f"{label}: self-tapping into PLA strips after a few re-assemblies",
                where,
                "heat-set insert if this joint is opened often",
            )
        )
    elif kind == "bearing":
        b = BEARINGS[size]
        delta = d - b["od"]
        if delta < 0:
            verdict, sev = "smaller than the bearing: it will not go in (PLA holes also print ~0.2 small)", "FAIL"
        elif delta < 0.1:
            verdict, sev = "press fit; expect to need force, PLA holes print ~0.2 small", "WARN"
        elif delta <= 0.35:
            verdict, sev = "snug slip fit", "INFO"
        else:
            verdict, sev = "loose: the bearing will rattle", "WARN"
        out.append(
            finding(
                sev,
                "assembly",
                "{} seat d{:.2f} vs OD {:.1f} ({:+.2f}): {}".format(size, d, b["od"], delta, verdict),
                where,
                "print the fit coupon first",
            )
        )
    elif kind == "clearance" and wall is not None and wall < 0.8:
        out.append(
            finding(
                "WARN", "break", f"{label} has {wall:.1f} mm around it", where, "move it in from the edge or add a boss"
            )
        )
    elif kind == "other" and 1.5 <= d <= 7.0:
        out.append(
            finding(
                "INFO",
                "insert",
                f"hole d{d:.2f} matches no standard screw, insert or bearing: what goes here?",
                where,
                "size it for its screw, or note it in the manifest",
            )
        )
    elif kind == "bore":
        out.append(
            finding(
                "INFO",
                "assembly",
                f"d{d:.2f} bore {h['depth']:.0f} mm long: pin / rod / long-screw channel",
                where,
                "check what passes through and its clearance (PLA prints holes ~0.2 small)",
            )
        )
    return out


def wall_findings(thin_fail_mm2, thin_warn_mm2, tmin, spots):
    out = []
    if thin_fail_mm2 > THIN_AREA_FAIL:
        out.append(
            finding(
                "FAIL",
                "break",
                f"about {thin_fail_mm2:.0f} mm2 of wall is under {WALL_FAIL:.1f} mm (thinnest ~{tmin:.2f} mm)",
                spots,
                f"thicken to >= {WALL_WARN:.1f} mm (4 lines) where it carries load",
            )
        )
    elif thin_fail_mm2 > 0 or thin_warn_mm2 > THIN_AREA_FAIL:
        out.append(
            finding(
                "WARN",
                "break",
                (
                    f"about {thin_fail_mm2:.0f} mm2 of wall under {WALL_FAIL:.1f} mm, "
                    if thin_fail_mm2 > 0
                    else f"no wall under {WALL_FAIL:.1f} mm; "
                )
                + f"{thin_warn_mm2:.0f} mm2 under {WALL_WARN:.1f} mm (under 4 lines, thinnest {tmin:.2f} mm)",
                spots,
                "fine for a cover; thicken anything that takes a screw or a fall",
            )
        )
    return out


def feather_findings(area_mm2, tmin, spots):
    """Knife edges: two faces meeting at a shallow angle, tapering below WALL_FAIL."""
    sev = "WARN" if area_mm2 > THIN_AREA_FAIL else "INFO"
    return [
        finding(
            sev,
            "print",
            f"about {area_mm2:.0f} mm2 of knife edge tapers below {WALL_FAIL:.1f} mm (down to {tmin:.2f} mm): "
            "prints ragged, curls and chips",
            spots,
            "blunt the edge to >= 0.8 mm flat or round it off",
        )
    ]


def overhang_findings(overhang_mm2, ceiling_mm2):
    out = []
    if overhang_mm2 > OVERHANG_WARN_MM2 or ceiling_mm2 > CEILING_WARN_MM2:
        out.append(
            finding(
                "WARN",
                "print",
                f"{overhang_mm2:.0f} mm2 overhang past {OVERHANG_DEG:.0f} deg, {ceiling_mm2:.0f} mm2 flat ceiling: needs "
                "supports in this orientation",
                "",
                "chamfer undersides to 45 deg, change orientation, or plan supports",
            )
        )
    elif overhang_mm2 > 0 or ceiling_mm2 > 0:
        out.append(
            finding(
                "INFO",
                "print",
                f"small overhang {overhang_mm2:.0f} mm2 / ceiling {ceiling_mm2:.0f} mm2 (short bridges are fine)",
            )
        )
    return out


def first_layer_findings(islands_cm2, height):
    out = []
    total = sum(islands_cm2)
    if not islands_cm2:
        out.append(
            finding(
                "FAIL", "print", "nothing touches the bed in this orientation", "", "fix print_rotation in the manifest"
            )
        )
        return out
    if total < FIRST_LAYER_MIN_CM2 and height > 30:
        out.append(
            finding(
                "WARN",
                "print",
                f"only {total:.1f} cm2 on the bed for a {height:.0f} mm tall part: may tip or lift",
                "",
                "brim, or a flatter orientation",
            )
        )
    small = [a for a in islands_cm2 if a < ISLAND_MIN_CM2]
    if small and len(islands_cm2) > 1:
        out.append(
            finding(
                "WARN",
                "print",
                f"{len(small)} tiny first-layer islands ({', '.join(f'{a:.2f}' for a in small[:5])} cm2) can lift",
                "",
                "brim, or join them to the main footprint",
            )
        )
    return out


def tilt_deg(axis):
    """Angle between a direction and Z, 0..90 deg."""
    n = math.sqrt(sum(c * c for c in axis)) or 1.0
    return math.degrees(math.acos(min(1.0, abs(axis[2]) / n)))


def summarize(findings):
    counts = {s: 0 for s in SEVERITIES}
    for f in findings:
        counts[f["severity"]] += 1
    verdict = "FIX FIRST" if counts["FAIL"] else ("CHECK" if counts["WARN"] else "OK TO PRINT")
    return verdict, counts
