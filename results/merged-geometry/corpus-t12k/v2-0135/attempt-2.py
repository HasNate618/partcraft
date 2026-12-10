import cadquery as cq

# ---- dimensions (mm) ----
W       = 214.0   # X: across the pair (two lanes)
D       = 210.0   # Y: shoe length direction
H_BACK  = 45.0    # height of rear heel-stop wall
H_FRONT = 14.0    # height of front lip
WALL    = 4.0     # wall thickness
DIV     = 4.0     # center divider thickness
BASE    = 6.0     # floor thickness
R_OUT   = 10.0    # outer corner radius

# ---- outer shell ----
outer = (
    cq.Workplane("XY")
    .rect(W, D)
    .extrude(H_BACK)
    .edges("|Z")
    .fillet(R_OUT)
)

# soft chamfer on the floor-side perimeter so the tray sits flat and
# the first layer releases cleanly
outer = outer.faces("<Z").edges().chamfer(1.0)

# ---- inner cavity ----
cav = (
    cq.Workplane("XY")
    .workplane(offset=BASE)
    .rect(W - 2 * WALL, D - 2 * WALL)
    .extrude(H_BACK)
    .edges("|Z")
    .fillet(R_OUT - WALL)
)

body = outer.cut(cav)

# ---- center divider (keeps each pair in its own lane) ----
divider = (
    cq.Workplane("XY")
    .workplane(offset=BASE)
    .rect(DIV, D)
    .extrude(H_BACK + 10)
)
body = body.union(divider)

# ---- sloped rim: tall at the back, low at the front ----
wedge = (
    cq.Workplane("YZ")
    .polyline(
        [
            (-D / 2 - 10, H_FRONT),
            (D / 2 + 10, H_BACK),
            (D / 2 + 10, H_BACK + 40),
            (-D / 2 - 10, H_BACK + 40),
        ]
    )
    .close()
    .extrude(W + 40, both=True)
)
body = body.cut(wedge)

# ---- drainage / airflow slots through the floor (two per lane) ----
for sx in (-1, 1):
    for sy in (-1, 1):
        slot = (
            cq.Workplane("XY")
            .workplane(offset=-1)
            .center(sx * 52.5, sy * 45.0)
            .slot2D(12, 56, 90)
            .extrude(BASE + 2)
        )
        body = body.cut(slot)

# ---- soft chamfer on the floor-side perimeter so it sits flat ----
body = body.faces("<Z").edges().chamfer(1.0)

result = body