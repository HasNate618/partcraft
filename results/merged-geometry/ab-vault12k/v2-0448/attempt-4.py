import cadquery as cq
import math

W, D = 320.0, 240.0
H_FRONT, H_BACK = 12.0, 110.0
LIP_H, LIP_T, R = 60.0, 8.0, 4.0
SLOPE = (H_BACK - H_FRONT) / D

def ztop(y):
    return H_FRONT + SLOPE * y

pts = [(0.0, 0.0), (D, 0.0), (D, H_BACK), (LIP_T, ztop(LIP_T)), (LIP_T, LIP_H)]
part = (cq.Workplane("YZ", origin=(-W / 2.0, 0, 0))
        .moveTo(*pts[0]).lineTo(*pts[1]).lineTo(*pts[2]).lineTo(*pts[3])
        .lineTo(*pts[4])
        .threePointArc((LIP_T / 2.0, LIP_H + R), (0.0, LIP_H))
        .close().extrude(W))

def ok(wp):
    try:
        return bool(wp.val().isValid()) and len(wp.solids().vals()) == 1
    except Exception:
        return False

def try_fillet(wp, edges, r):
    try:
        cand = wp.newObject(edges).fillet(r)
        if ok(cand):
            return cand
    except Exception:
        pass
    return wp

part = try_fillet(part, [e for e in part.edges("|X").vals()], R)   # longitudinal
base_vol = part.val().Volume()

side = [e for e in part.edges().vals()
        if abs(abs(e.Center().x) - W / 2.0) < 1e-6 and abs(e.Center().z - LIP_H) > 1e-6]

# report which radius is achievable through the volume of the result
for r in (R, 3.0, 2.0, 1.0):
    new = try_fillet(part, side, r)
    if new is not part:
        part = new
        break

result = part