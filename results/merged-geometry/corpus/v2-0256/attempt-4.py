import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 400.0, 280.0, 50.0      # overall length x width x height
WALL = 2.0                        # side wall / divider thickness
FLOOR = 3.0                       # floor thickness
R_OUT = 6.0                       # outer plan corner radius
R_IN = R_OUT - WALL               # inner plan corner radius (4.0)
N = 5                             # number of lengthwise compartments
DIV = 2.0                         # divider thickness

# compartment width that exactly fills the stated interior width
COMP = (W - 2.0 * WALL - (N - 1) * DIV) / N      # 53.6 mm

# ---------------- outer body: rounded plan, extruded open box ----------------
outer = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z")
    .fillet(R_OUT)
)

# ---------------- compartment pockets ----------------
pockets = []
y0 = -W / 2.0 + WALL + COMP / 2.0
for i in range(N):
    yc = y0 + i * (COMP + DIV)
    p = (
        cq.Workplane("XY")
        .workplane(offset=FLOOR)
        .center(0.0, yc)
        .rect(L - 2.0 * WALL, COMP)
        .extrude(H)                      # cuts through the open top
        .edges("|Z")
        .fillet(R_IN)
    )
    pockets.append(p)

result = outer
for p in pockets:
    result = result.cut(p)

# soften the open rim (wall tops + divider tops)
result = result.faces(">Z").edges().fillet(0.6)

solids = result.solids().vals()
print("solids:", len(solids))
print("compartment width: %.3f mm" % COMP)
print("volume: %.1f mm^3" % result.val().Volume())