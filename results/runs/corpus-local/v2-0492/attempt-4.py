import cadquery as cq
import math

W = 140.0
D = 90.0
H = 65.0
TILT = 25.0
LIP_T = 6.0
LIP_H = 12.0
GROOVE_Y = 18.0
TOP_FLAT = 6.0

tan_t = math.tan(math.radians(TILT))
y_ramp_top = GROOVE_Y + H * tan_t
y_top_back = y_ramp_top + TOP_FLAT

pts = [
    (0.0, 0.0),
    (D, 0.0),
    (y_top_back, H),
    (y_ramp_top, H),
    (GROOVE_Y, 0.0),
    (LIP_T, 0.0),
    (LIP_T, LIP_H),
    (0.0, LIP_H),
]

body = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0, 0))
)

result = body