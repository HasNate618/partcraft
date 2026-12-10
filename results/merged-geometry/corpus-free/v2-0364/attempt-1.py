import cadquery as cq

# ---- parameters (mm) -------------------------------------------------
L, W, H = 240.0, 150.0, 50.0      # outer envelope
WALL = 2.0                        # side wall thickness
FLOOR = 2.0                       # floor thickness
DIV = 3.0                         # divider thickness
HOLE_D = 8.0                      # drainage hole diameter

# ---- outer shell -----------------------------------------------------
outer = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * WALL, W - 2 * WALL, H - FLOOR, centered=(True, True, False))
    .translate((0, 0, FLOOR))
)
tray = outer.cut(cavity)

# ---- dividers: a 3 mm cross creating four equal rectangular cells ----
div_y = (  # runs along Y (splits the length)
    cq.Workplane("XY")
    .box(DIV, W - 2 * WALL, H - FLOOR, centered=(True, True, False))
    .translate((0, 0, FLOOR))
)
div_x = (  # runs along X (splits the width)
    cq.Workplane("XY")
    .box(L - 2 * WALL, DIV, H - FLOOR, centered=(True, True, False))
    .translate((0, 0, FLOOR))
)
tray = tray.union(div_y).union(div_x)

# ---- six 8 mm drainage holes, 3 x 2 grid -----------------------------
xs = (-60.0, 0.0, 60.0)
ys = (-37.5, 37.5)
for x in xs:
    for y in ys:
        tray = tray.cut(
            cq.Workplane("XY")
            .center(x, y)
            .circle(HOLE_D / 2.0)
            .extrude(FLOOR + 1.0)
            .translate((0, 0, -0.5))
        )

result = tray