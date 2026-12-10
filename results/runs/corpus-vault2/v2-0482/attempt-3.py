import cadquery as cq
import math

W, D, H = 170.0, 105.0, 135.0
WALL = 8.0
TILT = 20.0
SHELF_Z, LIP_T, LIP_H, GAP = 15.0, 8.0, 35.0, 18.0

t = math.radians(TILT)
ix0, iz0 = LIP_T + GAP, SHELF_Z
iy1 = ix0 + (H - iz0) * math.tan(t)
print("iy1 =", iy1)

outer_pts = [(0.0,0.0),(D,0.0),(D,H),(iy1,H),(ix0,iz0),(LIP_T,SHELF_Z),(LIP_T,LIP_H),(0.0,LIP_H)]
body = cq.Workplane("YZ").polyline(outer_pts).close().extrude(W/2.0, both=True)
print("outer volume (expect ~1461048):", body.val().Volume())

ixi = ix0 + WALL*math.cos(t)
izi = iz0 - WALL*math.sin(t)
yc0 = ixi + (0.0-izi)/math.cos(t)*math.sin(t)
yct = ixi + ((H-WALL)-izi)/math.cos(t)*math.sin(t)
print("cav pts:", yc0, yct)

cav = cq.Workplane("YZ").polyline([(yc0,0.0),(D-WALL,0.0),(D-WALL,H-WALL),(yct,H-WALL)]).close().extrude(W/2.0-WALL, both=True)
print("cavity volume (expect ~967950):", cav.val().Volume())

body = body.cut(cav)
print("net (expect ~493100):", body.val().Volume())

result = body