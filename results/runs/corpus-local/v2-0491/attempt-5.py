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
rib_pts = [(LIP_Y,BASE_T),(D,BASE_T),(D,zceil(D)),(LIP_Y,zceil(LIP_Y))]
body = cq.Workplane("YZ").polyline(outer_pts).close().extrude(W)
cavity = cq.Workplane("YZ").workplane(offset=T).polyline(cav_pts).close().extrude(W-2*T)
shell = body.cut(cavity)
rib = cq.Workplane("YZ").workplane(offset=W/2-1.2).polyline(rib_pts).close().extrude(2.4)
rb = rib.val().BoundingBox()
print("RIB", rb.xmin, rb.xmax, rb.ymin, rb.ymax, rb.zmin, rb.zmax)
result = shell.union(rib).clean()