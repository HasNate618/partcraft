import cadquery as cq

L, W, H = 70.0, 40.0, 20.0
wall = 3.0
body_h = 18.0            # housing height (pad adds the last 2 mm)
pad_h = H - body_h       # 2.0 mm raised thumb pad -> overall height exactly 20

# ---- main housing -------------------------------------------------
body = cq.Workplane("XY").box(L, W, body_h, centered=(True, True, False))
# soften the four vertical corners
body = body.edges("|Z").fillet(4.0)

# ---- hollow it out (3 mm walls), open bottom, leaving a 12 mm central band
#      for the pinch slot and a 9 mm solid end block at the back
for s in (-1, 1):
    pocket = (
        cq.Workplane("XY")
        .box(58.0, 11.0, 15.5, centered=(True, True, False))   # Z -0.5 .. 15
        .translate((3.0, s * 11.5, -0.5))
    )
    body = body.cut(pocket)

# ---- page pinch slot: 6 mm wide, 15 mm deep, open at the front face
slot = (
    cq.Workplane("XY")
    .box(41.0, 6.0, 20.0, centered=(True, True, False))        # X -5.5 .. 35.5
    .translate((15.0, 0.0, body_h - 15.0))                     # floor at Z = 3
)
body = body.cut(slot)

# ---- 25 mm thumb pad on top ---------------------------------------
pad = (
    cq.Workplane("XY")
    .workplane(offset=body_h)
    .center(-20.0, 0.0)
    .circle(12.5)
    .extrude(pad_h)
)
body = body.union(pad)
# round the pad rim slightly
body = body.edges(
    cq.NearestToPointSelector((-20.0, 0.0, H))
).fillet(0.6)

# ---- three 4 mm grip grooves in the pad ---------------------------
for gx in (-27.0, -20.0, -13.0):
    groove = (
        cq.Workplane("XY")
        .box(4.0, 30.0, 2.5, centered=(True, True, False))
        .translate((gx, 0.0, H - 1.2))
    )
    body = body.cut(groove)

# ---- 5 mm hanging hole through the solid back corner --------------
hang = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .center(-29.5, 14.0)
    .circle(2.5)
    .extrude(24.0)
)
body = body.cut(hang)

result = body