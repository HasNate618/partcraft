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

# four 20 mm wide slots in the back rail, open at the top, with a rounded (U) bottom
slot_top = 60.0
for cx in (50.0, 100.0, 150.0, 200.0):
    s = (cq.Workplane("XY")
         .box(slot_w, 12.0, H - slot_top + 20.0, centered=(False, False, False))
         .translate((cx - slot_w / 2.0, W - t - 6.0, slot_top)))
    bottom = cq.Workplane(obj=cq.Solid.makeCylinder(
        10.0, 12.0, cq.Vector(cx, W - t - 6.0, slot_top), cq.Vector(0.0, 1.0, 0.0)))
    result = result.cut(s).cut(bottom)

# stiffening ribs on the front face of the back rail (between the slots)
rib_profile = [(W - t, t), (W - t - 4.0, t), (W - t - 4.0, 100.0), (W - t, 105.0)]
for cx in (20.0, 75.0, 125.0, 175.0, 230.0):
    rib = (cq.Workplane("YZ")
           .polyline(rib_profile).close()
           .extrude(6.0)
           .translate((cx - 3.0, 0.0, 0.0)))
    result = result.union(rib)

result = result.clean()