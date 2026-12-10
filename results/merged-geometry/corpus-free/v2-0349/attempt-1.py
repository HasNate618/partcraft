import cadquery as cq

L, W = 200.0, 150.0
R_OUT = 6.0
T_WALL = 3.0
T_FLOOR = 3.0
RIM_H = 15.0            # rim height above the tray floor
H_TOTAL = T_FLOOR + RIM_H

# Outer body: rounded rectangular block
outer = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H_TOTAL)
    .edges("|Z")
    .fillet(R_OUT)
)

# Inner cavity: walls 3 mm, filleted inside corners (R = 6 - 3 = 3 mm)
inner = (
    cq.Workplane("XY")
    .workplane(offset=T_FLOOR)
    .rect(L - 2 * T_WALL, W - 2 * T_WALL)
    .extrude(H_TOTAL)          # overshoot so the cut opens the top cleanly
    .edges("|Z")
    .fillet(R_OUT - T_WALL)
)

tray = outer.cut(inner)

# Soften the rim: round both the outer and inner top edges
tray = tray.edges(">Z").fillet(1.0)

result = tray