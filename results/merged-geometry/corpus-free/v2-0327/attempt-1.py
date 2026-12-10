import cadquery as cq
import math

# Closed revolved profile in the XZ plane: (radius, height)
profile = [
    (0, 0),
    (63.5, 0),
    (65, 1.5),
    (65, 23),
    (64, 24),
    (59, 24),
    (58, 23),
    (58, 5),
    (56, 3),
    (46, 3),
    (44, 5),
    (50, 109),
    (49, 110),
    (45, 110),
    (40, 22),
    (38, 20),
    (0, 20),
]

body = (
    cq.Workplane("XZ")
    .moveTo(*profile[0])
    .polyline(profile[1:])
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# Four radial drainage holes, hidden inside the saucer collar
for ang in (0, 90, 180, 270):
    a = math.radians(ang)
    start = cq.Vector(30 * math.cos(a), 30 * math.sin(a), 22)
    direction = cq.Vector(math.cos(a), math.sin(a), 0)
    hole = cq.Solid.makeCylinder(2.0, 26, start, direction)
    body = body.cut(hole)

result = body