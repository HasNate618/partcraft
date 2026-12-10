import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W = 96.0            # overall width (X)
D = 78.0            # overall depth (Y)
BASE_T = 6.0        # base plate thickness
LIP_D = 12.0        # front lip depth
LIP_H = 28.0        # front lip height
H = 84.0            # rear support height
SY = 21.0           # y of the sloped bearing plane at z = BASE_T
TILT = math.radians(20.0)                 # phone lean from vertical (70 deg off horizontal)
YH = SY + (H - BASE_T) * math.tan(TILT)   # y of the slope at the top edge

# ---------------- main prismatic body ----------------
# profile in the YZ plane: local x -> global Y, local y -> global Z
pts = [
    (0.0, 0.0),        # front bottom
    (D, 0.0),          # rear bottom
    (D, H),            # rear top
    (YH, H),           # top of the sloped bearing face
    (SY, BASE_T),      # foot of the sloped bearing face (valley floor)
    (LIP_D, BASE_T),   # inner foot of the front lip
    (LIP_D, LIP_H),    # top of lip, inside
    (0.0, LIP_H),      # top of lip, front
]

body = (
    cq.Workplane("YZ", origin=(-W / 2.0, 0, 0))
    .polyline(pts)
    .close()
    .extrude(W)
)

# soften every lengthwise edge of the profile
body = body.edges("|X").fillet(3.0)

# ---------------- charging cable notch in the lip ----------------
NOTCH_W = 18.0
NOTCH_R = 9.0
notch_box = (
    cq.Workplane("XY")
    .box(NOTCH_W, 18.0, 40.0, centered=(True, False, False))
    .translate((0.0, -5.0, 15.0))
)
notch_cyl = (
    cq.Workplane("YZ", origin=(-NOTCH_W / 2.0, 0.0, 0.0))
    .center(4.0, 15.0)
    .circle(NOTCH_R)
    .extrude(NOTCH_W)
)
body = body.cut(notch_box).cut(notch_cyl)

# ---------------- round the two open ends ----------------
body = body.faces(">X").edges().fillet(2.0)
body = body.faces("<X").edges().fillet(2.0)

result = body