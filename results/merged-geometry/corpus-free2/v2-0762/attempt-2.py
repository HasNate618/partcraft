import cadquery as cq

L, W, H = 250.0, 100.0, 120.0     # overall envelope
t = 3.0                            # wall thickness
tray_d = 70.0                      # front tray depth in Y
lip = 20.0                         # tray wall height above base
wall_h = t + lip                   # 23 mm (base + lip)
slot_w = 20.0
slot_floor = 50.0                  # slots cut from top down to this Z

# flat base plate
result = cq.Workplane("XY").box(L, W, t, centered=(False, False, False))

# front tray outer shell (full footprint of the tray region)
tray = cq.Workplane("XY").box(L, tray_d, wall_h, centered=(False, False, False))
result = result.union(tray)

# low side walls on the shelf between tray and back rail
for x in (0.0, L - t):
    sw = (cq.Workplane("XY")
          .box(t, W - tray_d, wall_h, centered=(False, False, False))
          .translate((x, tray_d, 0.0)))
    result = result.union(sw)

# back rail: 3 mm upright plate at the rear, full 120 mm height
rail = (cq.Workplane("XY")
        .box(L, t, H - t, centered=(False, False, False))
        .translate((0.0, W - t, t)))
result = result.union(rail)

# hollow the front tray (leaves a 3 mm floor on the base plate)
cav = (cq.Workplane("XY")
       .box(L - 2 * t, tray_d - 2 * t, lip + 10.0, centered=(False, False, False))
       .translate((t, t, t)))
result = result.cut(cav)

# four 20 mm wide slots in the back rail, open at the top
for cx in (50.0, 100.0, 150.0, 200.0):
    s = (cq.Workplane("XY")
         .box(slot_w, 12.0, H - slot_floor + 10.0, centered=(False, False, False))
         .translate((cx - slot_w / 2.0, W - t - 6.0, slot_floor)))
    result = result.cut(s)

result = result.clean()

# soften the four outer vertical corners
corners = [(0.0, 0.0), (L, 0.0), (0.0, W), (L, W)]


def at_corner(e):
    c = e.Center()
    return any(abs(c.x - px) < 0.2 and abs(c.y - py) < 0.2 for px, py in corners)


result = result.edges("|Z").filter(at_corner).fillet(4.0)
result = result.clean()