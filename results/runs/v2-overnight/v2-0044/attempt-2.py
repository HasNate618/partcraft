import cadquery as cq

# Under-desk cable tray, millimetres
L, W, D, t = 300.0, 90.0, 45.0, 3.0   # length, width, depth, wall thickness

# Floor (300 x 90 x 3)
tray = cq.Workplane("XY").box(L, W, t, centered=(False, False, False))

# Rear wall (full length, 3 mm thick, full depth)
rear = cq.Workplane("XY").box(L, t, D, centered=(False, False, False)).translate((0, W - t, 0))
tray = tray.union(rear)

# Side walls (3 mm thick, full depth); front (Y=0) and top stay open
side_l = cq.Workplane("XY").box(t, W, D, centered=(False, False, False))
side_r = side_l.translate((L - t, 0, 0))
tray = tray.union(side_l).union(side_r)

# Four internal cable-routing ribs, 3 mm thick, 25 mm tall, running front-to-back
for xc in (60.0, 120.0, 180.0, 240.0):
    rib = (cq.Workplane("XY")
           .box(t, W - t, 25.0, centered=(True, False, False))
           .translate((xc, 0, t)))
    tray = tray.union(rib)

# Two mounting tabs on top of the rear wall, 20 mm wide, 25 mm tall, 3 mm thick
for xc in (50.0, 250.0):
    tab = (cq.Workplane("XY")
           .box(20.0, t, 25.0, centered=(True, False, False))
           .translate((xc, W - t, D)))
    tray = tray.union(tab)

# 4.5 mm wide vertical adjustment slots through each tab (12 mm long, rounded ends)
for xc in (50.0, 250.0):
    slot = (cq.Workplane("XZ", origin=(xc, W + 1.0, D + 10.0))
            .slot2D(12.0, 4.5, 90)
            .extrude(t + 2.0))
    tray = tray.cut(slot)

# 25 mm diameter grommet hole centred in the rear wall for the power lead
grommet = cq.Solid.makeCylinder(12.5, t + 2.0,
                                cq.Vector(L / 2.0, W - t - 1.0, D / 2.0),
                                cq.Vector(0, 1, 0))
tray = tray.cut(grommet)

result = tray