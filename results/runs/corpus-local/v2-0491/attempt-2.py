import cadquery as cq
from math import tan, radians, cos
W, D = 300.0, 200.0
S = tan(radians(20.0)); CS = cos(radians(20.0))
Z0, LIP_Y, LIP_TOP = 10.0, 5.0, 28.0
T, BASE_T = 3.0, 3.0
H_BACK = Z0 + S*D
outer_pts = [(0,0),(D,0),(D,H_BACK),(LIP_Y, Z0+S*LIP_Y),(LIP_Y,LIP_TOP),(0,LIP_TOP)]
sol = cq.Workplane("YZ").polyline(outer_pts).close().extrude(W)
bb = sol.val().BoundingBox()
result = sol
print("bb", bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)