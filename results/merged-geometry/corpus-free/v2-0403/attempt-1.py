import cadquery as cq
from math import sin, cos, radians

# ---- parameters (mm) ----
W        = 90.0      # stand width (Y)
TILT     = 15.0      # recline of the back rest from vertical
REST_T   = 9.0       # back rest thickness
REST_LEN = 155.0     # back rest length along its own axis
BASE_T   = 9.0       # base plate thickness
LIP_X0   = 32.0      # inner face of the front lip
LIP_X1   = 48.0      # front edge of the stand
LIP_TOP  = 31.0      # lip top height (22 above the shelf)
SHELF_Z  = BASE_T    # shelf the phone bottom sits on

th = radians(TILT)
s, c = sin(th), cos(th)

# back rest front (phone side) face passes through (BX, SHELF_Z), leaning back
BX, BZ = -10.0, SHELF_Z
top_front = (BX - REST_LEN * s, BZ + REST_LEN * c)
top_back  = (top_front[0] - REST_T * c, top_front[1] - REST_T * s)
d         = top_back[1] / c                                    # run down the back face to z = 0
base_back = (top_back[0] + d * s, 0.0)

pts = [(LIP_X1, 0.0),
       (LIP_X1, LIP_TOP),
       (LIP_X0, LIP_TOP),
       (LIP_X0, SHELF_Z),
       (BX, BZ),
       top_front,
       top_back,
       base_back]

wp = cq.Workplane("XZ").moveTo(*pts[0])
for p in pts[1:]:
    wp = wp.lineTo(*p)
body = wp.close().extrude(W / 2.0, both=True)

# ---- charging cable channel: through the front lip and the base plate ----
notch = (cq.Workplane("XY").box(30.0, 16.0, 60.0)
         .translate(((30.0 + 60.0) / 2.0, 0.0, 20.0)))
body = body.cut(notch)

result = body