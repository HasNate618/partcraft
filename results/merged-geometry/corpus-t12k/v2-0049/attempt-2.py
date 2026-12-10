import cadquery as cq
import math

L = 140.0      # length, front tip -> back
W = 60.0       # width
H = 42.0       # height at back
T = 4.0        # thickness at front tip
R_BACK = 8.0   # rounding of back corners / top-back edge

# ---------------- main wedge body ----------------
wedge = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(L, 0)
    .lineTo(L, H)
    .lineTo(0, T)
    .close()
    .extrude(W / 2.0, both=True)
)

# ---------------- round the back ----------------
top_back = cq.selectors.BoxSelector(
    (L - 1, -W, H - 1), (L + 1, W, H + 1)
)
vert_p = cq.selectors.BoxSelector(
    (L - 1, W / 2 - 1, -1), (L + 1, W / 2 + 1, H + 1)
)
vert_m = cq.selectors.BoxSelector(
    (L - 1, -W / 2 - 1, -1), (L + 1, -W / 2 + 1, H + 1)
)
back_edges = wedge.edges(top_back).all() + wedge.edges(vert_p).all() + wedge.edges(vert_m).all()
solid = wedge.fillet(R_BACK, edgeList=back_edges)

# ---------------- anti-slip grip grooves in the floor face ----------------
for x in [30.0, 52.0, 74.0, 96.0, 118.0]:
    groove = (
        cq.Workplane("XY")
        .box(5.0, W + 10.0, 3.5, centered=(True, True, False))
        .translate((x, 0, -1.0))
    )
    solid = solid.cut(groove)

# ---------------- tear-drop finger / lanyard hole (print friendly) ----------------
cx, cz, r = 120.0, 18.0, 6.5
s2 = math.sqrt(2.0)
hole = (
    cq.Workplane("XZ")
    .moveTo(cx, cz)
    .circle(r)
    .union(
        cq.Workplane("XZ")
        .moveTo(cx - r / s2, cz + r / s2)
        .lineTo(cx + r / s2, cz + r / s2)
        .lineTo(cx, cz + r * s2)
        .close()
    )
    .extrude(W / 2.0 + 5.0, both=True)
)
solid = solid.cut(hole)

result = solid