import cadquery as cq

# Bed is 250 x 210 x 210, so the footprint is capped at 250 x 210.
W, D, H, T = 245.0, 205.0, 90.0, 6.0
R = 3.0

body = cq.Workplane("XY").box(W, D, H, centered=False)

inner = (
    cq.Workplane("XY")
    .box(W - 2.0 * T, D + 20.0, H - T + 1.0, centered=False)
    .translate((T, -10.0, -1.0))
)
part = body.cut(inner)

hole = (
    cq.Workplane("XY")
    .workplane(offset=H - T - 1.0)
    .center(W / 2.0, D - 40.0)
    .circle(20.0)
    .extrude(T + 4.0)
)
part = part.cut(hole)

part = part.edges("|Z").filter(lambda e: e.Length() > H - 1.0).fillet(R)
part = part.faces(">Z").edges().filter(lambda e: e.geomType() != "CIRCLE").fillet(R)

result = part