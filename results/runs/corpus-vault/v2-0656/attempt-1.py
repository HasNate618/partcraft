import cadquery as cq
import math

W, D, H = 90.0, 70.0, 110.0
WALL = 3.0
TRAY_W, TRAY_D, TRAY_H = 60.0, 45.0, 30.0
TRAY_TOP = WALL + TRAY_H
TRAY_FRONT, TRAY_SIDE = -35.0, 33.0
BACK_Y, HOLD_Y, TOP_Y, CHAM_Z = 35.0, 13.0, 1.0, 45.0
HOLE_D, HOLE_DEPTH, HOLE_Y0, TILT = 14.0, 30.0, 19.0, 15.0
HOLE_X = [-30.0, -10.0, 10.0, 30.0]

profile = [(HOLD_Y, 0.0), (BACK_Y, 0.0), (BACK_Y, H), (TOP_Y, H), (TOP_Y, CHAM_Z), (HOLD_Y, TRAY_TOP)]
body = cq.Workplane("YZ", origin=(-W / 2, 0, 0)).polyline(profile).close().extrude(W)

tray = cq.Workplane("XY", origin=(0.0, (TRAY_FRONT + HOLD_Y) / 2.0, 0.0)).box(
    TRAY_SIDE * 2, HOLD_Y - TRAY_FRONT, TRAY_TOP, centered=(True, True, False))
body = body.union(tray)

pocket = cq.Workplane("XY", origin=(0.0, HOLD_Y - TRAY_D / 2.0, WALL)).box(
    TRAY_W, TRAY_D, TRAY_H, centered=(True, True, False))
body = body.cut(pocket)

t = math.radians(TILT)
hd = cq.Vector(0, -math.sin(t), -math.cos(t))
for x in HOLE_X:
    cyl = cq.Solid.makeCylinder(HOLE_D / 2, HOLE_DEPTH, cq.Vector(x, HOLE_Y0, H), hd)
    body = body.cut(cq.Workplane(obj=cyl))

for x, y in [(-18, -25), (0, -25), (18, -25), (-18, -8), (0, -8), (18, -8)]:
    body = body.cut(cq.Workplane("XY", origin=(x, y, -1)).circle(2).extrude(6))

result = body.val()