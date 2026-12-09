import cadquery as cq

W = 76.0
HW = W / 2.0

# YZ cross-section profile (y, z).  -Y = front (viewer side), +Z = up
profile = [
    (-34.0, 0.0),    # front bottom
    (-34.0, 46.0),   # front lip top
    (-24.0, 46.0),   # lip inner top
    (-24.0, 32.0),   # slot floor front
    (-10.0, 32.0),   # slot floor back
    (11.0, 110.0),   # backrest top front (15 deg lean back)
    (21.0, 110.0),   # backrest top back
    (-4.2, 16.0),    # back face meets base top
    (20.0, 16.0),    # base top rear edge
    (20.0, 0.0),     # base rear bottom
]

body = (
    cq.Workplane("YZ")
    .polyline(profile)
    .close()
    .extrude(W)
    .translate((-HW, 0, 0))
)

# soften every profile corner (all edges running along X)
body = body.edges("|X").fillet(2.0)


def box(x0, x1, y0, y1, z0, z1):
    return (
        cq.Workplane("XY")
        .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
        .translate((x0, y0, z0))
    )


# saddle recess: lets the sofa arm crest up between two grip rails (roll + pitch grip)
body = body.cut(box(-26.0, 26.0, -40.0, 30.0, -1.0, 22.0))

# charging-cable notch through the front lip and slot floor
body = body.cut(box(-7.0, 7.0, -40.0, -10.0, 16.0, 60.0))

result = body