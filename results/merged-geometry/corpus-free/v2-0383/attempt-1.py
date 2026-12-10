import cadquery as cq

# ---- parameters (mm) ----
BASE = 55.0          # square footprint side
HEIGHT = 100.0       # overall height
WALL = 3.0           # side wall thickness
FLOOR = 5.0          # bottom thickness
CORNER_R = 10.0      # vertical corner fillet (outer)
RIM_CHAMFER = 2.0    # chamfer on top rim

# ---- outer body: square prism, rounded vertical corners ----
outer = (
    cq.Workplane("XY")
    .rect(BASE, BASE)
    .extrude(HEIGHT)
    .edges("|Z")
    .fillet(CORNER_R)
)

# ---- inner cavity: concentric rounded square, open at the top ----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(BASE - 2 * WALL, BASE - 2 * WALL)
    .extrude(HEIGHT - FLOOR + 1.0)
    .edges("|Z")
    .fillet(CORNER_R - WALL)
)

cup = outer.cut(cavity)

# ---- chamfer the top rim (outer and inner top edges) ----
cup = cup.edges(">Z").chamfer(RIM_CHAMFER)

result = cup