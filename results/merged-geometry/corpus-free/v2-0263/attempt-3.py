import cadquery as cq

# Envelope
L, W, H = 249.8, 149.8, 35.0
WALL  = 2.0
FLOOR = 3.0
DIV   = 2.0
R_OUT = 5.0
R_IN  = R_OUT - WALL          # 3.0 inner corner radius keeps 2 mm wall at corners

# ---- outer shell -----------------------------------------------------------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# ---- inner cavity (open top, 3 mm floor) ----------------------------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .box(L - 2 * WALL, W - 2 * WALL, H - FLOOR + 5.0, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_IN)
)

tray = outer.cut(cavity)

# ---- 2 mm cross dividers (full height, bottom at floor top) ----------------
# runs the full outer size so it fuses into the side walls
rib_x = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .box(DIV, W, H - FLOOR, centered=(True, True, False))
)
rib_y = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .box(L, DIV, H - FLOOR, centered=(True, True, False))
)

result = tray.union(rib_x).union(rib_y).clean()