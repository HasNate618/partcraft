import cadquery as cq
import math

S = math.sqrt(0.5)          # sin/cos of 45 deg
W = 160.0                   # width  (X)
D = 100.0                   # depth  (Y)
BASE = 8.0                  # base thickness
TOPZ = 80.0                 # height of flat top face
RAMY = 72.0                 # horizontal run of the 45 deg ramp (72 -> 45 deg)
LIP_T = 8.0                 # rear lip thickness (Y)
LIP_H = 5.0                 # rear lip height above top face
FIL = 3.0                   # fillet radius
DEPTH = 40.0                # insert depth, measured along hole axis

# ---- main profile in the YZ plane (y, z) -------------------------------
prof = [
    (0.0, 0.0),                          # front bottom
    (D, 0.0),                            # back bottom
    (D, TOPZ + LIP_H),                   # back top (top of rear lip)
    (D - LIP_T, TOPZ + LIP_H),           # lip top front
    (D - LIP_T, TOPZ),                   # lip front bottom (concave)
    (RAMY, TOPZ),                        # top of 45 deg ramp
    (0.0, BASE),                         # bottom of 45 deg ramp
]

body = cq.Workplane("YZ").polyline(prof).close().extrude(W)

# fillet the four vertical corner edges
body = body.edges("|Z").fillet(FIL)


def fillet_x(part, y, z, r):
    """fillet the single X-parallel edge whose section is at (y, z)"""
    sel = part.edges("|X").filter(
        lambda e: abs(e.Center().y - y) < 0.3 and abs(e.Center().z - z) < 0.3
    )
    return sel.fillet(r)


# valley at the foot of the ramp, ridge at the top of the ramp,
# valley where the top face meets the rear lip, ridge on the lip's back top
body = fillet_x(body, 0.0, BASE, FIL)
body = fillet_x(body, RAMY, TOPZ, FIL)
body = fillet_x(body, D - LIP_T, TOPZ, FIL)
body = fillet_x(body, D, TOPZ + LIP_H, FIL)

# ---- 24 holes, perpendicular to the 45 deg ramp ------------------------
# u = distance along the sloping face measured from its lower edge
row_a_x = [18.0, 43.0, 68.0, 93.0, 118.0, 143.0]
row_b_x = [27.0, 52.0, 77.0, 102.0, 127.0, 152.0]
layout = [
    (44.0, row_a_x, [6.0, 8.0, 10.0, 12.0, 10.0, 8.0]),
    (59.0, row_b_x, [4.0, 6.0, 8.0, 10.0, 8.0, 4.0]),
    (74.0, row_a_x, [5.0, 7.0, 9.0, 11.0, 9.0, 7.0]),
    (88.0, row_b_x, [4.0, 5.0, 6.0, 8.0, 6.0, 5.0]),
]

out_n = cq.Vector(0.0, -S, S)      # outward normal of the ramp face
in_d = cq.Vector(0.0, S, -S)       # drilling direction (into the block)

cutters = []
for u, xs, ds in layout:
    for x, d in zip(xs, ds):
        # a point on the ramp face, pushed 1 mm out along the normal
        ctr = cq.Vector(x, S * u, BASE + S * u) + out_n * 1.0
        wire = cq.Wire.makeCircle(d / 2.0, ctr, out_n)
        face = cq.Face.makeFromWires(wire)
        sol = cq.Solid.extrudeLinear(face, in_d * (DEPTH + 1.0))
        cutters.append(sol)

cutter = cq.Compound.makeCompound(cutters)
result = body.cut(cutter)