"""Curvy trunk CONCEPT for Jero: one smooth skin around the stock trunk's contents. Look study only."""
import sys, os, math, json
sys.path.append(r"C:\Program Files\FreeCAD 1.1\bin")
import FreeCAD as App, Part, MeshPart
V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
DEV = os.path.join(HERE, "..", "dev", "stl")
REF = r"D:\Projects\personal\Jero\cad_parts\04_reference_assembly\jero_rb3_d455_lipo_design_reference.FCStd"
WALL = 2.5
# (x, half width, z bottom, z top, top corner r, bottom corner r)
MID = (57.5, -37.0, 111.0, 30.0, 14.0)
BACK = [(-159.0, 30.0, 6.0, 90.0, 24.0, 18.0), (-151.0, 46.0, -12.0, 104.0, 28.0, 18.0), (-132.0, 55.0, -28.0, 109.5, 30.0, 16.0),
        (-112.0,) + MID, (-104.0,) + MID]
FRONT = [(30.0,) + MID, (38.0,) + MID, (47.0, 54.0, -31.0, 108.0, 30.0, 16.0), (52.0, 42.0, -16.0, 96.0, 26.0, 18.0)]
PANELS = ["body_front", "body_middle_bottom", "body_middle_top", "body_back"]


def rrect(x, hw, z0, z1, rt, rb):
    def pt(y, z): return V(x, y, z)
    def arc(cy, cz, r, a0, a1):
        am = math.radians((a0 + a1) / 2); a0, a1 = math.radians(a0), math.radians(a1)
        return Part.Arc(pt(cy + r * math.cos(a0), cz + r * math.sin(a0)), pt(cy + r * math.cos(am), cz + r * math.sin(am)),
                        pt(cy + r * math.cos(a1), cz + r * math.sin(a1))).toShape()
    return Part.Wire([
        Part.makeLine(pt(-hw + rb, z0), pt(hw - rb, z0)), arc(hw - rb, z0 + rb, rb, -90, 0),
        Part.makeLine(pt(hw, z0 + rb), pt(hw, z1 - rt)), arc(hw - rt, z1 - rt, rt, 0, 90),
        Part.makeLine(pt(hw - rt, z1), pt(-hw + rt, z1)), arc(-hw + rt, z1 - rt, rt, 90, 180),
        Part.makeLine(pt(-hw, z1 - rt), pt(-hw, z0 + rb)), arc(-hw + rb, z0 + rb, rb, 180, 270)])


def skin(grow=0.0):
    def sec(s, dx=0.0):
        x, hw, z0, z1, rt, rb = s
        return rrect(x + dx, hw + grow, z0 - grow, z1 + grow, max(rt + grow, 1.0), max(rb + grow, 1.0))
    b = [sec(s, -grow if i == 0 else 0) for i, s in enumerate(BACK)]
    f = [sec(s, grow if i == len(FRONT) - 1 else 0) for i, s in enumerate(FRONT)]
    back = Part.makeLoft(b, True, False); back.fix(1e-4, 1e-4, 1e-4)
    front = Part.makeLoft(f, True, False); front.fix(1e-4, 1e-4, 1e-4)
    mid = Part.Face(b[-1]).extrude(V(FRONT[0][0] - BACK[-1][0], 0, 0))
    s = back.fuse([mid, front]).removeSplitter()
    s = max(s.Solids, key=lambda q: q.Volume)
    for xe, r in ((BACK[0][0] - grow, 14.0 + grow), (FRONT[-1][0] + grow, 12.0 + grow)):     # soften the end caps
        cap = [f_ for f_ in s.Faces if abs(f_.CenterOfMass.x - xe) < 0.05 and f_.BoundBox.XLength < 0.01]
        try:
            s2 = s.makeFillet(r, cap[0].OuterWire.Edges)
            if s2.isValid() and s2.Volume > 0.9 * s.Volume: s = s2
            else: print("cap round skipped at", xe)
        except Exception as e:
            print("cap round failed at", xe, e)
    return s


