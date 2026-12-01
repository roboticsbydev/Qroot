"""battery2_cradle: holds battery 2 (3S LiPo, 108 x 33 x 25 mm, 178 g) upright in the front-right of trunk_lower's nose.

Pack (assembly frame, x forward, y left, z up, mm): x 21.5..46.5, y -36.5..-3.5, z -19..89. Battery 1 stays at the back-left
(x -149..-116, y 25..50) on the floor runners, held by the back plate's rib (source_make_trunk2.py).

trunk_lower and trunk_upper are ALREADY PRINTED: this script reads their STEP files and never changes them. The cradle fixes to
trunk_lower with NO new holes, only by existing features:
  BASE       sits flat on the floor (z -25.0), wall to wall (about 98 mm): flat to |y| 42.5, then 45 deg up into the floor's rounded
             bottom corners on BOTH sides (>= 0.5 mm off them), so it is centred in the floor trough; the front chamfer clears the rising nose floor.
  ARM_R/L    one upright arm per side, inboard of the existing front tongue tab of trunk_lower (the tab the upper-half screw goes into,
             x 18..30, z 48..59, inner face y -/+50.8). TAB_PRONGS: a fin behind the tab (x 15.8..17.7) and one in front of it
             (x 30.3..33.0) straddle it with 0.3 mm each side: the tab locks the cradle fore and aft.
             TAB_HOOK: a snap hook under the tab (1.5 mm proud of the arm, 1.0 mm engaged under the tab's flat underside at z 48,
             0.3 mm vertical play). It holds the cradle down while trunk_lower is carried and lifted. The arm is a free 2.4 mm
             cantilever from the base, so the hook rides in on its 50 deg underside and releases by pushing the arm top (z 58.5) inboard.
  In service everything is also boxed in: skeleton behind (stock trunk_top x 16.8 / trunk_bottom x 15.6, 1.0 mm from BACK_WALL),
  trunk_upper's nose and roof in front and above (pack 3.0 mm), floor below.
Pack retention in the cradle: BACK_WALL, two SIDE_WALLs, two FRONT_LIPS round the pack's front vertical edges, the base under it, and
  CRUSH_RIBS (4 vertical half-round ribs, 0.25 mm interference per side). The top is open: the pack goes in from above.
Fall path: a forward fall loads the pack into the FRONT_LIPS -> side walls -> base + arms -> the two tabs and the floor, not the nose
  (lips 0.5 mm off the nose). The pack face between the lips (y -34..-6) takes a 2 mm foam pad (1.0 mm left to the nose; 3 mm foam just
  touches it). A backward fall loads BACK_WALL onto the skeleton face (stock trunk_top 1.0 mm, trunk_bottom 1.4 mm).
Leads: out of the pack's top end, through the open top (back wall and side walls stop at z 72 / 60, the pack top is z 89).
  12 V lead to the RB3 over the servos at y 28..36, z 88..98; XT + balance leads for charging in place follow it back to the door.
Print: as assembled, base down (manifest print_rotation [0, 0, 0]); all walls, arms and prongs vertical, the base's under-pack slots are
  45 deg peaked slots, the hook's, prongs' and pad's undersides are 50 deg. No supports.
No inserts, no screws.

Assembly (bench, trunk_lower in the hand, not on the robot):
  1. cradle down into trunk_lower's nose (travel about 15 mm over the tab tops): the hooks click under the two front tabs.
  2. battery 2 down into the cradle from above (108 mm, past the crush ribs), 2 mm foam on its front face; leads up and out the top.
  3. trunk_lower up from below onto the skeleton with the pack riding in it (checked clear for 220 mm below), screws from underneath.
  4. internals, trunk_upper from above, head last.
"""
import sys, os
sys.path.append(r"C:\Program Files\FreeCAD 1.1\bin")
import FreeCAD as App, Part, Mesh, MeshPart
V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "..", "..", "04_reference_assembly", "jero_rb3_d455_lipo_design_reference.FCStd")

