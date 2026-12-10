import cadquery as cq

# ---------- overall dimensions (mm) ----------
W, D, H = 480.0, 220.0, 75.0     # width X, depth Y, height Z
TOP_T, SIDE_T, BACK_T = 12.0, 5.0, 5.0
INNER_H = H - TOP_T              # 63 mm clear height under the top

# ---------- top plate (faces the build plate when printed flipped) ----------
top = (
    cq.Workplane("XY")
    .box(W, D, TOP_T, centered=(True, False, False))
    .translate((0, 0, INNER_H))
)

# ---------- left / right side walls, 5 mm ----------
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

# ---------- back wall, 5 mm, spanning between the sides ----------
back = (
    cq.Workplane("XY")
    .box(W - 2 * SIDE_T, BACK_T, INNER_H, centered=(True, False, False))
    .translate((0, D - BACK_T, 0))
)

body = top.union(left).union(right).union(back)

# ---------- pen channel along the front edge ----------
# 12 mm wide at the top face, 6 mm deep, 6 mm flat bottom,
# sloped walls (<45 deg from vertical) so the flipped print needs no supports.
LIP = 5.0        # material left in front of the channel
GW = 12.0        # channel width at the top face
GD = 6.0         # channel depth
GBOT = 6.0       # flat bottom width
run = (GW - GBOT) / 2.0

pts = [
    (LIP, H + 2.0),              # run-out above the top face (clean boolean)
    (LIP, H),                    # front rim
    (LIP + run, H - GD),         # front wall down to flat bottom
    (LIP + run + GBOT, H - GD),  # back end of flat bottom
    (LIP + GW, H),               # back rim
    (LIP + GW, H + 2.0),
]
cutter = cq.Workplane("YZ").polyline(pts).close().extrude(W / 2, both=True)

result = body.cut(cutter)