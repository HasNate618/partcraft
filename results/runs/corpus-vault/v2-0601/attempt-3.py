import cadquery as cq
import math

rad = math.radians(20)
T = math.tan(rad)
C = math.cos(rad)
S = math.sin(rad)

BASE_T = 16.0
W = 150.0
D = 125.0
H = 100.0
XS = 74.0
SLOT = 12.0
LIP_T = 15.0
LIP_TOP = 46.0

P1 = lambda z: XS + (z - BASE_T) * T
P2 = lambda z: XS - SLOT / C + (z - BASE_T) * T
P3 = lambda z: P2(z) - LIP_T / C
z_floor = BASE_T - SLOT * S

profile = [
    (0.0, 0.0), (D, 0.0), (D, H), (P1(H), H),
    (P1(z_floor), z_floor), (P2(BASE_T), BASE_T),
    (P2(LIP_TOP), LIP_TOP), (P3(LIP_TOP), LIP_TOP), (P3(BASE_T), BASE_T),
]

body = (cq.Workplane("XZ").polyline(profile).close().extrude(W).translate((0, W / 2.0, 0)))
bb = body.val().BoundingBox()
xs = [v.X for v in body.vertices().vals()]
zs = [v.Z for v in body.vertices().vals()]
ys = [v.Y for v in body.vertices().vals()]
raise ValueError(
    "BB x=%.2f..%.2f y=%.2f..%.2f z=%.2f..%.2f | verts x=%.2f..%.2f y=%.2f..%.2f z=%.2f..%.2f n=%d vol=%.0f"
    % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax,
       min(xs), max(xs), min(ys), max(ys), min(zs), max(zs),
       len(xs), body.val().Volume())
)