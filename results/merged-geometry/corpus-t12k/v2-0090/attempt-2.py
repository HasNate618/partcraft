import cadquery as cq

L = 80.0   # length (X), thick end at x=0
W = 40.0   # width (Y)
H = 25.0   # height at thick end
h = 4.0    # height at thin end

# ---- wedge body: trapezoid profile in XZ, extruded across Y ----
body = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (L, 0), (L, h), (0, H)])
    .close()
    .extrude(W)
)
bb = body.val().BoundingBox()
body = body.translate((0, -(bb.ymin + bb.ymax) / 2.0, 0))

# ---- 6 mm deep rubber grip recess in the underside ----
recess = (
    cq.Workplane("XY")
    .box(36.0, 30.0, 12.0)
    .translate((38.0, 0.0, 0.0))
)

# ---- 5 mm screw hole through the thick end ----
hole = (
    cq.Workplane("XY")
    .center(11.0, 0.0)
    .circle(2.5)
    .extrude(30.0, both=True)
)

part = body.cut(recess).cut(hole)

# soften the screw-hole rims
part = part.faces("%CYLINDER").edges().chamfer(0.5)
# chamfer the perimeter of the sloped top face
part = part.faces(">Z").edges().chamfer(1.5)

result = part