import cadquery as cq

disc_r = 11.0
disc_t = 1.6
skirt_or = 9.8
skirt_ir = 8.6
bead_r = 10.2

pts = [
    (0, disc_t), (disc_r, disc_t), (disc_r, 0), (skirt_or, 0),
    (skirt_or, -1.5), (bead_r, -1.9), (skirt_or, -2.1),
    (skirt_or, -2.3), (9.4, -2.5), (skirt_ir, -2.5),
    (skirt_ir, 0), (0, 0),
]
body = cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 0, 1))

tab = (
    cq.Workplane("XY").center(12.5, 0).box(7, 6, disc_t, centered=(True, True, False))
    .edges("|Z").edges(">X").fillet(2.0)
)

bump = (
    cq.Workplane("XY").sphere(1.6).translate((14.5, 0, 1.0))
    .cut(cq.Workplane("XY").box(20, 20, 10, centered=(True, True, False)).translate((0, 0, -10)))
)

result = body.union(tab).union(bump)