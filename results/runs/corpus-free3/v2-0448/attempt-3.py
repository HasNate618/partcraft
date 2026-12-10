import cadquery as cq

W = 320.0
D = 240.0
HF = 12.0
HB = 110.0
WALL = 5.0
LIP_H = 60.0
LIP_T = 8.0
F = 4.0

dy = HB - HF
# deck plane:  dy*y - D*z + D*HF = 0 ; unit normal len
import math
nl = math.hypot(dy, D)

def zdeck(y):
    return HF + dy * y / D

def zinner(y):
    # deck plane offset 5 mm downward (perpendicular)
    return (dy * y + D * HF - WALL * nl) / D

# ---------------- outer envelope: wedge + front lip in one profile ----------------
prof = [(0.0, 0.0), (D, 0.0), (D, HB), (LIP_T, zdeck(LIP_T)), (LIP_T, LIP_H), (0.0, LIP_H)]

outer = (
    cq.Workplane("YZ")
    .polyline(prof)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0.0, 0.0))
    .val()
)

# fillet every edge that is not on the bottom (print-bed) rim
edges = [e for e in outer.Edges() if e.BoundingBox().zmax > 0.5]
body = cq.Workplane("XY").add(outer).newObject(edges).fillet(F)

# ---------------- hollow cavity, open underside ----------------
cav_prof = [
    (WALL, -2.0),
    (D - WALL, -2.0),
    (D - WALL, zinner(D - WALL)),
    (WALL, zinner(WALL)),
]
cavity = (
    cq.Workplane("YZ")
    .polyline(cav_prof)
    .close()
    .extrude(W - 2 * WALL)
    .translate((-(W - 2 * WALL) / 2.0, 0.0, 0.0))
)

result = body.cut(cavity)

# ---------------- five ventilation slots 30 x 8 ----------------
for xc in (-128.0, -64.0, 0.0, 64.0, 128.0):
    cutter = (
        cq.Workplane("XY")
        .box(8.0, 30.0, HB + 40.0, centered=(True, True, False))
        .translate((xc, 120.0, -5.0))
    )
    result = result.cut(cutter)

result = result.clean()