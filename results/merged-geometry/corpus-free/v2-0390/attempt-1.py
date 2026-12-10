import cadquery as cq

L, W, H = 160.0, 110.0, 70.0
t = 3.0
R = 6.0

# Outer shell with 6 mm radius on all vertical corners
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R)
)

# Inner cavity: 3 mm walls, 3 mm floor, corners filleted to keep wall uniform
inner = (
    cq.Workplane("XY")
    .box(L - 2 * t, W - 2 * t, H, centered=(True, True, False))
    .translate((0, 0, t))
    .edges("|Z")
    .fillet(R - t)
)

body = outer.cut(inner)

# 15 mm wide x 40 mm tall through-slot in one long side (X = +80),
# centred along the wall length, vertically centred on the 70 mm height
slot = (
    cq.Workplane("XY")
    .box(20.0, 15.0, 40.0, centered=(True, True, False))
    .translate((L / 2.0, 0, 15.0))
)

result = body.cut(slot)