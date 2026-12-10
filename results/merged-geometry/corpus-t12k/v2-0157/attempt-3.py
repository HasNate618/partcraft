import cadquery as cq

L = 95.0
W = 40.0
H = 30.0
T = 3.0

profile = (
    cq.Workplane("XZ")
    .polyline([(0.0, 0.0), (L, 0.0), (L, T), (0.0, H)])
    .close()
)
body = profile.extrude(W)
bb = body.val().BoundingBox()
print("AFTER EXTRUDE", bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)
body = body.translate((0.0, -(bb.ymin + bb.ymax) / 2.0, 0.0))

groove = (
    cq.Workplane("XY")
    .workplane(offset=-2.0)
    .center(51.0, 0.0)
    .rect(12.0, W + 20.0)
    .extrude(8.0)
)
body = body.cut(groove)

finger = (
    cq.Workplane("YZ")
    .workplane(offset=-5.0)
    .center(0.0, 12.0)
    .circle(5.0)
    .extrude(35.0)
)
body = body.cut(finger)
ball = cq.Workplane("XY").newObject([cq.Solid.makeSphere(5.0, cq.Vector(30.0, 0.0, 12.0))])
body = body.cut(ball)
print("FINAL", body.val().BoundingBox().zmax)
result = body