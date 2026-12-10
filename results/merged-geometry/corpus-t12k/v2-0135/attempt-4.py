import cadquery as cq

# ---- dimensions (mm) ----
W       = 214.0   # X: across the pair (two lanes)
D       = 210.0   # Y: shoe length direction
H_BACK  = 46.0    # height of rear heel-stop wall
H_FRONT = 14.0    # height of front lip
WALL    = 4.0     # wall thickness
DIV     = 4.0     # center divider thickness
BASE    = 6.0     # floor thickness
R_OUT   = 10.0    # outer corner radius

LANE_W  = (W - 2 * WALL - DIV) / 2.0      # 101.0
LANE_D  = D - 2 * WALL                    # 202.0
LANE_X  = DIV / 2.0 + LANE_W / 2.0        # 52.5

# ---- outer shell ----
outer = (
    cq.Workplane("XY")
    .rect(W, D)
    .extrude(H_BACK)
    .edges("|Z")
    .fillet(R_OUT)
)

# soft chamfer on the floor-side perimeter so the tray sits flat
outer = outer.faces("<Z").edges().chamfer(1.0)

# ---- two shoe lanes (divider is what is left between them) ----
body = outer
for sx in (-1, 1):
    lane = (
        cq.Workplane("XY")
        .workplane(offset=BASE)
        .center(sx * LANE_X, 0)
        .rect(LANE_W, LANE_D)
        .extrude(H_BACK)
        .edges("|Z")
        .fillet(6.0)
        .translate((sx * LANE_X, 0, 0))
    )
    body = body.cut(lane)

# ---- sloped rim: tall at the back, low at the front ----
wedge = (
    cq.Workplane("YZ")
    .polyline(
        [
            (-D / 2 - 12, H_FRONT),
            (D / 2 + 12, H_BACK),
            (D / 2 + 12, H_BACK + 40),
            (-D / 2 - 12, H_BACK + 40),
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
            .center(sx * LANE_X, sy * 45.0)
            .slot2D(12, 56, 90)
            .extrude(BASE + 2)
        )
        body = body.cut(slot)

result = body