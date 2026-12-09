import cadquery as cq
import math

W, H = 90.0, 110.0
WALL = 3.0
TRAY_W, TRAY_D, TRAY_H = 60.0, 45.0, 30.0
TRAY_TOP = WALL + TRAY_H
TRAY_FRONT, TRAY_SIDE = -35.0, 33.0
BACK_Y, HOLD_Y, TOP_Y, CHAM_Z = 35.0, 13.0, 1.0, 45.0
HOLE_D, HOLE_DEPTH, HOLE_Y0 = 14.0, 30.0, 19.0
TILT = 15.0
HOLE_X = [-30.0, -10.0, 10.0, 30.0]

t = math.radians(TILT)
st, ct = math.sin(t), math.cos(t)

# top face is perpendicular to the sockets: front edge at Z=110, sloping down to the back
top_back_z = H - (BACK_Y - TOP_Y) * st / ct     # 100.89
edge_cham = 3.0                                  # 45 deg chamfer on the front top edge

profile = [
    (HOLD_Y, 0.0),
    (BACK_Y, 0.0),
    (BACK_Y, top_back_z),
    (TOP_Y + edge_cham, H - edge_cham),          # chamfer start on the sloped top
    (TOP_Y, H - edge_cham - edge_cham),          # chamfer down the front face
    (TOP_Y, CHAM_Z),
    (HOLD_Y, TRAY_TOP),
]
body = cq.Workplane("YZ", origin=(-W / 2, 0, 0)).polyline(profile).close().extrude(W)

tray = cq.Workplane("XY", origin=(0.0, (TRAY_FRONT + HOLD_Y) / 2.0, 0.0)).box(
    TRAY_SIDE * 2, HOLD_Y - TRAY_FRONT, TRAY_TOP, centered=(True, True, False))
body = body.union(tray)

pocket = cq.Workplane("XY", origin=(0.0, HOLD_Y - TRAY_D / 2.0, WALL)).box(
    TRAY_W, TRAY_D, TRAY_H, centered=(True, True, False))
body = body.cut(pocket)

# socket entry centre lies on the sloped top face
entry_z = H - (HOLE_Y0 - TOP_Y) * st / ct
hd = cq.Vector(0, -st, -ct)
for x in HOLE_X:
    cyl = cq.Solid.makeCylinder(HOLE_D / 2, HOLE_DEPTH, cq.Vector(x, HOLE_Y0, entry_z), hd)
    body = body.cut(cq.Workplane(obj=cyl))

for x, y in [(-18, -25), (0, -25), (18, -25), (-18, -8), (0, -8), (18, -8)]:
    body = body.cut(cq.Workplane("XY", origin=(x, y, -1)).circle(2).extrude(6))

result = body.val()