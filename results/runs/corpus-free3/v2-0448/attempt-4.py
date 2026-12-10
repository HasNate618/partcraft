import cadquery as cq
import math

W = 320.0
D = 240.0
HF = 12.0
HB = 110.0
WALL = 5.0
LIP_H = 60.0
LIP_T = 8.0
F = 4.0

dy = HB - HF
nl = math.hypot(dy, D)          # length of the deck-plane normal (in YZ)

def zdeck(y):
    return HF + dy * y / D

def zinner(y):
    # deck plane offset WALL mm perpendicular downwards
    return (dy * y + D * HF - WALL * nl) / D

# ---------------- wedge body ----------------
outer = (
    cq.Workplane("YZ")
    .polyline([(0.0, 0.0), (D, 0.0), (D, HB), (0.0, HF)])
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0.0, 0.0))
    .val()
)
edges = [e for e in outer.Edges() if e.BoundingBox().zmax > 0.5]
body = cq.Workplane("XY").add(outer).newObject(edges).fillet(F)

# ---------------- hollow, open underside ----------------
cavity = (
    cq.Workplane("YZ")
    .polyline([(WALL, -2.0), (D - WALL, -2.0),
               (D - WALL, zinner(D - WALL)), (WALL, zinner(WALL))])
    .close()
    .extrude(W - 2 * WALL)
    .translate((-(W - 2 * WALL) / 2.0, 0.0, 0.0))
)
body = body.cut(cavity)

# ---------------- five 30 x 8 ventilation slots ----------------
for xc in (-128.0, -64.0, 0.0, 64.0, 128.0):
    body = body.cut(
        cq.Workplane("XY")
        .box(8.0, 30.0, HB + 40.0, centered=(True, True, False))
        .translate((xc, 120.0, -5.0))
    )

# ---------------- 60 mm front lip, fully rounded (r = 4 = LIP_T/2) ----------------
zc = LIP_H - F                     # centre height of the top rounding
xr = (W - LIP_T) / 2.0             # centre of the rounded ends

lip = cq.Workplane("XY").slot2D(W, LIP_T).extrude(zc).translate((0.0, LIP_T / 2.0, 0.0))
lip = lip.union(
    cq.Workplane("YZ").center(LIP_T / 2.0, zc).circle(F).extrude(W - LIP_T)
    .translate((-xr, 0.0, 0.0))
)
for xs in (-xr, xr):
    lip = lip.union(cq.Workplane("XY").sphere(F).translate((xs, LIP_T / 2.0, zc)))

result = body.union(lip).clean()