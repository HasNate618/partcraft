import cadquery as cq
from math import radians, tan, sin, cos

# ---------------- parameters (mm) ----------------
W = 240.0          # overall width  (X)
D = 110.0          # overall depth  (Y)
H = 100.0          # overall height (Z)
BASE_T = 10.0      # base plate thickness
WALL = 4.0         # wall thickness between slots
SLOT_GAP = 13.0    # slot width measured perpendicular to the tilt
PITCH = 70.0       # slot centre spacing
TILT = 18.0        # tilt from vertical  ->  72 deg from horizontal
LIP_H = 35.0       # front lip height
B_Y = 8.0          # y of the slot back plane at z = BASE_T
CH_X = 210.0       # cable channel width (X)
CH_TOP = 45.0      # z of the channel opening top at the back face
CORNER_R = 6.0

a = radians(TILT)
t = tan(a)
SLOT_X = PITCH - WALL          # 66 mm wide slots
XCS = (-PITCH, 0.0, PITCH)

Fy = B_Y - SLOT_GAP * cos(a)   # slot front plane passes through (Fy, Fz)
Fz = BASE_T + SLOT_GAP * sin(a)

def y_front(z):
    return Fy + (z - Fz) * t

def y_back(z):
    return B_Y + (z - BASE_T) * t

# ---------------- body ----------------
body = (cq.Workplane("XY")
        .box(W, D, H, centered=(True, True, False))
        .edges("|Z").fillet(CORNER_R))

# ---------------- three tilted slots ----------------
for xc in XCS:
    cutter = (cq.Workplane("XY")
              .box(SLOT_X, SLOT_GAP, 400, centered=(True, True, False))
              .translate((0, -SLOT_GAP / 2.0, 0))
              .rotate((0, 0, 0), (1, 0, 0), -TILT)
              .translate((xc, B_Y, BASE_T)))
    body = body.cut(cutter)

# ---------------- open front above the lip ----------------
front = (cq.Workplane("YZ", origin=(-(W / 2 + 1), 0, 0))
         .polyline([(-55, 10), (-30, 35), (y_front(LIP_H), LIP_H),
                    (y_front(H), H), (60, H), (60, 10)])
         .close()
         .extrude(W + 2))
body = body.cut(front)

# ---------------- cable channel across the back ----------------
ch = (cq.Workplane("YZ", origin=(-CH_X / 2, 0, 0))
      .polyline([(B_Y, BASE_T), (y_back(22.0), 22.0),
                 (55, CH_TOP), (55, BASE_T)])
      .close()
      .extrude(CH_X))
body = body.cut(ch)

result = body