import cadquery as cq

# Wall-mounted shampoo cup: flat screw-on backplate with an open, tapered cup.
# Both the backplate and cup base sit on the print bed; the cup tapers outward
# slightly for stable FDM printing.

plate_w = 104.0
plate_t = 8.0
plate_h = 170.0

# Backplate (back face on y=0)
plate = (
    cq.Workplane("XY")
    .box(plate_w, plate_t, plate_h, centered=(True, False, False))
    .edges("|Z")
    .fillet(9.0)
)

# Outer cup: tapered cone, overlapping the plate slightly for a strong joint.
cup = (
    cq.Workplane("XY")
    .center(0, 50.5)
    .circle(43.0)
    .workplane(offset=125.0)
    .circle(46.0)
    .loft()
)

body = plate.union(cup)

# Interior cavity, leaving a 6 mm floor and 3-4 mm front wall.
cavity = (
    cq.Workplane("XY")
    .workplane(offset=6.0)
    .center(0, 52.5)
    .circle(38.5)
    .workplane(offset=129.0)
    .circle(41.5)
    .loft()
)
body = body.cut(cavity)

# Drain holes through the floor.
drain_points = [
    (0.0, 52.5),
    (-18.0, 52.5),
    (18.0, 52.5),
    (0.0, 34.5),
    (0.0, 70.5),
]
drains = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints(drain_points)
    .circle(3.0)
    .extrude(10.0)
)
body = body.cut(drains)

# Two countersunk wall-mounting screw holes in the exposed upper part of the plate.
for x in (-32.0, 32.0):
    through = cq.Solid.makeCylinder(
        2.5, 12.0, cq.Vector(x, -2.0, 145.0), cq.Vector(0.0, 1.0, 0.0)
    )
    body = body.cut(cq.Workplane(obj=through))

    csk = cq.Solid.makeCone(
        5.0,
        2.5,
        6.0,
        cq.Vector(x, 8.0, 145.0),
        cq.Vector(0.0, -1.0, 0.0),
    )
    body = body.cut(cq.Workplane(obj=csk))

result = body