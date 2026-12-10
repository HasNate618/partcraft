import math
import cadquery as cq

W, D          = 320.0, 240.0
H_FRONT       = 12.0
H_BACK        = 110.0
WALL          = 5.0
LIP_H, LIP_T  = 60.0, 8.0
FIL           = 4.0

SLOPE = (H_BACK - H_FRONT) / D
def top_z(y):
    return H_FRONT + SLOPE * y

def _unit(v):
    l = math.hypot(v[0], v[1])
    return (v[0] / l, v[1] / l)

def round_corner(prev_pt, corner, next_pt, r):
    a = _unit((prev_pt[0] - corner[0], prev_pt[1] - corner[1]))
    b = _unit((next_pt[0] - corner[0], next_pt[1] - corner[1]))
    theta = math.acos(max(-1.0, min(1.0, a[0] * b[0] + a[1] * b[1])))
    t = r / math.tan(theta / 2.0)
    d = r / math.sin(theta / 2.0)
    bis = _unit((a[0] + b[0], a[1] + b[1]))
    ctr = (corner[0] + d * bis[0], corner[1] + d * bis[1])
    t1 = (corner[0] + t * a[0], corner[1] + t * a[1])
    t2 = (corner[0] + t * b[0], corner[1] + t * b[1])
    m = _unit((corner[0] - ctr[0], corner[1] - ctr[1]))
    return t1, (ctr[0] + r * m[0], ctr[1] + r * m[1]), t2

def chk(shape, tag):
    if not shape.isValid():
        raise ValueError("INVALID AFTER: " + tag)

A = (0.0, 0.0); B = (D, 0.0); C = (D, H_BACK)
Dp = (LIP_T, top_z(LIP_T)); E = (LIP_T, LIP_H - FIL); F = (0.0, LIP_H - FIL)

tC1, mC, tC2 = round_corner(B, C, Dp, FIL)
tD1, mD, tD2 = round_corner(C, Dp, E, FIL)

profile = (cq.Workplane("YZ")
           .moveTo(*A).lineTo(*B).lineTo(*tC1).threePointArc(mC, tC2)
           .lineTo(*tD1).threePointArc(mD, tD2).lineTo(*E)
           .threePointArc((LIP_T - FIL, LIP_H), F).lineTo(*A).close())

body = profile.extrude(W)
chk(body.val(), "extrude")

body = body.edges("|Z").fillet(FIL)
chk(body.val(), "vertical fillets")

cav = (cq.Workplane("YZ")
       .polyline([(LIP_T, -2.0), (D - WALL, -2.0),
                  (D - WALL, top_z(D - WALL) - WALL),
                  (LIP_T, top_z(LIP_T) - WALL)])
       .close().extrude(W - 2 * WALL).translate((WALL, 0, 0)))
body = body.cut(cav)
chk(body.val(), "cavity cut")

pitch = W / 5
centres = [(pitch * (i + 0.5), 140.0) for i in range(5)]
body = body.cut(cq.Workplane("XY").pushPoints(centres).box(8.0, 30.0, 200))
chk(body.val(), "slot cuts")

result = body