import cadquery as cq
import math

# ---- parameters (mm) ----
L, W, H, T = 100.0, 42.0, 30.0, 2.5     # length, width, back height, nose thickness
RC = 9.0                                 # plan corner radius
HOLE_D, HOLE_Y, HOLE_Z = 7.0, 36.0, 16.0

# slope basis: P0 = front tip of top face, P1 = back top edge
P0 = (-L / 2.0, T)
P1 = ( L / 2.0, H)
dy, dz = P1[0] - P0[0], P1[1] - P0[1]
sl = math.hypot(dy, dz)
d = (dy / sl, dz / sl)          # along slope (front -> back)
n = (-dz / sl, dy / sl)         # outward normal of slope face

def at(s, h=0.0):
    """point on slope: arclength s from front tip, offset h along normal"""
    return (P0[0] + d[0] * s + n[0] * h,
            P0[1] + d[1] * s + n[1] * h)

# ---- side profile (in Y-Z plane) ----
tooth_h, ramp, flat = 1.8, 2.5, 4.0
centers = [22, 34, 46, 58, 70, 82]

pts = [(-L / 2.0, 0.0), (L / 2.0, 0.0), (L / 2.0, H)]   # bottom, up the back
for c in reversed(centers):                              # gripper teeth, back -> front
    a = c + ramp + flat / 2.0
    pts += [at(a), at(a - ramp, tooth_h),
            at(a - ramp - flat, tooth_h),
            at(a - ramp - flat - ramp, 0.0)]
pts.append(at(0.0))                                      # nose

body = cq.Workplane("YZ").polyline(pts).close().extrude(W / 2.0, both=True)

# ---- plan envelope gives rounded vertical corners for free ----
plan = (cq.Workplane("XY").workplane(offset=-10)
        .rect(W, L).extrude(60)
        .edges("|Z").fillet(RC))

solid = body.intersect(plan)

# ---- lanyard / hanging hole through the thick end ----
hole = cq.Solid.makeCylinder(HOLE_D / 2.0, W + 4.0,
                             cq.Vector(-W / 2.0 - 2.0, HOLE_Y, HOLE_Z),
                             cq.Vector(1, 0, 0))
solid = solid.cut(hole)

# break the floor-contact edge so the first layer prints cleanly
try:
    solid = solid.edges(cq.selectors.NearestToPointSelector((0, 0, 0))).chamfer(0.001)
    solid = solid
except Exception:
    pass
result = solid