PACK = (21.5, 46.5, -36.5, -3.5, -19.0, 89.0)
CLR = 0.5                                  # pack tolerance, each side
FLOOR_Z = -25.0                            # trunk_lower floor, inside face (flat for x <= 38)
WALL = 2.0
X_BACK = 17.8                              # back face of BACK_WALL: 1.0 mm from stock trunk_top (x 16.8), 1.4 from trunk_bottom (x 15.6)
TAB = (18.0, 30.0, 48.0, 59.0, 50.8)       # trunk_lower front tongue tab: x0, x1, z underside, z top, inner face |y|
ARM_T, ARM_GAP = 2.4, 0.5                  # arm thickness, gap from the tab's inner face
PRONG_GAP, PRONG_OUT = 0.3, 2.2            # prong to tab x faces; prongs reach |y| 52.5 (band inner face is 53.0)
HOOK_OUT, HOOK_TOP = 1.5, 47.7             # hook proud of the arm face; hook top 0.3 under the tab underside
STEEP = 1.2                                # undersides rise 1.2 per 1 out (50 deg from the bed): clear of the 45 deg overhang limit


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def yz_prism(pts, x0, x1):
    return Part.Face(Part.makePolygon([V(x0, y, z) for y, z in pts] + [V(x0, pts[0][0], pts[0][1])])).extrude(V(x1 - x0, 0, 0))


def xz_prism(pts, y0, y1):
    return Part.Face(Part.makePolygon([V(x, y0, z) for x, z in pts] + [V(pts[0][0], y0, pts[0][1])])).extrude(V(0, y1 - y0, 0))


def mirror_y(s):
    return s.mirror(V(0, 0, 0), V(0, 1, 0))


