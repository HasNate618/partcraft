import cadquery as cq

L, W = 130.0, 50.0
H_BACK, H_FRONT = 35.0, 5.0
SLOPE = (H_BACK - H_FRONT) / L          # 0.230769 mm/mm


def ztop(x):
    return H_BACK - SLOPE * x


# ---------------- wedge body ----------------
wedge = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (L, 0), (L, H_FRONT), (0, H_BACK)])
    .close()
    .extrude(W / 2, both=True)
)
wedge = wedge.edges("|Z").fillet(3.0)

# ---------------- coin cavity (from underneath) ----------------
x_back, x_front = 8.0, 88.0
y_wall = 7.0            # side wall thickness
wall_top = 5.0          # roof wall under the ramp
floor_depth = 25.0      # max cavity depth
x_kink = (H_BACK - wall_top - floor_depth) / SLOPE   # roof slope meets flat 25 mm ceiling

cav = (
    cq.Workplane("XZ")
    .polyline([
        (x_back, -1.0),
        (x_front, -1.0),
        (x_front, ztop(x_front) - wall_top),
        (x_kink, floor_depth),
        (x_back, floor_depth),
    ])
    .close()
    .extrude(W / 2 - y_wall, both=True)
)
wedge = wedge.cut(cav)

# ---------------- rubber-foot recess, 3 mm deep ----------------
fx0, fx1 = 95.0, 124.0
fy0, fy1 = 5.0, 45.0

recess = (
    cq.Workplane("XY")
    .box(fx1 - fx0, fy1 - fy0, 4.0, centered=(False, False, False))
    .translate((fx0, fy0, -1.0))
)
wedge = wedge.cut(recess)

# ---------------- texture inside the recess ----------------
cutters = None
for i in range(4):                       # grooves across the width
    gx = fx0 + 6.0 + i * 6.0
    g = (
        cq.Workplane("XY")
        .box(2.0, fy1 - fy0, 1.2, centered=(False, False, False))
        .translate((gx, fy0, 3.0))
    )
    cutters = g if cutters is None else cutters.union(g)

for j in range(5):                       # grooves along the length
    gy = fy0 + 5.0 + j * 7.5
    g = (
        cq.Workplane("XY")
        .box(fx1 - fx0, 1.6, 1.2, centered=(False, False, False))
        .translate((fx0, gy, 3.0))
    )
    cutters = cutters.union(g)

wedge = wedge.cut(cutters)

result = wedge