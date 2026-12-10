import cadquery as cq

# ---- parameters (mm) ----
BASE = 55.0          # square footprint side
HEIGHT = 100.0       # overall height
WALL = 3.0           # side wall thickness
FLOOR = 5.0          # bottom thickness
CORNER_R = 10.0      # vertical corner fillet (outer)
RIM_CHAMFER = 2.0    # chamfer on top rim

# ---- outer body: square prism, rounded vertical corners, chamfered top rim ----
outer = (
    cq.Workplane("XY")
    .rect(BASE, BASE)
    .extrude(HEIGHT)
    .edges("|Z")
    .fillet(CORNER_R)
    .edges(">Z")
    .chamfer(RIM_CHAMFER)
)

# ---- inner cavity: concentric rounded square, open at the top ----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(BASE - 2 * WALL, BASE - 2 * WALL)
    .extrude(HEIGHT - FLOOR + 2.0)
    .edges("|Z")
    .fillet(CORNER_R - WALL)
)

result = outer.cut(cavity)