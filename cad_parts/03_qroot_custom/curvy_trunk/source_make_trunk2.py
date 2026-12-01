"""Curvy trunk, one-piece shell with a sliding back plate (lifts straight up). Stock trunk_top stays inside.
Back: bulges outward left-to-right (curved in plan) and is rounded at its top and bottom edges; the plate carries no load.

Assembly order (no screwdriver is needed inside the trunk once the units slide in):
  bench: zip-tie the fan to fan_holder through the four corner holes.
         RB3 (kit CAD + user calliper, 2026-12-01): take the stock camera bracket off the vision mezzanine and the six M2.5 x 14 hex feet
         off the heatsink (they would go through the fan). Screw four M2.5 x 10 male-female hex standoffs into the four camera-bracket holes
         on the mezzanine, then fix rb3_bracket to them with four M2.5 x 5 screws from above (round d3.0 holes, no slots).
         Press the six short M3 heat-set inserts into the tabs on trunk_lower (from the wall side of each tab)
         Battery 2 (2026-12-01, front-right of the nose): battery2_cradle (source_make_battery2_cradle.py) down into trunk_lower's nose until
         its hooks click under the two front tongue tabs, then battery 2 (108 x 33 x 25, upright) down into the cradle, 2 mm foam on its
         front face, leads out of the top and over to y 28..36 for the run back over the servos.
  1. trunk_lower up from below with battery 2 riding in it (path checked clear for 220 mm), legs through the two side notches, four M3
     screws from underneath into the skeleton part trunk_bottom
  2. trunk_upper down from above onto the seam lip, six M3 screws sideways through its wall into the tab inserts. M3 x 5 mm at most: the insert pocket is
     3.2 mm deep and blind (0.8 mm floor), and the rear tabs are 0.75 mm from the battery. Inserts: M3 x 3 mm.
  3. back plate off: fan_holder in on its two wall rails, then rb3_bracket onto the stock tongue, then custom_board_tunnel on the right-wall rail
  4. battery 1 in from the back onto its floor runners (it stops the RB3 sliding back), plug in, lower the back plate until it clicks
     (its rib holds the battery forward)
The d6.3 x 5.5 pocket inside the front wall of trunk_upper is the microphone seat (6 mm capsule), not an insert."""
import sys, os, itertools
sys.path.append(r"C:\Program Files\FreeCAD 1.1\bin")
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import FreeCAD as App, Part, Mesh
import make_trunk as mt
V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
WALL, MID, FRONT = mt.WALL, mt.MID, mt.FRONT
# floor lifted 9.5 mm: its inside face is 1.1 mm under the skeleton part trunk_bottom (underside at z -23.9), on four low bosses
MID = (MID[0], -27.5, MID[2], MID[3], MID[4])
FRONT = [(30.0, 57.5, -27.5, 111.0, 30.0, 14.0), (38.0, 57.5, -27.5, 111.0, 30.0, 14.0), (47.0, 54.0, -23.0, 108.0, 30.0, 16.0), (52.0, 42.0, -13.0, 96.0, 26.0, 18.0)]
XR, BULGE, EDGE_R = -160.0, 9.0, 12.0          # rear at the sides, extra bulge at the centre, round on the top/bottom rear edges
X_P, Z_SILL, GAP = -150.0, -22.0, 0.25
Z_SPLIT = 51.0                                   # the shell is two halves, upper and lower, like the stock trunk          # plate: everything behind X_P and above Z_SILL
IN_Y, FLOOR_Z = MID[0] - WALL, MID[1] + WALL
RFIT = 0.25          # slot clearance in the sliders. fan_holder and custom_board_tunnel are ALREADY PRINTED with this: do not change it
RAIL_GROW = 0.08     # the printed sliders were a little loose, so the trunk rails are 0.08 mm bigger per side (net 0.17 mm per side)


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def skin(grow=0.0):
    def sec(s, dx=0.0):
        x, hw, z0, z1, rt, rb = s
        return mt.rrect(x + dx, hw + grow, z0 - grow, z1 + grow, max(rt + grow, 1.0), max(rb + grow, 1.0))
    f = [sec(s, grow if i == len(FRONT) - 1 else 0) for i, s in enumerate(FRONT)]
    front = Part.makeLoft(f, True, False)
    front.fix(1e-4, 1e-4, 1e-4)
    tube = Part.Face(sec((XR - 30.0,) + MID)).extrude(V(FRONT[0][0] - (XR - 30.0), 0, 0))
    s = max(tube.fuse(front).removeSplitter().Solids, key=lambda q: q.Volume)
    # the smooth front loft dips about 0.5 mm below the floor plane; trim it so the floor underside is the lowest flat face (it sits on the bed)
    s = max(s.cut(box(-400.0, 400.0, -300.0, 300.0, -400.0, MID[1] - grow)).Solids, key=lambda q: q.Volume)
    hw = MID[0] + grow + 2.0
    xr, xc = XR - grow, XR - BULGE - grow                       # rear at the side walls, rear at the centreline
    arc = Part.Arc(V(xr, -hw, 0), V(xc, 0, 0), V(xr, hw, 0)).toShape()
    w = Part.Wire([arc, Part.makeLine(V(xr, hw, 0), V(XR - 60, hw, 0)), Part.makeLine(V(XR - 60, hw, 0), V(XR - 60, -hw, 0)),
                   Part.makeLine(V(XR - 60, -hw, 0), V(xr, -hw, 0))])
    behind = Part.Face(w).extrude(V(0, 0, 400))
    behind.translate(V(0, 0, -200))
    s = max(s.cut(behind).removeSplitter().Solids, key=lambda q: q.Volume)
    try:                                                         # round the top and bottom rear edges
        rear = [f_ for f_ in s.Faces if f_.Surface.__class__.__name__ == "Cylinder" and f_.CenterOfMass.x < XR + 1 and abs(f_.Surface.Axis.z) > 0.99]
        edges = [e for e in rear[0].Edges if e.BoundBox.ZLength < 1.0]
        s2 = s.makeFillet(EDGE_R + grow, edges)
        if s2.isValid() and s2.Volume > 0.9 * s.Volume:
            s = s2
        else:
            print("rear edge round skipped (invalid)")
    except Exception as e:
        print("rear edge round skipped:", str(e)[:60])
    return s


