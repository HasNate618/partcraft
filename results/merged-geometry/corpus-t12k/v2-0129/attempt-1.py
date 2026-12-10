import cadquery as cq

# ---------- parameters (mm) ----------
L        = 200.0   # overall length (X) - along the brush
W        = 80.0    # overall width  (Y)
BASE_T   = 4.0     # base plate thickness
WALL_T   = 10.0    # end-wall thickness
H        = 30.0    # overall height
R        = 5.5     # cradle radius (fits handles up to ~11 mm)
PITCH    = 15.0    # cradle spacing
N        = 5       # number of cradles per wall
XW       = L / 2 - WALL_T / 2.0   # wall centre line

# ---------- base plate ----------
result = (
    cq.Workplane("XY")
    .box(L, W, BASE_T, centered=(True, True, False))
    .edges("|Z")
    .chamfer(2.0)
)

# ---------- end walls ----------
for sx in (-1, 1):
    wall = (
        cq.Workplane("XY")
        .box(WALL_T, W, H - BASE_T, centered=(True, True, False))
        .translate((sx * XW, 0.0, BASE_T))
    )
    result = result.union(wall)

# ---------- cradle grooves (axis along X, open at the top) ----------
ys = [(i - (N - 1) / 2.0) * PITCH for i in range(N)]
for sx in (-1, 1):
    for y in ys:
        cyl = (
            cq.Workplane("YZ")
            .circle(R)
            .extrude(2.0 * WALL_T)
            .translate((sx * XW - WALL_T, y, H))
        )
        result = result.cut(cyl)

result = result.clean()