def make_cradle():
    cx0, cx1 = PACK[0] - CLR, PACK[1] + CLR             # cavity x 21.0..47.0
    cy0, cy1 = PACK[2] - CLR, PACK[3] + CLR             # cavity y -37.0..-3.0
    zb = PACK[4]                                       # pack sits on the base top, z -19
    # BASE: right block under the pack (6 mm) out to the right wall, thin left wing (3 mm) out to the left wall. The floor is flat to
    # |y| 43.5, then rounds up (R11.5 about |y| 43.5, z -13.5). The base is flat to |y| 42.5 and rises 45 deg into the rounds, >= 0.5 mm off them.
    right = yz_prism([(cy1 + WALL, FLOOR_Z), (-42.5, FLOOR_Z), (-48.5, zb), (cy1 + WALL, zb)], X_BACK, 44.0)
    left = yz_prism([(cy1, FLOOR_Z), (42.5, FLOOR_Z), (48.5, zb), (45.5, zb), (42.5, FLOOR_Z + 3.0), (cy1, FLOOR_Z + 3.0)], X_BACK, 41.0)
    base = right.fuse(left)
    # front: 45 deg chamfer from (x 37, floor) up, 1 mm over the floor where it starts to rise at x 38 (floor z -24.1 at x 41, -22.7 at x 44)
    base = base.cut(xz_prism([(36.0, FLOOR_Z - 1), (60.0, FLOOR_Z - 1), (60.0, FLOOR_Z + 24.0 - 1)], -60, 60))
    # BASE_SLOTS: lightening slots under the pack block, open to the floor, 6 wide with 45 deg peaked tops (no bridges), 2 mm ribs,
    # 2 mm skin over the peaks. They run y -41..-11 (the base is flat there); the left wing and the left side wall sit on y -3..-1.
    for ys in range(-41, -10, 8):
        base = base.cut(yz_prism([(ys, FLOOR_Z - 1), (ys + 6.0, FLOOR_Z - 1), (ys + 6.0, zb - 5.0), (ys + 3.0, zb - 2.0), (ys, zb - 5.0)], X_BACK + 2.0, 50.0))
    # BACK_WALL: 2.0 mm, plus BEARING_PAD (1.2 mm more, to X_BACK) where the skeleton faces it (stock trunk_top x 16.8 at z 46..74,
    # trunk_bottom x 15.6 at z 44, both y -20..+12): a backward fall puts the pack on the skeleton through the pad, 1.0 mm away.
    # BACK_WINDOWS: two 9 mm windows (10 mm post between) below the pad save weight (45 deg peaked tops, no bridges).
    BACK_WALL = box(cx0 - WALL, cx0, cy0 - WALL, cy1 + WALL, FLOOR_Z, 72.0)
    xw = cx0 - WALL + 0.01
    BACK_WALL = BACK_WALL.fuse(xz_prism([(X_BACK, FLOOR_Z), (xw, FLOOR_Z), (xw, zb + 3.2), (X_BACK, zb + 2.0)], cy0 - WALL, cy1 + WALL))   # foot, ties into the base
    BEARING_PAD = xz_prism([(X_BACK, 38.0 + 1.2 * STEEP), (xw, 38.0), (xw, 72.0), (X_BACK, 72.0)], -24.0, cy1 + WALL)                 # 50 deg underside
    BACK_WINDOWS = [yz_prism([(y0, -12.0), (y0 + 9.0, -12.0), (y0 + 9.0, 28.0), (y0 + 4.5, 32.5), (y0, 28.0)], X_BACK - 1, cx0 + 0.01) for y0 in (-33.0, -14.0)]
    BACK_WALL = BACK_WALL.fuse(BEARING_PAD).cut(BACK_WINDOWS)
    SIDE_WALLS = [box(X_BACK, cx1 + 2.0, cy0 - WALL, cy0, FLOOR_Z + 3.0, 60.0), box(X_BACK, cx1 + 2.0, cy1, cy1 + WALL, FLOOR_Z + 3.0, 60.0)]
    # FRONT_LIPS: 2.0 thick returns round the pack's front vertical edges, 3 mm over its face, from z -8 (the nose curves back below)
    LIP_T = 2.0
    FRONT_LIPS = [box(cx1, cx1 + LIP_T, cy0, cy0 + 3.0, -16.0, 60.0), box(cx1, cx1 + LIP_T, cy1 - 3.0, cy1, -16.0, 60.0)]
    # in front of the pack (x > 47) the lips and side walls end on a 45 deg underside from z -16: the nose floor curves up below it.
    # From x 40 back to the pack front the side walls stop at the base top (z -19), 1.4+ mm over the rising floor.
    walls_cut = xz_prism([(cx1, -16.0), (60.0, -3.0), (60.0, FLOOR_Z - 1), (cx1, FLOOR_Z - 1)], -60, 60).fuse(box(40.0, 60.0, -60, 60, FLOOR_Z - 1, zb))
    # ROOT_GUSSETS: 1.5 mm 45 deg gussets on the outer feet of the side walls (the inner feet are the pack's bottom edges)
    ROOT_GUSSETS = [yz_prism([(cy0 - WALL + 0.01, zb - 0.01), (cy0 - WALL - 1.5, zb - 0.01), (cy0 - WALL + 0.01, zb + 1.5)], X_BACK, 40.0),
                    yz_prism([(cy1 + WALL - 0.01, FLOOR_Z + 2.99), (cy1 + WALL + 1.5, FLOOR_Z + 2.99), (cy1 + WALL - 0.01, FLOOR_Z + 4.5)], X_BACK, 39.0)]
    c = base.fuse(BACK_WALL).fuse(SIDE_WALLS).fuse(FRONT_LIPS).fuse(ROOT_GUSSETS).cut(walls_cut)
    # 45 deg chamfer on the walls' top-front corners, so nothing catches trunk_upper going down
    c = c.cut(xz_prism([(cx1 + 2.0 - 4.0, 60.01), (cx1 + 2.01, 60.01), (cx1 + 2.01, 56.0)], -60, 60))
    # CRUSH_RIBS: two per side wall, 0.25 mm interference with the pack
    for rx in (28.0, 40.0):
        for ry, sg in ((cy0, 1), (cy1, -1)):
            rib = Part.makeCylinder(1.0, 52.0, V(rx, ry + sg * (0.75 - 1.0), -12.0))
            rib = rib.fuse(Part.makeCone(1.0, 0.0, 1.0, V(rx, ry + sg * (0.75 - 1.0), 40.0))).fuse(Part.makeCone(1.0, 0.0, 1.0, V(rx, ry + sg * (0.75 - 1.0), -12.0), V(0, 0, -1)))   # 45 deg ends
            c = c.fuse(rib)                                 # the half inside the wall just merges with it
    # ARM_R (and mirrored ARM_L): upright plate inboard of the tab, prongs either side of it, snap hook under it
    ya = TAB[4] - ARM_GAP                               # arm outer face |y| 50.3
    # the arm's back edge is at X_BACK below z 44 (the hip-yaw sweep passes behind it); only the top reaches back to the rear prong
    arm = box(X_BACK, TAB[1] + PRONG_GAP + 2.7, -ya, -ya + ARM_T, FLOOR_Z + 4.0, 58.5)
    xr = TAB[0] - PRONG_GAP - 1.9                       # x 15.8
    arm = arm.fuse(xz_prism([(xr, 46.0), (X_BACK + 0.01, 46.0 - (X_BACK + 0.01 - xr) * STEEP), (X_BACK + 0.01, 58.5), (xr, 58.5)], -ya, -ya + ARM_T))   # 50 deg underside
    # prongs: 50 deg undersides (print without support), full width on the tab's x faces from z 48.6 to the tab top
    prong = [(-ya + 0.01, 46.0), (-ya - PRONG_OUT, 46.0 + PRONG_OUT * STEEP), (-ya - PRONG_OUT, 58.5), (-ya + 0.01, 58.5)]
    TAB_PRONGS = [yz_prism(prong, xr, TAB[0] - PRONG_GAP), yz_prism(prong, TAB[1] + PRONG_GAP, TAB[1] + PRONG_GAP + 2.7)]
    # 2 mm 45 deg gusset at the arm's inner foot: the snap flexes the arm about its root
    ARM_GUSSET = yz_prism([(-ya + ARM_T - 0.01, zb - 0.01), (-ya + ARM_T + 2.0, zb - 0.01), (-ya + ARM_T - 0.01, zb + 2.0)], X_BACK, TAB[1] + PRONG_GAP + 2.7)
    yo = -ya - HOOK_OUT
    TAB_HOOK = yz_prism([(-ya + 0.01, HOOK_TOP), (yo, HOOK_TOP), (yo, HOOK_TOP - 1.5), (-ya + 0.01, HOOK_TOP - 1.5 - HOOK_OUT * STEEP)], TAB[0] + 2.0, TAB[1] - 2.0)
    arm = arm.fuse(TAB_PRONGS).fuse(TAB_HOOK).fuse(ARM_GUSSET)
    # the arm's foot carries the base's 45 deg bottom chamfer on out to the arm's outer face (z -17.2 at |y| 50.3): no flat underside,
    # and it stays inside the floor round (R11.5) with 3.8 mm to spare
    arm = arm.cut(yz_prism([(-42.5, FLOOR_Z), (-60.0, FLOOR_Z + 17.5), (-60.0, FLOOR_Z - 1), (-42.5, FLOOR_Z - 1)], X_BACK - 3, 40.0))
    # lead-in on the prongs' and hook's tops is not needed: they straddle the tab, only the hook rides on it
    c = c.fuse(arm).fuse(mirror_y(arm))
    c = max(c.removeSplitter().Solids, key=lambda q: q.Volume)
    assert c.isValid() and len(c.Solids) == 1
    return c