def prof(grow=0.0):
    s_, h_, f_ = 3.0 + grow, 5.0 + grow, 6.0 - grow
    return [(-s_, -0.6), (s_, -0.6), (s_, f_), (h_, f_ + (h_ - s_)), (h_, 10.0 + grow), (-h_, 10.0 + grow), (-h_, f_ + (h_ - s_)), (-s_, f_)]


def rail_solid(kind, a, b, xa, xb, grow=0.0):
    if kind == "up":
        pts = [V(xa, a + u, b + v) for u, v in prof(grow)]
        bump = V(xa + 5.0, a, b + 10.0 + 0.4 - 1.2)
    elif kind == "down":                                         # hangs from the roof: b is the roof's inside height
        pts = [V(xa, a + u, b - v) for u, v in prof(grow)]
        bump = V(xa + 5.0, a, b - (10.0 + 0.4 - 1.2))
    else:
        pts = [V(xa, a * (IN_Y - v), b + u) for u, v in prof(grow)]
        bump = V(xa + 5.0, a * (IN_Y - (10.0 + 0.4 - 1.2)), b)
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(xb - xa, 0, 0)).fuse(Part.makeSphere(1.2 + grow, bump))


def rail(kind, a, b, xa, xb):
    if kind == "up":
        stop = box(xb, xb + 2.0, a - 8.0, a + 8.0, b - 0.6, b + 12.0)
    elif kind == "down":
        stop = box(xb, xb + 2.0, a - 8.0, a + 8.0, b - 12.0, b + 0.6)
    else:
        stop = box(xb, xb + 2.0, min(a * IN_Y, a * (IN_Y - 12.0)), max(a * IN_Y, a * (IN_Y - 12.0)), b - 6.0, b + 6.0)
    return rail_solid(kind, a, b, xa, xb, RAIL_GROW).fuse(stop)


def channel(kind, a, b, xa, xb):
    return rail_solid(kind, a, b, xa - 1.0, xb + 0.01, RFIT)


def prism(pts, vec):
    """Triangular gusset: extrude a closed polygon."""
    return Part.Face(Part.makePolygon(list(pts) + [pts[0]])).extrude(vec)


def vol(a, b):
    try:
        return a.common(b).Volume
    except Exception:
        return 0.0


