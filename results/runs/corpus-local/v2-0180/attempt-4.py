import math

import cadquery as cq
from cadquery.selectors import Selector


class PredSelector(Selector):
    """Select shapes whose bounding box / center satisfy a predicate."""

    def __init__(self, pred):
        super().__init__()
        self.pred = pred

    def select(self, objectList):
        return [o for o in objectList if self.pred(o.BoundingBox(), o.Center())]


def pick_edges(wp, pred):
    return wp.edges(PredSelector(pred))


def fillet_arc(A, B, C, r):
    """Tangent fillet at vertex B between segments B->A and B->C (2D, in (r,z))."""
    u = (A[0] - B[0], A[1] - B[1])
    lu = math.hypot(*u)
    u = (u[0] / lu, u[1] / lu)
    v = (C[0] - B[0], C[1] - B[1])
    lv = math.hypot(*v)
    v = (v[0] / lv, v[1] / lv)
    cos_t = max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1]))
    theta = math.acos(cos_t)
    t = r / math.tan(theta / 2.0)
    tin = (B[0] + u[0] * t, B[1] + u[1] * t)
    tout = (B[0] + v[0] * t, B[1] + v[1] * t)
    w = (u[0] + v[0], u[1] + v[1])
    lw = math.hypot(*w)
    w = (w[0] / lw, w[1] / lw)
    d = r / math.sin(theta / 2.0)
    o = (B[0] + w[0] * d, B[1] + w[1] * d)
    d1 = (tin[0] - o[0], tin[1] - o[1])
    d2 = (tout[0] - o[0], tout[1] - o[1])
    m = (d1[0] + d2[0], d1[1] + d2[1])
    lm = math.hypot(*m)
    mid = (o[0] + m[0] / lm * r, o[1] + m[1] / lm * r)
    return tin, mid, tout


# ---------------- parameters (mm) ----------------
R_BASE = 45.0      # 90 mm diameter base plate
BASE_T = 4.0       # plate thickness
H = 60.0           # overall height
R_BODY_BOT = 30.0  # body outer radius where it leaves the plinth
R_TOP = 23.0       # outer radius at the rim
BORE_MOUTH = 16.0  # interior mouth radius (32 mm)
SEAT_R = 10.0      # 20 mm grip seat at the floor
TAPER_H = 15.0     # length of the internal gripping taper
SLOT_W = 8.0
SLOT_H = 25.0

# ---------------- closed cross section (revolved about Z) ----------------
pts = [
    (0.0, 0.0),               # on axis, bottom
    (R_BASE, 0.0),            # plate outer, bottom
    (R_BASE, BASE_T),         # plate outer, top
    (R_BODY_BOT, BASE_T),     # shoulder to conical body
    (R_TOP, H),               # outer rim
    (BORE_MOUTH, H),          # inner rim
    (BORE_MOUTH, BASE_T + TAPER_H),  # taper start
    (SEAT_R, BASE_T),         # 20 mm grip seat at the floor
    (0.0, BASE_T),            # on axis, floor
]
radii = [0.0, 2.0, 1.5, 4.0, 3.0, 3.0, 3.0, 3.0, 0.0]

n = len(pts)
wp = cq.Workplane("XZ").moveTo(*pts[0])
for i in range(1, n):
    A, B, C = pts[i - 1], pts[i], pts[(i + 1) % n]
    r = radii[i]
    if r > 1e-9:
        tin, mid, tout = fillet_arc(A, B, C, r)
        wp = wp.lineTo(*tin).threePointArc(mid, tout)
    else:
        wp = wp.lineTo(*B)
wire = wp.close()

body = wire.revolve(360, (0, 0, 0), (0, 0, 1))
# spin the revolution seam away from the slot planes
body = body.rotate((0, 0, 0), (0, 0, 1), 45.0)

# ---------------- four drainage slots, base up 25 mm ----------------
for i in range(4):
    cutter = (
        cq.Workplane("XY")
        .box(46.0, SLOT_W, SLOT_H + 2.0, centered=(False, True, False))
        .translate((4.0, 0.0, -2.0))
        .rotate((0, 0, 0), (0, 0, 1), 90.0 * i)
    )
    body = body.cut(cutter)

# ---------------- fillet the slot edges ----------------
half = SLOT_W / 2.0
tol = 0.8
reach = 46.0


def slot_edge(bb, c):
    if bb.zmax > SLOT_H + 1.0 or bb.zmin < -1.0:
        return False
    slabs = [
        (bb.xmin > 4.0 - tol, bb.xmax < reach, bb.ymin > -half - tol, bb.ymax < half + tol),
        (bb.xmax < -4.0 + tol, bb.xmin > -reach, bb.ymin > -half - tol, bb.ymax < half + tol),
        (bb.ymin > 4.0 - tol, bb.ymax < reach, bb.xmin > -half - tol, bb.xmax < half + tol),
        (bb.ymax < -4.0 + tol, bb.ymin > -reach, bb.xmin > -half - tol, bb.xmax < half + tol),
    ]
    return any(all(s) for s in slabs)


print("slot edges selected:", len(pick_edges(body, slot_edge).edges().vals()))
body = pick_edges(body, slot_edge).fillet(1.5)

result = body

bb = result.val().BoundingBox()
print(f"bbox: {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f}")
print(f"volume: {result.val().Volume():.1f} mm^3")
print(f"solids: {len(result.solids().vals())}")
print(f"valid: {result.val().isValid()}")