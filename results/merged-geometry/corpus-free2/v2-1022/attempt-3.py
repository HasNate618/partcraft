import cadquery as cq

profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(9.0, 0)
    .lineTo(9.0, 8.172)
    .threePointArc((9.152, 8.937), (9.586, 9.586))
    .lineTo(18.0, 18.0)
    .lineTo(18.0, 30.0)
    .threePointArc((16.828, 32.828), (14.0, 34.0))
    .lineTo(0, 34.0)
    .close()
)
body = profile.revolve(360, (0, 0, 0), (0, 0, 1))
result = body