def load_world():
    W = {"lower": Part.read(os.path.join(HERE, "trunk_lower.step")), "upper": Part.read(os.path.join(HERE, "trunk_upper.step"))}
    tm = Mesh.Mesh(os.path.join(HERE, "source_trunk_top_cad.stl"))
    tsh = Part.Shape(); tsh.makeShapeFromMesh(tm.Topology, 0.05)
    try:
        W["trunk_top"] = Part.makeSolid(tsh)
    except Exception:
        W["trunk_top"] = tsh
    d = App.openDocument(REF)
    skip = {"body_front", "body_middle_bottom", "body_middle_top", "body_back", "PrintedParts", "RobotReference", "InstalledHardware",
            "SelectionEnvelopes", "RB3MainAndInterposer", "OriginalHeatsink", "Four12mmStandoffs", "TrunkTopInternalCarrier", "RetainedBNO055",
            "battery_pack_lid", "usb_c_charger", "power_switch", "bms"}
    fixed = {}
    for o in d.Objects:
        if not hasattr(o, "Shape") or o.Shape.isNull() or o.Shape.Volume < 1:
            continue
        n, s = o.Label, o.Shape
        if n in skip or n.startswith("LiPo") or n.startswith("D455"):
            continue
        b = s.BoundBox
        if b.XMax > -165 and b.XMin < 60 and b.ZMax > -40 and b.ZMin < 140 and abs(b.YMin) < 70:
            fixed[n] = s
    sweeps = []                                                 # same sweeps as the layout review
    for n, s in fixed.items():
        b = s.BoundBox
        if n != "trunk_bottom" and b.ZMax < 47.5 and b.XMin > -60 and b.XMax < 25 and abs(b.Center.y) > 12:
            sg = 1 if b.Center.y > 0 else -1
            sweeps += [("yaw:%+d:" % a + n, s.copy().rotated(V(-19, sg * 35, 0), V(0, 0, 1), a)) for a in range(-30, 31, 5) if a]
        if b.ZMin > 78 and abs(b.Center.y) < 30 and b.XMin > -20 and b.XMax < 30 and "_010" not in n:
            sweeps += [("neck:%+d:" % a + n, s.copy().rotated(V(1, 0, 90), V(0, 1, 0), a)) for a in range(-70, 26, 5) if a]
    W["fixed"], W["sweeps"] = fixed, sweeps
    return W


