import cadquery as cq

# ---- parameters (mm) -------------------------------------------------
W, D, H = 480.0, 200.0, 75.0     # overall block
TOP_T   = 6.0                    # top plate thickness
WALL    = 5.0                    # side wall thickness
RIB_W   = 50.0                   # rib thickness (across X)
RIB_H   = 60.0                   # rib height
CABLE_D = 50.0                   # rear cable hole diameter
PAD_D   = 10.0                   # rubber pad recess diameter
PAD_DP  = 3.0                    # pad recess depth
R_EDGE  = 4.0                    # top edge radius

# ---- base block ------------------------------------------------------
body = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))

# 4 mm radius on the vertical corners, then on the top perimeter loop
body = body.edges("|Z").fillet(R_EDGE)
body = body.edges(">Z").fillet(R_EDGE)

# ---- hollow underside (5 mm walls, 6 mm top) -------------------------
cavity = (
    cq.Workplane("XY")
    .box(W - 2 * WALL, D - 2 * WALL, H - TOP_T + 1.0, centered=(True, True, False))
    .translate((0, 0, -1.0))
)
body = body.cut(cavity)

# ---- three stiffening ribs, 50 wide x 60 tall, front-to-back ---------
interior = W - 2 * WALL                      # 470
gap = (interior - 3 * RIB_W) / 4.0           # 80
first = -interior / 2 + gap + RIB_W / 2      # -130
for i in range(3):
    xc = first + i * (RIB_W + gap)
    rib = (
        cq.Workplane("XY")
        .box(RIB_W, D - 2 * WALL, RIB_H, centered=(True, True, False))
        .translate((xc, 0, H - TOP_T - RIB_H))
    )
    body = body.union(rib)

# ---- 50 mm dia cable hole through the rear wall ----------------------
cable = (
    cq.Workplane("XZ")
    .center(0, 0)
    .circle(CABLE_D / 2)
    .extrude(D, both=True)           # spans y = -100 .. +100
    .translate((0, 0, (H - TOP_T) / 2))
)
body = body.cut(cable)

# ---- 10 mm rubber pad recesses, 3 mm deep, at each bottom corner -----
for sx in (-1, 1):
    for sy in (-1, 1):
        pad = (
            cq.Workplane("XY")
            .center(sx * W / 2, sy * D / 2)
            .circle(PAD_D / 2)
            .extrude(PAD_DP + 1.0)
            .translate((0, 0, -1.0))
        )
        body = body.cut(pad)

result = body