import cadquery as cq

# ---- dimensions (mm) ----
L, W, H = 90.0, 65.0, 32.0      # outer length, width, height
WALL = 2.5                       # side wall thickness
FLOOR = 3.0                      # bottom thickness
R_OUT = 6.0                      # outer corner radius
R_TOP = 1.0                      # top edge round-over
R_BOT = 1.2                      # bottom edge round-over

R_IN = R_OUT - WALL              # keeps wall thickness constant at corners

# outer shell with rounded vertical corners
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# inner cavity cutter (open at the top)
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(L - 2 * WALL, W - 2 * WALL)
    .extrude(H + 2.0)
    .edges("|Z")
    .fillet(R_IN)
)

result = outer.cut(cavity)

# soften top rim (outside and inside) and the bottom outer edge
result = result.edges(">Z").fillet(R_TOP)
result = result.edges("<Z").fillet(R_BOT)

result = result.solids().val()