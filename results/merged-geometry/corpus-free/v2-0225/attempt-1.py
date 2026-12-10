import cadquery as cq

# Helpers: axis-aligned box from min/max coordinates (mm)
def box(x1, x2, y1, y2, z1, z2):
    return (
        cq.Workplane("XY")
        .box(x2 - x1, y2 - y1, z2 - z1, centered=False)
        .translate((x1, y1, z1))
    )

# Rail assumed to be a 60 x 20 mm rectangular top rail.
# X is outward from the balcony, Y is along the rail, Z is up.
# Rail occupies x = -30..30, z = -20..0.

# Planter shell: 200 mm long x 106 mm deep x 130 mm high
body = box(31, 137, -100, 100, -145, -15)
body = body.cut(box(37, 131, -94, 94, -139, -10))   # open-top interior

# Back wall/outer leg extended up to the rail cap
body = body.union(box(31, 37, -100, 100, -16, 2))

# Bridge cap sitting over the rail
body = body.union(box(-37, 37, -100, 100, 0, 10))

# Inner leg bearing against the balcony side of the rail
body = body.union(box(-37, -31, -100, 100, -110, 2))

# Safety catch/lip under the inner rail edge (slide-on from rail end)
body = body.union(box(-32, -16, -100, 100, -27, -21))

# Drainage holes in the bottom
for x in (60, 84, 108):
    for y in (-55, 0, 55):
        hole = (
            cq.Workplane("XY")
            .circle(3.5)
            .extrude(22)
            .translate((x, y, -151))
        )
        body = body.cut(hole)

result = body