def openings(stock, outer):
    """Carry the stock panels' big openings over: slice a thin slab just inside each flat stock face, the holes in
    that slab become cutters pushed out through the new skin."""
    bb = stock.BoundBox
    cuts = []
    faces = [("y", bb.YMax - 1.0, 1), ("y", bb.YMin + 1.0, -1), ("z", bb.ZMax - 1.0, 1), ("z", bb.ZMin + 1.0, -1), ("x", bb.XMin + 1.0, -1)]
    for ax, at, sgn in faces:
        n = {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[ax]
        wires = stock.slice(n, at)
        if not wires: continue
        wires = sorted(wires, key=lambda w: -w.BoundBox.DiagonalLength)
        outerw = wires[0]
        try: of = Part.Face(outerw)
        except Exception: continue
        for w in wires[1:]:
            try: hf = Part.Face(w)
            except Exception: continue
            if hf.Area < 150: continue                       # screw holes etc.
            if of.common(hf).Area < 0.9 * hf.Area: continue   # not a hole inside the wall outline
            pr = hf.extrude(n * (sgn * 30.0)); back_ = hf.extrude(n * (-sgn * 6.0))
            cuts.append(pr.fuse(back_))
            print(f"opening {ax}{'+' if sgn > 0 else '-'} area {hf.Area:.0f} bbox x {w.BoundBox.XMin:.0f}..{w.BoundBox.XMax:.0f} y {w.BoundBox.YMin:.0f}..{w.BoundBox.YMax:.0f} z {w.BoundBox.ZMin:.0f}..{w.BoundBox.ZMax:.0f}")
    return cuts


def dots(x0, yr, zr, pitch=4.0, d=1.6):
    out, row, z = [], 0, zr[0]
    while z <= zr[1]:
        y = yr[0] + (pitch / 2 if row % 2 else 0)
        while y <= yr[1]:
            # stadium-ish mask: rounded ends
            ry, rz = (yr[1] - yr[0]) / 2, (zr[1] - zr[0]) / 2
            cy, cz = (yr[0] + yr[1]) / 2, (zr[0] + zr[1]) / 2
            if abs((y - cy) / ry) ** 4 + abs((z - cz) / rz) ** 4 <= 1.0:
                out.append(Part.makeCylinder(d / 2, 30, V(x0, y, z), V(1, 0, 0)))
            y += pitch
        z += pitch * math.sqrt(3) / 2; row += 1
    return out


if __name__ == "__main__":
    d = App.openDocument(REF)
    objs = {o.Label: o.Shape for o in d.Objects if hasattr(o, "Shape") and not o.Shape.isNull()}
    stock = objs[PANELS[0]].fuse([objs[p] for p in PANELS[1:]])
    outer, inner = skin(0.0), skin(-WALL)
    assert outer.isValid() and inner.isValid()
    shell = outer.cut(inner)
    cuts = []
    # neck opening: same 100 x 50 window as the stock top panel, corners rounded
    nk = Part.makeBox(100, 50, 40, V(-74, -25, 95))
    cuts.append(nk.makeFillet(12.0, [e for e in nk.Edges if abs(e.BoundBox.ZLength - 40) < 0.01]))
    # hip windows: arch-topped, wrap under the bottom corner like the stock notch (stock: x -45..9, z up to 50, |y| > 47)
    for sgn in (1, -1):
        w = Part.makeBox(58, 40, 100, V(-47.5, 46.0 if sgn > 0 else -86.0, -50))
        w = w.makeFillet(14.0, [e for e in w.Edges if abs(e.BoundBox.YLength - 40) < 0.01 and e.BoundBox.ZMin > 40])
        cuts.append(w)
    shell = shell.cut(Part.makeCompound(cuts))
    # seam groove where the shell would split into a top and a bottom print (stock splits at z 51.1)
    groove = outer.cut(skin(-0.8)).common(Part.makeBox(400, 400, 0.8, V(-250, -200, 50.7)))
    shell = shell.cut(groove)
    dd = dots(30.0, (-30.0, 30.0), (18.0, 84.0))
    print("chest dots", len(dd))
    shell = shell.cut(Part.makeCompound(dd))
    shell = max(shell.Solids, key=lambda q: q.Volume)
    print("shell valid", shell.isValid(), "vol cm3", round(shell.Volume / 1000, 1), "stock panels cm3", round(stock.Volume / 1000, 1))
    # what does not fit inside the new inner skin?
    sb = stock.BoundBox
    skip = set(PANELS) | {"PrintedParts", "RobotReference", "InstalledHardware", "SelectionEnvelopes"}
    for n, s in objs.items():
        if n in skip: continue
        b = s.BoundBox
        if b.XMax < sb.XMin or b.XMin > sb.XMax or b.YMax < sb.YMin or b.YMin > sb.YMax or b.ZMax < sb.ZMin or b.ZMin > sb.ZMax: continue
        hit = s.common(shell).Volume
        if hit > 1.0: print(f"  HIT {n}: {hit:.0f} mm3 in the new wall")
    MeshPart.meshFromShape(Shape=shell, LinearDeflection=0.1, AngularDeflection=0.3).write(os.path.join(DEV, "trunk_curvy.stl"))
    shell.exportStep(os.path.join(HERE, "trunk_curvy_concept.step"))

    # ------------------------------------------------------------------------------------------------------------
    # Service layout (owner): the back slides off and clicks shut; battery 105 x 35 x 26 loads from the back onto a
    # shelf; RB3 + Pico live in one box under the shelf; XT connectors and cables lie beside the battery.
    DOOR_X = -104.0                      # split plane, at the start of the straight section so the door can slide straight back
    FIT, COLLAR_T, COLLAR_L = 0.25, 1.8, 8.0
    SHELF_Z, SHELF_T, SHELF_X1 = 10.0, 2.0, -43.0
    BAT = (105.0, 35.0, 26.0)            # x, y, z
    BOX = dict(x=(-123.0, -46.0), y=49.0, z=(-25.0, 6.0), wall=1.6)
    TAB_Z, WALL_Y = (30.0, 42.0), MID[0]
    big = lambda x0, x1: Part.makeBox(x1 - x0, 400, 400, V(x0, -200, -200))
    front, door = shell.common(big(DOOR_X, 200)), shell.common(big(-300, DOOR_X))
    front = max(front.Solids, key=lambda q: q.Volume); door = max(door.Solids, key=lambda q: q.Volume)
    c_out, c_in = skin(-WALL - FIT), skin(-WALL - FIT - COLLAR_T)
    collar = c_out.cut(c_in).common(big(DOOR_X - 2.0, DOOR_X + COLLAR_L))
    for sgn in (1, -1):                  # free a springy tab in the collar on each side
        y0 = sgn * (WALL_Y - WALL - 4.0)
        for z in (TAB_Z[0] - 2.0, TAB_Z[1]):
            collar = collar.cut(Part.makeBox(COLLAR_L + 1, 4.5, 2.0, V(DOOR_X, min(y0, y0 + sgn * 4.5), z)))
    root = skin(-WALL + 0.3).cut(c_in).common(big(DOOR_X - 3.0, DOOR_X))      # ties the collar to the door's wall (they are FIT apart)
    door = door.fuse([collar, root])
    yi = WALL_Y - WALL - FIT             # outer face of the collar / tab
    for sgn in (1, -1):
        tab = Part.makeBox(17.0, COLLAR_T, TAB_Z[1] - TAB_Z[0], V(DOOR_X, sgn * yi - (COLLAR_T if sgn > 0 else 0), TAB_Z[0]))
        pts = [V(DOOR_X + 16.0, sgn * yi, TAB_Z[0]), V(DOOR_X + 10.2, sgn * (yi + 2.0), TAB_Z[0]), V(DOOR_X + 10.2, sgn * yi, TAB_Z[0])]
        hook = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, TAB_Z[1] - TAB_Z[0]))
        door = door.fuse([tab, hook])
        win = Part.makeBox(7.4, 6.0, TAB_Z[1] - TAB_Z[0] + 1.0, V(DOOR_X + 9.8, sgn * (WALL_Y - 4.0) - (6.0 if sgn < 0 else 0) + (0 if sgn > 0 else 6.0) - (0 if sgn > 0 else 6.0), TAB_Z[0] - 0.5))
        win = Part.makeBox(7.4, 6.0, TAB_Z[1] - TAB_Z[0] + 1.0, V(DOOR_X + 9.8, (WALL_Y - 4.0) if sgn > 0 else (-WALL_Y - 2.0), TAB_Z[0] - 0.5))
        front = front.cut(win)           # the hook clicks into this window; press it in from outside to release
    door = max(door.removeSplitter().Solids, key=lambda q: q.Volume)
    # ------------------------------------------------------------------------------------------------------------
    # Modular layout: every unit carries a small cap with a channel and slides in from the back onto a standard rail
    # (10 wide x 10 tall: 6 mm stem, 45 degree flare to a 10 mm head), 30 mm long, click bump at the back, stop at the front.
    reach = skin(-WALL + 0.5)            # 0.5 mm into the wall so inside features bond to the shell
    RX = (-94.0, -64.0)                  # all rear rails: clear of the door collar (ends at x -96) and of the hip servos (x -54)
    RFIT = 0.25
    IN_Y, FLOOR_Z = MID[0] - WALL, MID[1] + WALL            # inner side wall y, inner floor z
    x0 = DOOR_X + COLLAR_L + 1.5
    shelf = Part.makeBox(SHELF_X1 - x0, 300, SHELF_T, V(x0, -150, SHELF_Z)).common(reach)

    def prof(grow=0.0):                  # (u across, v out of the surface)
        s_, h_, f_ = 3.0 + grow, 5.0 + grow, 6.0 - grow
        return [(-s_, -0.6), (s_, -0.6), (s_, f_), (h_, f_ + (h_ - s_)), (h_, 10.0 + grow), (-h_, 10.0 + grow), (-h_, f_ + (h_ - s_)), (-s_, f_)]

    def rail_solid(kind, a, b, grow=0.0, xa=RX[0], xb=RX[1]):
        """kind 'up': on a horizontal surface at z=b, centred y=a. kind 'wall': on the side wall sign a, centred z=b."""
        if kind == "up":
            pts = [V(xa, a + u, b + v) for u, v in prof(grow)]
            bump_at = V(xa + 6.0, a, b + 10.0 + 0.4 - 1.2)
        else:
            pts = [V(xa, a * (IN_Y - v), b + u) for u, v in prof(grow)]
            bump_at = V(xa + 6.0, a * (IN_Y - (10.0 + 0.4 - 1.2)), b)
        s_ = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(xb - xa, 0, 0))
        return s_.fuse(Part.makeSphere(1.2 + grow, bump_at))

    def rail(kind, a, b):                # rail + front stop, for the shell
        r_ = rail_solid(kind, a, b)
        if kind == "up":
            stop = Part.makeBox(2.0, 16.0, 12.6, V(RX[1], a - 8.0, b - 0.6))
        else:
            stop = Part.makeBox(2.0, 12.6, 16.0, V(RX[1], min(a * IN_Y, a * (IN_Y - 12.0)), b - 8.0))
        return r_.fuse(stop).common(reach.fuse(skin(-WALL - 0.01))) if kind != "up" else r_.fuse(stop)

    def channel(kind, a, b):             # what a cap must have cut into it
        return rail_solid(kind, a, b, RFIT, RX[0] - 1.0, RX[1] + 0.01)

    def box(x0_, x1_, y0_, y1_, z0_, z1_): return Part.makeBox(x1_ - x0_, y1_ - y0_, z1_ - z0_, V(x0_, y0_, z0_))

    # Layout 3 (owner): the stock trunk_top stays; the RB3 is SCREWED flat under its rear tongue (the board is the IMU
    # mount), fan below it; custom board + Pico on the floor rail; battery upright in the door space.
    RAILS = {"custom board": ("wall", 1, 71.0)}          # the custom board now rides above the stock tongue, on a side-wall rail
    front = front.fuse([rail(*v) for v in RAILS.values()])
    front = max(front.removeSplitter().Solids, key=lambda q: q.Volume)

    import Mesh
    tm = Mesh.Mesh(os.path.join(HERE, "trunk_top_cad.stl"))               # stock part, already in the CAD frame
    tsh = Part.Shape(); tsh.makeShapeFromMesh(tm.Topology, 0.05)
    try: trunk_top = Part.makeSolid(tsh)
    except Exception: trunk_top = tsh
    TONGUE_UNDER = 47.8                                                   # measured underside of the tongue
    rb3_top = 44.8                                                        # 0.3 under the lowest point of the stock part above the board (45.1)
    dev = {"rb3": box(-119.9, -57.5, -52.0, 52.0, rb3_top - 27.0, rb3_top),        # 104 x 62.4 x 27, long side across, USB edge to the back
           "fan": box(-118.7, -58.7, -30.0, 30.0, rb3_top - 40.0, rb3_top - 27.0),  # 60 x 60 x 13, under the board
           "battery": box(-147.0, -122.0, 0.0, 33.0, -10.0, 98.0),                  # 108 x 33 x 25, upright, in the door space, off to one side
           "board": box(-101.5, -59.5, -39.5, 39.5, 57.8, 91.8),                   # custom board + Pico: 79 across, 42 front-back, 34 tall, above the tongue
           "usb_plugs": box(-150.0, -119.9, -45.0, -8.0, rb3_top - 22.0, rb3_top - 6.0)}   # room behind the USB edge for plugs and cable bends
    c = box(RX[0], RX[1], -41.3, 41.3, 56.3, 75.0).cut(box(RX[0] - 1, RX[1] + 1, -39.8, 39.8, 57.8, 76.0))          # open-top cradle under the custom board
    c = c.fuse(box(RX[0], RX[1], 41.2, 53.0, 64.0, 78.0))                                                          # wing that rides the wall rail
    caps = {"cap_board": c.cut(channel("wall", 1, 71.0)).removeSplitter()}
    assert caps["cap_board"].isValid() and len(caps["cap_board"].Solids) == 1
    skip2 = set(PANELS) | {"PrintedParts", "RobotReference", "InstalledHardware", "SelectionEnvelopes", "RB3MainAndInterposer", "OriginalHeatsink",
                           "Four12mmStandoffs", "TrunkTopInternalCarrier", "RetainedBNO055", "battery_pack_lid", "usb_c_charger", "power_switch", "bms"}
    fixed = {n: s for n, s in objs.items() if n not in skip2 and not n.startswith("LiPo") and not n.startswith("D455")
             and s.BoundBox.XMax > -165 and s.BoundBox.XMin < 55 and s.BoundBox.ZMax > -40 and s.BoundBox.ZMin < 115 and abs(s.BoundBox.YMin) < 70}
    def vol(a_, b_):
        try: return a_.common(b_).Volume
        except Exception: return 0.0
    print("front valid", front.isValid(), "| front vs door %.3f mm3" % front.common(door).Volume)
    print("stock trunk_top vs new shell: front %.1f mm3, door %.1f mm3" % (vol(trunk_top, front), vol(trunk_top, door)))
    things = dict(dev); things["cap_board"] = caps["cap_board"]
    for n, s in things.items():
        hits = []
        for on, o in (("stock trunk_top", trunk_top), ("front shell", front), ("door", door)):
            v = vol(s, o)
            if v > 0.5 and not (n == "cap_board" and on == "front shell" and v < 0.2): hits.append(f"{on} {v:.0f}")
        for fn, fs in fixed.items():
            if s.BoundBox.intersect(fs.BoundBox):
                v = vol(s, fs)
                if v > 0.5: hits.append(f"{fn} {v:.0f}")
        for on, o in things.items():
            if on != n and vol(s, o) > 0.5: hits.append(f"{on} {vol(s, o):.0f}")
        g = min(s.distToShape(front)[0], s.distToShape(door)[0])
        print(f"  {n}: {'OK' if not hits else 'HITS ' + ', '.join(hits)}; nearest shell wall {g:.2f} mm; gap to stock trunk_top {s.distToShape(trunk_top)[0]:.2f} mm")
    print("  gaps: fan to trunk floor/shell %.2f, RB3 to custom board cradle %.2f, RB3 to battery %.2f, battery to plug room %.2f" % (
        dev["fan"].distToShape(front)[0], dev["rb3"].distToShape(caps["cap_board"])[0], dev["rb3"].distToShape(dev["battery"])[0], dev["battery"].distToShape(dev["usb_plugs"])[0]))
    m = Part.makeCompound([dev["board"], caps["cap_board"]])
    row = []
    print("  custom board to battery (door closed): %.2f mm, overlap %.1f mm3" % (m.distToShape(dev["battery"])[0], vol(m, dev["battery"])))
    for dx in (0, 10, 20, 30, 45, 60, 80):
        mm = m.copy(); mm.translate(V(-dx, 0, 0))
        row.append(f"{dx}:{vol(mm, front):.1f}/{vol(mm, dev['rb3']) + vol(mm, dev['fan']) + vol(mm, trunk_top):.1f}/{sum(vol(mm, f_) for f_ in fixed.values() if mm.BoundBox.intersect(f_.BoundBox)):.1f}")
    print("  custom board pulled back mm -> overlap with shell / RB3+fan+trunk_top / hips: " + "  ".join(row))
    for n, s in list(dev.items()) + list(caps.items()) + [("trunk_front", front), ("trunk_door", door)]:
        s.exportStep(os.path.join(HERE, n + ".step"))
