import cadquery as cq

# Profile in the r-z plane (revolved about global Z)
profile = [
    (6.0, 0.0),      # bore bottom (13 mm bore)
    (7.6, 0.0),      # nose tip bottom face
    (8.75, 1.15),    # 45 deg lead-in chamfer on nose (OD 17.5)
    (8.75, 14.0),    # nose top
    (10.75, 16.0),   # 45 deg step out to second spigot (OD 21.5)
    (10.75, 22.0),   # second spigot top
    (13.5, 24.75),   # 45 deg shoulder out to seating collar
    (16.5, 24.75),   # collar bottom face (rests on bottle mouth)
    (16.5, 28.5),    # collar outer (OD 33)
    (33.0, 61.5),    # cone outer wall up to rim (OD 66)
    (31.2, 61.5),    # rim face
    (6.0, 24.0),     # inner cone down to bore
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# Air-vent groove: slot down the outside of the spigot, through the collar
vent = (
    cq.Workplane("XY")
    .box(10.25, 2.5, 30.0)
    .translate((12.375, 0.0, 14.0))
)

result = body.cut(vent)