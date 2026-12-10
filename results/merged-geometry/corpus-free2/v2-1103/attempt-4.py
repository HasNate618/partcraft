import cadquery as cq

cones = [
    (21.4, 22.5, 1.2, 0.0),
    (22.5, 21.0, 2.0, 12.0),
    (21.0, 19.0, 3.0, 14.0),
    (19.0, 17.0, 3.5, 17.0),
    (17.0, 15.5, 2.3, 20.5),
    (15.5, 14.2, 1.8, 22.8),
    (14.2, 12.5, 1.0, 24.6),
    (12.5, 10.5, 0.3, 25.6),
    (10.5, 7.5, 0.1, 25.9),
]

body = cq.Solid.makeCylinder(22.5, 10.8, cq.Vector(0, 0, 1.2), cq.Vector(0, 0, 1))
for r1, r2, h, z in cones:
    body = body.fuse(cq.Solid.makeCone(r1, r2, h, cq.Vector(0, 0, z), cq.Vector(0, 0, 1)))

result = body