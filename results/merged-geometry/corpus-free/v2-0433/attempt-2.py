import cadquery as cq
import math

W = 92.0        # width across the desk (Y)
D = 62.0        # depth front-to-back (X)
T = 6.0         # base plate thickness
H = 92.0        # overall height
ANG = 18.0      # phone lean back from vertical
LIP_T = 10.0    # front lip thickness
LIP_H = 22.0    # front lip height above base top
PHONE_T = 11.0  # phone thickness allowance (with case)

a = math.radians(ANG)
x_start = LIP_T + PHONE_T / math.cos(a)          # where the incline leaves the base top
x_top = x_start + math.tan(a) * (H - T)          # incline x at the top

pts = [
    (0.0, 0.0),
    (D, 0.0),
    (D, H),
    (x_top, H),
    (x_start, T),
    (LIP_T, T),
    (LIP_T, T + LIP_H),
    (0.0, T + LIP_H),
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(W / 2.0, both=True)
)

# four vertical corner edges, back first (tall, r=8) then front lip (r=6)
body = body.edges(cq.selectors.NearestToPointSelector((D, W / 2, H / 2))).fillet(8)
body = body.edges(cq.selectors.NearestToPointSelector((D, -W / 2, H / 2))).fillet(8)
body = body.edges(cq.selectors.NearestToPointSelector((0, W / 2, 10))).fillet(6)
body = body.edges(cq.selectors.NearestToPointSelector((0, -W / 2, 10))).fillet(6)

# rounded top of the front lip and rounded top of the backrest
body = body.edges(cq.selectors.NearestToPointSelector((0, 0, T + LIP_H))).fillet(3)
body = body.edges(">Z").fillet(3)

# through-slot in the base for the charging cable (sits between lip and incline)
slot = cq.Workplane("XY").box(7.5, 16.0, 24.0).translate((15.75, 0, 0))
body = body.cut(slot)

result = body