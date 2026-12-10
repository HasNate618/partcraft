import cadquery as cq

L, W, H = 120.0, 85.0, 20.0
WALL = 3.5
FLOOR = 3.0
R_OUT = 10.0
RIDGE_W = 5.0
RIDGE_H = 7.0
RIDGE_X = [-40.0, -20.0, 0.0, 20.0, 40.0]

# ---- outer shell ------------------------------------------------------
outer = (cq.Workplane("XY")
         .box(L, W, H, centered=(True, True, False))
         .edges("|Z").fillet(R_OUT))

cavity = (cq.Workplane("XY")
          .box(L - 2 * WALL, W - 2 * WALL, H, centered=(True, True, False))
          .edges("|Z").fillet(R_OUT - WALL)
          .translate((0, 0, FLOOR)))

tray = outer.cut(cavity)

# ---- soap support ridges (run across the short axis) ------------------
for x in RIDGE_X:
    ridge = (cq.Workplane("XY")
             .box(RIDGE_W, W - 2 * WALL + 1.0, RIDGE_H + 1.0, centered=(True, True, False))
             .translate((x, 0, FLOOR))
             .edges(">Z").fillet(1.0))
    tray = tray.union(ridge)

# ---- drainage slots through the floor ---------------------------------
for xc in (-30.0, -10.0, 10.0, 30.0):
    slot = (cq.Workplane("XY")
            .box(6.0, 60.0, FLOOR + 2.0, centered=(True, True, False))
            .translate((xc, 0, -1.0)))
    tray = tray.cut(slot)

for xc in (-47.0, 47.0):
    slot = (cq.Workplane("XY")
            .box(6.0, 40.0, FLOOR + 2.0, centered=(True, True, False))
            .translate((xc, 0, -1.0)))
    tray = tray.cut(slot)

# ---- soften bottom outer edge ----------------------------------------
tray = tray.edges("<Z").chamfer(1.0)

result = tray