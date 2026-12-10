import cadquery as cq
from math import sin, cos, radians

# ---------------------------------------------------------------- parameters
TH = radians(20.0)          # lean-back angle, measured from vertical
S, C = sin(TH), cos(TH)

W      = 90.0    # overall width (Y)
BD     = 85.0    # base depth (X)
BT     = 10.0    # base plate thickness
LIP_T  = 12.0    # front lip thickness
LIP_H  = 30.0    # front lip height
P0X, P0Z = 26.0, BT   # lowest point of the phone contact plane
TP     = 14.0    # backrest plate thickness (perpendicular)
ZTOP   = 100.0   # overall height

# reference point on the rear face of the backrest
BX = P0X + TP * C
BZ = P0Z - TP * S

def x_contact(z):   # front (phone) face of the backrest
    return P0X + (z - P0Z) * S / C

def x_back(z):      # outer face of the backrest
    return BX + (z - BZ) * S / C

# ---------------------------------------------------------------- side profile
pts = [
    (0.0, 0.0),                     # front bottom
    (BD, 0.0),                      # back bottom
    (BD, BT),                       # back top of base plate
    (x_back(BT), BT),               # base top meets backrest outer face
    (x_back(ZTOP), ZTOP),           # top of backrest (rear corner)
    (x_contact(ZTOP), ZTOP),        # top of backrest (front corner)
    (P0X, BT),                      # bottom of the phone seating corner
    (LIP_T, BT),                    # ledge in front of the phone
    (LIP_T, LIP_H),                 # inner top of front lip
    (0.0, LIP_H),                   # outer top of front lip
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(W)
)

# centre the part on Y
bb = body.val().BoundingBox()
body = body.translate((0.0, -(bb.ymin + bb.ymax) / 2.0, 0.0))

# ---------------------------------------------------------------- softening
body = body.edges("|Z").fillet(8.0)      # rounded footprint corners
body = body.edges("|Y").fillet(2.5)      # softened profile edges

# ---------------------------------------------------------------- cable notch
notch = (
    cq.Workplane("XY")
    .box(18.0, 16.0, 24.0, centered=(True, True, False))
    .translate((7.0, 0.0, BT))
)
body = body.cut(notch)

result = body