import cadquery as cq

# ---- dish body, revolved cross-section (local x = radius, local y = height) ----
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(34, 0)                      # flat bottom
    .threePointArc((35.414, 0.586), (36, 2))   # r2 rounded foot
    .lineTo(36, 11)                     # outer wall
    .lineTo(31, 11)                     # flat rim, 5 mm wall
    .lineTo(31, 6)                      # inner wall down
    .threePointArc((30.414, 4.586), (29, 4))   # r2 basin fillet
    .lineTo(0, 4)                       # basin floor (4 mm thick)
    .close()
)

dish = profile.revolve(360, (0, 0, 0), (0, 1, 0))

# ---- central post for hook earrings ----
post = (
    cq.Workplane("XY")
    .workplane(offset=4)
    .circle(3.5)
    .extrude(13)                        # z = 4 .. 17
    .edges(">Z")
    .fillet(1.5)                        # domed top
)

# ---- hook groove around the post ----
groove = (
    cq.Workplane("XZ")
    .moveTo(3.5, 13.5)
    .circle(1.0)
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

result = dish.union(post).cut(groove)