if __name__ == "__main__":
    d = App.openDocument(mt.REF)
    objs = {o.Label: o.Shape for o in d.Objects if hasattr(o, "Shape") and not o.Shape.isNull()}
    outer, inner = skin(0.0), skin(-WALL)
    assert outer.isValid() and inner.isValid()
    shell = outer.cut(inner)
    nk = box(-74, 26, -25, 25, 95, 135)
    cuts = [nk.makeFillet(12.0, [e for e in nk.Edges if abs(e.BoundBox.ZLength - 40) < 0.01])]
    for sgn in (1, -1):
        w = box(-47.5, 10.5, 46.0 if sgn > 0 else -86.0, 86.0 if sgn > 0 else -46.0, -50, 50)
        cuts.append(w.makeFillet(14.0, [e for e in w.Edges if abs(e.BoundBox.YLength - 40) < 0.01 and e.BoundBox.ZMin > 40]))
    for dot in mt.dots(30.0, (-30.0, 30.0), (18.0, 84.0)):          # nudge the two dot rows next to the seam away from it: 1.4 mm webs, not 0.85
        dz_ = dot.BoundBox.Center.z - Z_SPLIT
        if 0.0 < dz_ < 2.5:
            dot.translate(V(0, 0, 0.6))
        elif -2.5 < dz_ <= 0.0:
            dot.translate(V(0, 0, -0.4))
        cuts.append(dot)
    for gy in range(-28, 21, 5):                                  # floor grille under the fan: 2.5 mm slots, 2.5 mm bars, one cross bar
        for xa, xb in ((-111.0, -84.0), (-81.0, -54.0)):
            cuts.append(box(xa, xb, gy, gy + 2.5, MID[1] - 3.0, MID[1] + 7.0))
    shell = max(shell.cut(Part.makeCompound(cuts)).Solids, key=lambda q: q.Volume)

    # --- back plate: everything behind X_P and above the sill; it lifts straight up ---
    # The plate also takes a hood: the roof and rounded top corners for HOOD mm in front of X_P, above Z_HOOD. Without it
    # the plate's hooks would run into the trunk's rounded top corners when the plate is lifted.
    HOOD, Z_HOOD = 9.0, 79.0
    zone = box(-300, X_P, -200, 200, Z_SILL, 300).fuse(box(-300, X_P + HOOD, -200, 200, Z_HOOD, 300))
    plate = shell.common(zone)
    body = shell.cut(zone)
    for g in (box(X_P - GAP, X_P + 0.01, -200, 200, Z_SILL - 1, Z_HOOD + GAP), box(X_P - GAP, X_P + HOOD + 0.01, -200, 200, Z_HOOD - 0.01, Z_HOOD + GAP),
              box(X_P + HOOD - GAP, X_P + HOOD + 0.01, -200, 200, Z_HOOD, 300), box(-300, X_P + 0.01, -200, 200, Z_SILL - 1, Z_SILL + GAP)):
        plate = plate.cut(g)
    lips, flanges = [], []
    for sgn in (1, -1):
        def yb(a, b):                                             # a y-range given as distances in from the side wall
            return sorted((sgn * (IN_Y - a), sgn * (IN_Y - b)))
        # on the plate: a web running forward inboard of the rib, with a hook that returns toward the wall in front of the rib
        y0, y1 = yb(2.6, 4.6)
        flanges.append(box(X_P - 3.0, X_P + 7.4, y0, y1, -12.0, 78.0))
        y0, y1 = yb(GAP, 4.6)
        flanges.append(box(X_P + 3.4, X_P + 7.4, y0, y1, -12.0, 78.0))
        y0, y1 = yb(-0.4, 4.6)
        flanges.append(box(X_P - 3.0, X_P - GAP, y0, y1, -12.0, 78.0))     # ties the web to the plate wall
        # on the body: a rib on the wall that the hook sits in front of (two segments, both clear of the custom board cradle)
        for z0, z1 in ((-22.0, 12.0), (53.0, 62.0)):
            y0, y1 = yb(-0.4, 2.2)
            lips.append(box(X_P + 0.6, X_P + 3.0, y0, y1, z0, z1))
    flanges.append(box(-175.0, -149.3, 34.0, 40.0, 20.0, 70.0).common(inner))     # rib on the plate: holds the upright battery forward when the plate is down
    plate = max(plate.fuse(flanges).removeSplitter().Solids, key=lambda q: q.Volume)
    ROOF_Z = MID[2] - WALL
    RAILS = {"custom board right": ("wall", -1, 73.0, -105.0, -75.0), "fan left": ("wall", 1, -7.2, -112.0, -82.0), "fan right": ("wall", -1, -7.2, -112.0, -82.0)}          # one rail, on the right wall
    # battery stands upright at the back on the left: two floor pads, an inboard guide rib and a front stop, all below the fan
    RUNNERS = [box(-149.0, -116.0, y0, y0 + 3.0, FLOOR_Z - 0.3, -21.8) for y0 in (28.0, 44.0)]
    RUNNERS += [box(-150.0, -114.2, 22.6, 24.6, FLOOR_Z - 0.3, -15.5), box(-115.7, -114.2, 22.6, 51.0, FLOOR_Z - 0.3, -15.5)]     # tops below the fan holder
    # click: a bump on each side wall drops into a dimple in the plate's hook when the plate is fully down
    CLICK = [V(X_P + 5.4, sgn * (IN_Y + 0.6), -9.0) for sgn in (1, -1)]     # near the hook's lower end: free after 5 mm of lift
    plate = plate.cut(Part.makeCompound([Part.makeSphere(1.55, c_) for c_ in CLICK]))
    # the four stock mounting points: screws from underneath into the skeleton part trunk_bottom (its underside is at z -23.9)
    MOUNTS = [(-29.0, -10.0), (-29.0, 10.0), (-9.0, -10.0), (-9.0, 10.0)]
    BOSSES = [Part.makeCylinder(5.5, -23.9 - (FLOOR_Z - 0.3), V(mx, my, FLOOR_Z - 0.3)) for mx, my in MOUNTS]          # 1.1 mm bosses up to the skeleton
    # microphone (6 mm dia, 5 mm thick): a ring on the inside of the front wall, behind one chest dot on the left, in the upper half
    MIC_Y, MIC_Z = 24.0, 18.0 + 15 * 4.0 * 0.8660254
    MIC = [Part.makeCylinder(5.2, 5.4, V(44.3, MIC_Y, MIC_Z), V(1, 0, 0))]
    body = body.fuse(lips + RUNNERS + BOSSES + MIC + [rail(*v) for v in RAILS.values()] + [Part.makeSphere(1.4, c_).common(box(-300, 300, -IN_Y, IN_Y, -300, 300)) for c_ in CLICK])
    body = max(body.removeSplitter().Solids, key=lambda q: q.Volume)
    body = body.cut(Part.makeCylinder(3.15, 5.55, V(44.2, MIC_Y, MIC_Z), V(1, 0, 0)))
    for mx, my in MOUNTS:
        body = body.cut(Part.makeCylinder(1.6, 12.0, V(mx, my, MID[1] - 1.0))).cut(Part.makeCylinder(3.25, 1.8, V(mx, my, MID[1] - 1.0)))
    body = max(body.Solids, key=lambda q: q.Volume)
    assert body.isValid() and plate.isValid()
    # --- two halves, joined by four tongues on the upper half that drop inside the lower half, one M3 screw through the wall into each ---
    top = max(body.common(box(-300, 300, -200, 200, Z_SPLIT, 300)).Solids, key=lambda q: q.Volume)
    bot = max(body.common(box(-300, 300, -200, 200, -300, Z_SPLIT)).Solids, key=lambda q: q.Volume)
    TONGUES = [(-132.0, -121.0), (-62.0, -51.0), (18.0, 30.0)]          # rear, middle (between the RB3 bracket and the leg opening), front
    # leg openings: open them right up to the seam, as the stock cover does. A closed top left a 1 mm strip that would snap,
    # and it would also stop the lower half going on from below with the legs already fitted. The upper half closes the opening.
    for sgn in (1, -1):
        bot = bot.cut(box(-47.5, 10.5, 46.0 if sgn > 0 else -86.0, 86.0 if sgn > 0 else -46.0, 30.0, Z_SPLIT + 1.0))
    bot = max(bot.Solids, key=lambda q: q.Volume)
    for x0, x1 in TONGUES:
        for sgn in (1, -1):
            # the tab now belongs to the LOWER half and rises inside the upper half, so nothing hangs below z 48:
            # the 104 mm wide RB3 and its bracket (top at 47.2) slide in underneath
            a, b = sorted((sgn * (IN_Y - GAP), sgn * (IN_Y - GAP - 4.0)))
            tg = box(x0, x1, a, b, Z_SPLIT - 0.01, Z_SPLIT + 8.0)          # 2.7 mm of plastic above the insert
            a, b = sorted((sgn * (IN_Y + 0.4), sgn * (IN_Y - GAP - 4.0)))
            tg = tg.fuse(box(x0, x1, a, b, Z_SPLIT - 3.0, Z_SPLIT))
            xm, zs = (x0 + x1) / 2, Z_SPLIT + 3.3
            tg = tg.cut(Part.makeCylinder(2.0, 3.3, V(xm, sgn * (IN_Y - GAP + 0.1), zs), V(0, -sgn, 0)))            # heat-set insert pocket
            bot = bot.fuse(tg)
            top = top.cut(Part.makeCylinder(1.7, 6.0, V(xm, sgn * (IN_Y - 1.0), zs), V(0, sgn, 0)))                  # screw hole through the wall
            top = top.cut(Part.makeCylinder(3.0, 2.0, V(xm, sgn * (MID[0] - 0.5), zs), V(0, sgn, 0)))                # recess for the screw head
    # --- seam lip: a band inside the lower half's side walls carries a lip that rises 3 mm inside the upper half's walls, so side
    # knocks go into the lip and the six screws only hold the halves shut. Broken at the leg openings and short of the back plate hooks.
    LIP_IN, LIP_GAP, LIP_H = 2.0, 0.2, 3.0
    SEGS = [(-140.0, -48.0), (17.5, 37.0)]
    STOPS = [(-142.0, -140.2), (-47.8, -46.0), (15.5, 17.3)]      # blocks on the upper half at the lip ends: fore-aft location
    zl = Z_SPLIT + LIP_H
    for sgn in (1, -1):
        yi, yw, yo = sgn * (IN_Y - LIP_IN), sgn * (IN_Y + 0.4), sgn * (IN_Y - LIP_GAP)
        for x0, x1 in SEGS:
            ln = V(x1 - x0, 0, 0)
            band = box(x0, x1, min(yi, yw), max(yi, yw), Z_SPLIT - 6.0, Z_SPLIT)
            band = band.fuse(prism([V(x0, yw, Z_SPLIT - 8.4), V(x0, yw, Z_SPLIT - 6.0), V(x0, yi, Z_SPLIT - 6.0)], ln))      # 45 deg underside, prints unsupported
            lp = box(x0, x1, min(yi, yo), max(yi, yo), Z_SPLIT - 0.01, zl)
            lp = lp.cut(prism([V(x0, yi - sgn * 0.05, zl + 0.05), V(x0, yi + sgn * 0.5, zl + 0.05), V(x0, yi - sgn * 0.05, zl - 0.5)], ln))    # lead-in chamfers
            lp = lp.cut(prism([V(x0, yo + sgn * 0.05, zl + 0.05), V(x0, yo - sgn * 0.5, zl + 0.05), V(x0, yo + sgn * 0.05, zl - 0.5)], ln))
            bot = bot.fuse(band).fuse(lp)
            # 0.5 mm fillet-like gusset at the lip's outer root (side knocks bend the lip there), and a 0.6 mm chamfer on the upper wall so it still seats
            bot = bot.fuse(prism([V(x0, yo - sgn * 0.05, Z_SPLIT - 0.05), V(x0, yo + sgn * 0.5, Z_SPLIT - 0.05), V(x0, yo - sgn * 0.05, Z_SPLIT + 0.5)], ln))
            top = top.cut(prism([V(x0, sgn * (IN_Y - 0.05), Z_SPLIT - 0.05), V(x0, sgn * (IN_Y + 0.6), Z_SPLIT - 0.05), V(x0, sgn * (IN_Y - 0.05), Z_SPLIT + 0.6)], ln))
        for x0, x1 in STOPS:
            st = box(x0, x1, min(yi, yw), max(yi, yw), Z_SPLIT, zl)
            st = st.fuse(prism([V(x0, yw, zl), V(x0, yw, zl + 2.4), V(x0, yi, zl)], V(x1 - x0, 0, 0)))
            top = top.fuse(st)
        for x0, x1 in TONGUES:                                     # the lip crosses the tabs, so open the insert pockets again
            bot = bot.cut(Part.makeCylinder(2.0, 3.3, V((x0 + x1) / 2, sgn * (IN_Y - GAP + 0.1), Z_SPLIT + 3.3), V(0, -sgn, 0)))
    top = max(top.removeSplitter().Solids, key=lambda q: q.Volume); bot = max(bot.removeSplitter().Solids, key=lambda q: q.Volume)
    assert top.isValid() and bot.isValid()
    body = Part.makeCompound([top, bot])

    tm = Mesh.Mesh(os.path.join(HERE, "trunk_top_cad.stl"))
    tsh = Part.Shape()
    tsh.makeShapeFromMesh(tm.Topology, 0.05)
    try:
        trunk_top = Part.makeSolid(tsh)
    except Exception:
        trunk_top = tsh
    # RB3 Gen 2 envelope from the real kit CAD (ROBOTICS_6490_INTENTION_230322__ASM, 2026-12-01), port edge to the back.
    # Kit -> trunk: x_t = y_k - 106.9 (includes a 2 mm forward shift to clear the battery), y_t = HC + 42.6 - x_k, z_t = z_k + 23.53.
    # Stack: heatsink (104 x 64, bottom z 4.03, 1.4 mm over the fan top at 2.6), boards + vision mezzanine (top z 35.1), 40-pin header on top.
    # It hangs from the bracket plate (underside z 45.1) on four 10 mm M2.5 standoffs in the mezzanine's camera-bracket holes.
    # Fan 60 x 60 x 15 under it; custom board 74.3 long into the trunk x 42 x 34, switch/XT face to the back; battery 108 long x 33 x 25.
    # HC = centreline of the board's hole pattern; HC 0 centres the 104 mm heatsink, 2.9 mm to each side wall.
    HC = 0.0
    rb3_ = box(-115.35, -51.35, HC - 52.0, HC + 52.0, 4.03, 10.53)                      # heatsink
    rb3_ = rb3_.fuse(box(-113.8, -51.5, HC - 50.0, HC + 50.0, 10.53, 35.1))            # boards + mezzanine
    rb3_ = rb3_.fuse(box(-60.0, -53.8, HC - 6.4, HC + 33.6, 35.1, 39.6))               # 40-pin header
    dev = {"rb3": rb3_.removeSplitter(), "fan": box(-112.8, -52.8, -30.0, 30.0, -12.4, 2.6),
           "battery": box(-149.0, -116.0, 25.0, 50.0, -21.8, 86.2), "board": box(-136.0, -61.7, -39.5, 2.5, 59.8, 93.8),
           "usb_plugs": box(-153.5, -108.5, HC - 40.4, HC + 25.1, 22.4, 32.8)}        # plugs in the back (port) edge, from the kit CAD
    # custom-board cover: a sleeve round the board, open at the back (switch + XT), wire window at the front, riding the roof rail
    c = box(-138.7, -61.7, -41.5, 4.5, 58.3, 104.3).cut(box(-140.0, -60.0, -40.0, 3.0, 59.8, 102.8))          # ALREADY PRINTED in this position relative to its slider block          # tunnel: 43 x 43 inside, 77 long, open both ends
    c = c.fuse(box(-105.0, -75.0, -52.4, -41.4, 66.0, 80.0))          # the slider block sits directly on the tunnel wall
    caps = {"cap_board": c.cut(channel(*RAILS["custom board right"])).removeSplitter()}
    # fan holder: an open frame the fan screws to (60 mm fan, 50 mm hole pitch), with a slider on each side wall rail
    fcx = (-112.8 - 52.8) / 2
    c = box(-113.5, -52.1, -42.5, 42.5, -14.9, -12.4).cut(Part.makeCylinder(28.0, 6.0, V(fcx, 0.0, -16.2)))
    for hx, hy in itertools.product((fcx - 25.0, fcx + 25.0), (-25.0, 25.0)):
        c = c.cut(Part.makeCylinder(2.15, 6.0, V(hx, hy, -16.2)))
    for sgn in (1, -1):
        a_, b_ = sorted((sgn * 42.0, sgn * 52.4))
        c = c.fuse(box(-112.0, -82.0, a_, b_, -14.9, -0.7))
        c = c.fuse(prism([V(-112.0, sgn * 42.1, -12.5), V(-112.0, sgn * 39.5, -12.5), V(-112.0, sgn * 42.1, -9.9)], V(30.0, 0, 0)))     # gusset at the wing foot
    caps["fan_tray"] = c.cut(channel(*RAILS["fan left"])).cut(channel(*RAILS["fan right"])).removeSplitter()
    # RB3 bracket: a flat plate over the board with a sleeve that slides onto the stock tongue from the back (stock part untouched).
    # The board hangs from the plate on four M2.5 x 10 male-female standoffs screwed into the vision mezzanine's camera-bracket holes
    # (the stock MIURA-CAMERA-BRACKET's holes). Hole positions from the real RB3 Gen 2 kit CAD (2026-12-01), mapped with the transform above:
    # kit (4.1, 18.5) / (81.1, 18.5), 77.0 apart -> NEAR row; kit (-4.1, -3.5) / (89.3, -3.5), 93.4 apart -> EAR row; rows 22.0 apart.
    # No screws lock it: an end wall stops it going forward and a tab on the plate rests against the battery, which is the last part in.
    # Tongue width 50 mm from the user's calliper (2026-12-01; the CAD sections give 50.2). The user cut the four screw heads off the
    # stock trunk_top because they fouled the slider; source_trunk_top_cad.stl still has them.
    TY, TZ0, TZ1 = 25.0, 47.8, 56.4                                   # tongue half width, underside, top (measured on the stock part)
    NEAR_X, EAR_X = -88.4, -110.4                                     # hole rows (kit y 18.5 and -3.5)
    plate_b = box(-114.5, -64.5, -52.0, 52.0, 45.1, 47.2).fuse(box(-115.8, -114.5, 27.0, 50.0, 45.1, 47.2))     # ear holes keep 2.6 mm wall behind
    # sleeve lips sit 0.3 mm above the tongue top and are 1.2 mm thick, which leaves 0.4 mm under the already-printed tunnel
    sleeve = box(-108.0, -68.0, -TY - 3.2, TY + 3.2, 45.1, TZ1 + 1.5).cut(box(-120, -60, -TY - 0.4, TY + 0.4, 47.2, TZ1 + 0.3)).cut(box(-120, -60, -TY + 3.0, TY - 3.0, TZ1 - 1, TZ1 + 3))
    endwall = box(-113.0, -109.4, -TY - 3.2, TY + 3.2, 45.1, TZ1 + 1.5)          # 3.6 mm thick: it is the forward stop, so a forward knock lands on it
    brk = plate_b.fuse(sleeve).fuse(endwall)
    brk = brk.fuse(box(-108.0, -68.0, TY - 3.0, TY + 3.2, TZ1 + 0.3, TZ1 + 2.3))     # left lip 2.0 mm thick: nothing sits above it (the tunnel is over the right lip only)
    for sgn in (1, -1):                                               # gussets where the sleeve cheeks meet the plate
        yo = sgn * (TY + 3.1)
        brk = brk.fuse(prism([V(-108.0, yo, 47.1), V(-108.0, yo + sgn * 2.5, 47.1), V(-108.0, yo, 49.6)], V(40.0, 0, 0)))
    for hx, sy in ((NEAR_X, HC + 38.5), (NEAR_X, HC - 38.5), (EAR_X, HC + 46.7), (EAR_X, HC - 46.7)):     # all four exact: round M2.5 clearance d3.0
        brk = brk.cut(Part.makeCylinder(1.5, 6.0, V(hx, sy, 43.0)))
    for zx in (-104.0, -74.0):                                        # zip-tie slots, as a fallback
        for zy in (33.0, -35.0):
            brk = brk.cut(box(zx, zx + 6.0, zy, zy + 2.0, 43.0, 49.0))
    caps["rb3_bracket"] = max(brk.removeSplitter().Solids, key=lambda q: q.Volume)
    for n, c in caps.items():
        assert c.isValid() and len(c.Solids) == 1, n
    skipn = set(mt.PANELS) | {"PrintedParts", "RobotReference", "InstalledHardware", "SelectionEnvelopes", "RB3MainAndInterposer", "OriginalHeatsink",
                              "Four12mmStandoffs", "TrunkTopInternalCarrier", "RetainedBNO055", "battery_pack_lid", "usb_c_charger", "power_switch", "bms"}
    fixed = {n: s for n, s in objs.items() if n not in skipn and not n.startswith("LiPo") and not n.startswith("D455")
             and s.BoundBox.XMax > -165 and s.BoundBox.XMin < 55 and s.BoundBox.ZMax > -40 and s.BoundBox.ZMin < 115 and abs(s.BoundBox.YMin) < 70}
    ob = outer.BoundBox
    print("trunk outside: %.0f long x %.0f wide x %.0f tall" % (ob.XLength, ob.YLength, ob.ZLength))
    print("body vs plate seated: %.3f mm3; stock trunk_top vs body %.1f, vs plate %.1f" % (vol(body, plate), vol(trunk_top, body), vol(trunk_top, plate)))
    print("upper half vs lower half: %.3f mm3" % vol(top, bot))
    bh = [f"{fn} {vol(body, fs):.1f}" for fn, fs in fixed.items() if body.BoundBox.intersect(fs.BoundBox) and vol(body, fs) > 0.5]
    print("shell vs the skeleton and servos: " + ("no overlap" if not bh else "HITS " + ", ".join(bh)))
    tb = objs["trunk_bottom"]
    for nm_, sa_, sb_ in (("body-plate", body, plate), ("body-trunk_bottom", body, tb)):
        try:
            for so_ in sa_.common(sb_).Solids:
                q = so_.BoundBox
                print("   %s overlap %.2f mm3 at x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % (nm_, so_.Volume, q.XMin, q.XMax, q.YMin, q.YMax, q.ZMin, q.ZMax))
        except Exception as e_:
            print("   diag failed", e_)
    print("trunk floor to trunk_bottom underside: %.2f mm; floor inside at z %.1f, outside at z %.1f" % (body.distToShape(tb)[0], FLOOR_Z, MID[1]))
    print("plate lifted (mm:overlap): " + "  ".join(f"{dz}:{vol(plate.translated(V(0, 0, dz)), body):.2f}" for dz in (5, 20, 40, 60, 80, 100, 110)))
    print("plate pulled straight back 3 mm: overlap %.1f mm3 (lips holding)" % vol(plate.translated(V(-3, 0, 0)), body))
    things = dict(dev)
    things.update(caps)
    for k_ in ("rb3", "rb3_bracket"):
        try:
            cm = things[k_].common(trunk_top)
            if cm.Volume > 0.01:
                bb = cm.BoundBox
                print("  %s meets stock trunk_top at x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % (k_, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
        except Exception as e:
            print("  overlap box failed", e)
    for n, s in things.items():
        hits = [f"{on} {vol(s, o):.0f}" for on, o in (("stock trunk_top", trunk_top), ("body", body), ("plate", plate)) if vol(s, o) > 0.5]
        hits += [f"{fn} {vol(s, fs):.0f}" for fn, fs in fixed.items() if s.BoundBox.intersect(fs.BoundBox) and vol(s, fs) > 0.5]
        hits += [f"{on} {vol(s, o):.0f}" for on, o in things.items() if on != n and vol(s, o) > 0.5]
        near = min(s.distToShape(body)[0], s.distToShape(plate)[0])
        print("  " + n + ": " + ("OK" if not hits else "HITS " + ", ".join(hits)) + "; nearest shell %.2f mm" % near)
    for mn, keys in (("custom board + cover", ["board", "cap_board"]), ("battery", ["battery"]),
                     ("RB3 + bracket", ["rb3", "rb3_bracket"]), ("fan + holder", ["fan", "fan_tray"])):
        parts_ = [things[k] for k in keys]
        m = Part.makeCompound(parts_)
        row = []
        for dx in (0, 5, 10, 20, 30, 45, 60, 80, 100, 120):
            mm = m.translated(V(-dx, 0, 0))
            oth = vol(mm, trunk_top) if mn != "RB3 + bracket" or dx == 0 else vol(dev["rb3"].translated(V(-dx, 0, 0)), trunk_top)
            for k, o in things.items():
                if k in keys or k == "usb_plugs" or (mn != "battery" and k == "battery"):     # the battery is last in, first out
                    continue
                oth += vol(mm, o)
            row.append(f"{dx}:{vol(mm, body):.1f}/{oth:.1f}")
        print("  " + mn + " pulled back, plate off (mm: shell / other parts): " + "  ".join(row))
    for n, s in list(dev.items()) + list(caps.items()) + [("trunk_front", bot), ("trunk_upper", top), ("trunk_door", plate)]:
        s.exportStep(os.path.join(HERE, n + ".step"))
