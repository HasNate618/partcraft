import cadquery as cq
import math

th = math.radians(12.0)
sn, cs, tn = math.sin(th), math.cos(th), math.tan(th)
Z0 = 45.0
BASE_T = 12.0

base = (
    cq.Workplane("XY")
    .polyline([(-62, -75), (62, -75), (96, 76), (-96, 76)])
    .close()
    .extrude(BASE_T)
    .edges("|Z").fillet(18)
)

cradle = (
    cq.Workplane("XY")
    .box(144, 72, 62, centered=(True, False, False))
    .translate((0, -10, 0))
)
seat_cut = (
    cq.Workplane("XY")
    .box(400, 400, 140, centered=(True, True, False))
    .rotate((0, 0, 0), (1, 0, 0), 12)
    .translate((0, 0, Z0))
)
cradle = cradle.cut(seat_cut)

back = (
    cq.Workplane("XZ")
    .polyline([(-72, -42), (72, -42), (58, 192), (-58, 192)])
    .close()
    .extrude(11, both=True)
    .edges("|Y").fillet(10)
    .rotate((0, 0, 0), (1, 0, 0), 12)
    .translate((0, -11 * cs, Z0 - 11 * sn))
)

result = base.union(cradle).union(back).clean()