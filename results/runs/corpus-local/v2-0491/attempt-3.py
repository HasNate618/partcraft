import cadquery as cq
from math import tan, radians, cos
W, D = 300.0, 200.0
S = tan(radians(20.0)); CS = cos(radians(20.0))
Z0, LIP_Y, LIP_TOP = 10.0, 5.0, 28.0
T, BASE_T = 3.0, 3.0
H_BACK = Z0 + S*D
def zceil(y): return Z0 + S*y - T/CS
outer_pts = [(0,0),(D,0),(D,H_BACK),(LIP_Y, Z0+S*LIP_Y),(LIP_Y,LIP_TOP),(0,LIP_TOP)]
YC1 = D+15.0
cav_pts = [(LIP_Y,BASE_T),(YC1,BASE_T),(YC1,zceil(YC1)),(LIP_Y,zceil(LIP_Y))]
cav = cq.Workplane("YZ").workplane(offset=T).polyline(cav_pts).close().extrude(W-2*T)
cb = cav.val().BoundingBox()
print("cav bb", cb.xmin, cb.xmax, cb.ymin, cb.ymax, cb.zmin, cb.zmax)
result = cav