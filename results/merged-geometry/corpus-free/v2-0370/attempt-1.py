import cadquery as cq

L, W, H = 140.0, 90.0, 20.0
FLOOR = 1.5
WALL = 2.0
DIV = 2.0

inner_L = L - 2 * WALL
inner_W = W - 2 * WALL
comp_w = (inner_L - 3 * DIV) / 4.0

# outer shell
outer = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))

# interior cavity (floor left at bottom)
cavity = (cq.Workplane("XY")
          .workplane(offset=FLOOR)
          .box(inner_L, inner_W, H, centered=(True, True, False)))
tray = outer.cut(cavity)

# three dividers -> four equal-width compartments
for i in range(3):
    xc = -inner_L / 2 + (comp_w + DIV) * i + comp_w + DIV / 2
    d = (cq.Workplane("XY")
         .workplane(offset=FLOOR)
         .box(DIV, inner_W, H - FLOOR, centered=(True, True, False))
         .translate((xc, 0, 0)))
    tray = tray.union(d)

# 15 mm finger notch in the front wall, centred on the first compartment
notch_x = -inner_L / 2 + comp_w / 2
notch_z = 10.0
notch = (cq.Workplane("XY")
         .box(15.0, 8.0, H - notch_z + 2.0, centered=(True, True, False))
         .translate((notch_x, -W / 2, notch_z)))
notch = notch.faces("<Z").edges().fillet(3.0)
tray = tray.cut(notch)

result = tray