def dist(a, b):
    g = App.BoundBox(a.BoundBox); g.enlarge(15.0)
    if not g.intersect(b.BoundBox):
        return 99.0
    return a.distToShape(b)[0]


def vol(a, b):
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


if __name__ == "__main__":
    c = make_cradle()
    pack = box(*PACK)
    W = load_world()
    lower, upper = W["lower"], W["upper"]
    print("cradle: volume %.1f cm3, %.0f g solid PLA (1.24 g/cm3); bbox x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % (
        c.Volume / 1000, c.Volume / 1000 * 1.24, *[getattr(c.BoundBox, k) for k in ("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax")]))
    print("cradle vs pack overlap %.2f mm3 (the crush ribs, intended)" % vol(c, pack))
    # trunk_lower: the hooks (and only the hooks) overlap the tab when seated? They must not: 0.3 mm under it
    print("cradle vs trunk_lower seated: overlap %.3f mm3" % vol(c, lower))
    no_floor = c.cut(box(-100, 100, -100, 100, FLOOR_Z - 5, FLOOR_Z + 0.5))
    print("cradle (bottom 0.5 mm, the floor contact, removed) to trunk_lower: %.2f mm" % no_floor.distToShape(lower)[0])
    for nm, region in (("base chamfers / floor corners", box(15, 50, -60, 60, -26, -18)), ("arms + prongs + hooks at the tabs", box(14, 35, -60, 60, 40, 60)),
                       ("front lips / walls to the nose", box(44, 52, -45, 5, -10, 61))):
        part = no_floor.common(region)
        print("   %s: %.2f mm" % (nm, part.distToShape(lower)[0]))
    print("cradle to trunk_upper %.2f, stock trunk_top %.2f, trunk_bottom %.2f" % (dist(c, upper), dist(c, W["trunk_top"]), dist(c, W["fixed"]["trunk_bottom"])))
    print("pack   to trunk_lower %.2f, trunk_upper %.2f, stock trunk_top %.2f, trunk_bottom %.2f" % (
        dist(pack, lower), dist(pack, upper), dist(pack, W["trunk_top"]), dist(pack, W["fixed"]["trunk_bottom"])))
    worst = {}
    for n, s in list(W["fixed"].items()) + W["sweeps"]:
        k = n
        for what, sh in (("cradle", c), ("pack", pack)):
            dd = dist(sh, s)
            if dd < worst.get((what, k), (99,))[0]:
                worst[(what, k)] = (dd,)
    for what in ("cradle", "pack"):
        near = sorted(((v[0], k[1]) for k, v in worst.items() if k[0] == what))[:6]
        print("%s nearest skeleton/servos/sweeps: %s" % (what, ", ".join("%s %.2f" % (n, d_) for d_, n in near)))
    for n, s in W["sweeps"]:
        dd = dist(c, s)
        if dd < 1.0:
            print("   sweep pose %s is %.2f mm from the cradle; the same pose already passes through printed trunk_lower by %.0f mm3" % (n, dd, vol(s, lower)))
    # hook engagement: the hook's footprint under the tab
    ya = TAB[4] - ARM_GAP
    print("hook: %.1f mm proud of the arm, %.1f mm under the tab (y %.1f..%.1f), %.1f mm under its underside" % (
        HOOK_OUT, HOOK_OUT - ARM_GAP, -TAB[4], -ya - HOOK_OUT, TAB[2] - HOOK_TOP))
    # bench: the cradle goes down into trunk_lower (only the hooks may ride over the tabs)
    hooks = box(TAB[0] + 1.9, TAB[1] - 1.9, -60, 60, 40, HOOK_TOP + 0.1)
    rows = []
    for dz in (0.5, 2, 4, 6, 8, 10, 11, 12, 14, 16, 20, 30, 60, 90):
        m = c.translated(V(0, 0, dz))
        rows.append("%g:%.1f/%.1f" % (dz, vol(m, lower), vol(m.cut(hooks.translated(V(0, 0, dz))), lower)))
    print("cradle lowered into trunk_lower (dz: overlap all / without the hooks): " + "  ".join(rows))
    # robot: trunk_lower with cradle + pack comes up from below, 220 mm, past the skeleton (and the sweeps' rest poses)
    obs = [("trunk_top", W["trunk_top"])] + list(W["fixed"].items())
    rows = []
    for dz in range(0, 221, 5):
        m = Part.makeCompound([c, pack]).translated(V(0, 0, -dz))
        hit = [(n, vol(m, s)) for n, s in obs if m.BoundBox.intersect(s.BoundBox)]
        hit = [(n, v) for n, v in hit if v > 0.01]
        if hit:
            rows.append("%d:%s" % (dz, ",".join("%s %.1f" % h for h in hit)))
    print("cradle + pack rising with trunk_lower, 220 mm: " + ("clear" if not rows else "HITS " + "  ".join(rows)))
    gaps = [(dist(c.translated(V(0, 0, -dz)), s), dz, n) for dz in range(0, 221, 10) for n, s in obs]
    print("cradle rising, min gap to the skeleton over the path: %.2f mm (dz %d, %s)" % min(gaps))
    # trunk_upper comes down from above, 30 mm
    print("trunk_upper lowered over the cradle + pack (dz: overlap): " + "  ".join(
        "%d:%.1f" % (dz, vol(upper.translated(V(0, 0, dz)), Part.makeCompound([c, pack]))) for dz in (0, 2, 5, 10, 20, 30)))
    # leads: 12 V crossing over the pack top to the servo channel
    for nm, b in (("leads over the pack top, x 22..46 y -36..36 z 89..97", box(22, 46, -36, 36, 89, 97)),):
        hits = [("%s %.2f" % (n, dist(b, s))) for n, s in [("upper", upper), ("trunk_top", W["trunk_top"])] + list(W["fixed"].items()) + W["sweeps"] if dist(b, s) < 0.5]
        print(nm + ": " + ("clear (>= 0.5 mm)" if not hits else ", ".join(hits[:6])))
    c.exportStep(os.path.join(HERE, "battery2_cradle.step"))
    MeshPart.meshFromShape(Shape=c, LinearDeflection=0.05, AngularDeflection=0.3, Relative=False).write(os.path.join(HERE, "battery2_cradle.stl"))
    print("exported battery2_cradle.step / .stl")
