import cadquery as cq
from math import tan, sin, cos, radians

A = radians(12.0)          # lid lean-back angle
t = tan(A)
BASE_H = 6.0
W, D = 140.0, 100.0


def fy(z, y0, z0=6.0):
    """y of a plane tilted 12 deg back (top toward -Y) through (y0,z0)."""
    return y0 - t * (z - z0)


# ---------------- base plate ----------------
res = (cq.Workplane("XY")
       .box(W, D, BASE_H, centered=(True, True, False))
       .translate((0.0, 3.0, 0.0))
       .edges("|Z").fillet(16.0))

# ---------------- tall rear backrest ----------------
ZT = 175.0
THK = 12.25                # y-offset of a 12 mm thick plate
zb = 2.0                   # plate is sunk into the base
ytf = fy(ZT, 16.0)
ybf = fy(zb, 16.0)
back = (cq.Workplane("YZ")
        .polyline([(ybf, zb), (ytf, ZT), (ytf - THK, ZT), (ybf - THK, zb)]).close()
        .extrude(120.0)
        .translate((-60.0, 0.0, 0.0)))

# ---------------- front lip: forms the capture slot ----------------
ZL = 70.0
LT = 8.2
ylt = fy(ZL, 32.0)
ylb = fy(zb, 32.0)
lip = (cq.Workplane("YZ")
       .polyline([(ylb, zb), (ylt, ZL), (ylt + LT, ZL), (ylb + LT, zb)]).close()
       .extrude(120.0)
       .translate((-60.0, 0.0, 0.0)))

res = res.union(back).union(lip)

# ---------------- lightening window in the backrest ----------------
nrm = cq.Vector(0.0, -cos(A), -sin(A))
org = cq.Vector(0.0, fy(92.0, 16.0), 92.0)
win = (cq.Workplane(cq.Plane(origin=org, xDir=(1.0, 0.0, 0.0), normal=nrm))
       .ellipse(34.0, 56.0)
       .extrude(40.0, both=True))
res = res.cut(win)

# ---------------- soften exposed top edges ----------------
try:
    res = res.fillet(4.0, res.edges(
        cq.selectors.BoxSelector((-100, -100, ZT - 6), (100, 100, ZT + 6))))
except Exception:
    pass

try:
    res = res.fillet(3.0, res.edges(
        cq.selectors.BoxSelector((-100, -100, ZL - 5), (100, 100, ZL + 5))))
except Exception:
    pass

result = res