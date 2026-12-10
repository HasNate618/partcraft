import cadquery as cq
import math

W, D = 320.0, 240.0
H_FRONT, H_BACK = 12.0, 110.0
LIP_H, LIP_T, R = 60.0, 8.0, 4.0
SLOPE = (H_BACK - H_FRONT) / D

def ztop(y):
    return H_FRONT + SLOPE * y

pts = [(0.0, 0.0), (D, 0.0), (D, H_BACK), (LIP_T, ztop(LIP_T)), (LIP_T, LIP_H)]
outer = (cq.Workplane("YZ", origin=(-W / 2.0, 0, 0))
         .moveTo(*pts[0]).lineTo(*pts[1]).lineTo(*pts[2]).lineTo(*pts[3])
         .lineTo(*pts[4])
         .threePointArc((LIP_T / 2.0, LIP_H + R), (0.0, LIP_H))
         .close().extrude(W))

print("plain valid:", outer.val().isValid())

keep = [e for e in outer.edges().vals() if abs(e.Center().z - LIP_H) > 1e-6]
print("edges kept:", len(keep))
f1 = outer.newObject(keep).fillet(R)
print("fillet all-but-tangent valid:", f1.val().isValid())

# also try: only the longitudinal edges
long_edges = [e for e in outer.edges("|X").vals()]
f2 = outer.newObject(long_edges).fillet(R)
print("fillet long edges valid:", f2.val().isValid())

# also try: only the side-face perimeter edges
side = [e for e in outer.edges().vals() if abs(abs(e.Center().x) - W / 2.0) < 1e-6]
print("side edges:", len(side))
f3 = outer.newObject(side).fillet(R)
print("fillet side edges valid:", f3.val().isValid())

result = f2