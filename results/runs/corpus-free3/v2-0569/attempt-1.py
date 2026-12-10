import cadquery as cq

# ---- overall dimensions (mm) ----
W, D, H = 480.0, 220.0, 75.0     # width X, depth Y, height Z
TOP_T, SIDE_T, BACK_T = 12.0, 5.0, 5.0
INNER_H = H - TOP_T              # 63 mm clear under the top

# ---- top plate (this face is on the build plate when printed flipped) ----
top = (
    cq.Workplane("XY")
    .box(W, D, TOP_T, centered=(True, False, False))
    .translate((0, 0, INNER_H))
)

# ---- left / right side walls (5 mm) ----
left = (
    cq.Workplane("XY")
    .box(SIDE_T, D, INNER_H, centered=(True, False, False))
    .translate((-W / 2 + SIDE_T / 2, 0, 0))
)
right = (
    cq.Workplane("XY")
    .box(SIDE_T, D, INNER_H, centered=(True, False, False))
    .translate((W / 2 - SIDE_T / 2, 0, 0))
)

# ---- back wall (5 mm), spans between the sides; front stays open ----
back = (
    cq.Workplane("XY")
    .box(W - 2 * SIDE_T, BACK_T, INNER_H, centered=(True, False, False))
    .translate((0, D - BACK_T, 0))
)

body = top.union(left).union(right).union(back)

# ---- pen channel: 12 wide x 6 deep, along the front edge, 5 mm front lip ----
LIP = 5.0
GW, GD = 12.0, 6.0
half = GW / 2.0
pts = [
    (LIP, H + 2.0),          # vertical run-out above the top face
    (LIP, H),                # front rim of the channel
    (LIP + half, H - GD),    # V bottom (45 deg walls -> self-supporting)
    (LIP + GW, H),           # back rim of the channel
    (LIP + GW, H + 2.0),
]
cutter = cq.Workplane("YZ").polyline(pts).close().extrude(W / 2, both=True)

result = body.cut(cutter)