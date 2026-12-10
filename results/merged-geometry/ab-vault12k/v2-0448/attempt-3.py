import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W, D = 320.0, 240.0            # width (X), depth (Y)
H_FRONT, H_BACK = 12.0, 110.0  # top surface height front / back
WALL = 5.0                     # wall thickness
LIP_H, LIP_T = 60.0, 8.0       # front lip height / thickness
R = 4.0                        # fillet radius
N_SLOT, SLOT_W, SLOT_D = 5, 30.0, 8.0
SLOT_Y = 124.0                 # slot centre along the slope

SLOPE = (H_BACK - H_FRONT) / D
THETA = math.atan(SLOPE)
SIN, COS = math.sin(THETA), math.cos(THETA)

def ztop(y):
    return H_FRONT + SLOPE * y

def zinner(y):
    """inner top surface = outer slope offset WALL perpendicular inwards"""
    return ztop(y) - WALL * (SLOPE * SIN + COS)

# ---------------- outer wedge solid ----------------
pts = [(0.0, 0.0), (D, 0.0), (D, H_BACK), (LIP_T, ztop(LIP_T)), (LIP_T, LIP_H)]
part = (cq.Workplane("YZ", origin=(-W / 2.0, 0, 0))
        .moveTo(*pts[0]).lineTo(*pts[1]).lineTo(*pts[2]).lineTo(*pts[3])
        .lineTo(*pts[4])
        .threePointArc((LIP_T / 2.0, LIP_H + R), (0.0, LIP_H))   # rounded lip top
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
    except Exception as ex:
        print("fillet fail r=", r, ex)
    return wp

# 1) longitudinal edges (front bottom, back bottom, back top, lip/ramp crease)
part = try_fillet(part, [e for e in part.edges("|X").vals()], R)

# 2) side-face perimeter edges, skip the two tangent lines of the lip round
side = [e for e in part.edges().vals()
        if abs(abs(e.Center().x) - W / 2.0) < 1e-6 and abs(e.Center().z - LIP_H) > 1e-6]
for r in (R, 3.0, 2.0):
    new = try_fillet(part, side, r)
    if new is not part:
        part = new
        break

# ---------------- open underside: 5 mm walls ----------------
cav = [(LIP_T, -1.0), (D - WALL, -1.0),
       (D - WALL, zinner(D - WALL)), (LIP_T, zinner(LIP_T))]
cutter = (cq.Workplane("YZ", origin=(-W / 2.0 + WALL, 0, 0))
          .moveTo(*cav[0]).lineTo(*cav[1]).lineTo(*cav[2]).lineTo(*cav[3])
          .close().extrude(W - 2.0 * WALL))
cand = part.cut(cutter)
if ok(cand):
    part = cand
else:
    print("cavity cut rejected")

# ---------------- five ventilation slots, cut normal to the ramp ----------------
pitch = W / float(N_SLOT)
zc = 0.5 * (ztop(SLOT_Y) + zinner(SLOT_Y))
for i in range(N_SLOT):
    xi = (i - (N_SLOT - 1) / 2.0) * pitch
    tool = (cq.Workplane("XY").box(SLOT_W, SLOT_D, 40.0)
            .rotate((0, 0, 0), (1, 0, 0), math.degrees(THETA))
            .translate((xi, SLOT_Y, zc)))
    cand = part.cut(tool)
    if ok(cand):
        part = cand
    else:
        print("slot cut rejected", i)

result = part