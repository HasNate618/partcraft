import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 220.0, 160.0, 180.0      # overall envelope
WALL, FLOOR = 3.0, 4.0             # shell thicknesses
FOOT_H, FOOT, FOOT_INSET = 20.0, 30.0, 4.0
LIP_H, LIP_OUT, RIM_R = 30.0, 6.0, 6.0

BODY_H = H - FOOT_H                # 160: shell sits on the feet

# ---------------- main shell ----------------
body = (cq.Workplane("XY")
        .box(W, D, BODY_H, centered=(True, True, False))
        .translate((0, 0, FOOT_H)))

# ---------------- lip: 30 mm tall flared rim, 6 mm proud at the top ----------------
lip = (cq.Workplane("XY")
       .rect(W, D)
       .workplane(offset=LIP_H)
       .rect(W + 2 * LIP_OUT, D + 2 * LIP_OUT)
       .loft(ruled=True)
       .translate((0, 0, H - LIP_H)))

# ---------------- four corner feet ----------------
fx = W / 2 - FOOT_INSET - FOOT / 2
fy = D / 2 - FOOT_INSET - FOOT / 2
for sx in (-1, 1):
    for sy in (-1, 1):
        body = body.union(
            cq.Workplane("XY")
            .box(FOOT, FOOT, FOOT_H, centered=(True, True, False))
            .translate((sx * fx, sy * fy, 0))
        )

body = body.union(lip)

# ---------------- hollow out ----------------
cavity = (cq.Workplane("XY")
          .box(W - 2 * WALL, D - 2 * WALL, H + 10, centered=(True, True, False))
          .translate((0, 0, FOOT_H + FLOOR)))
body = body.cut(cavity)

# ---------------- 6 mm rounded rim top edge ----------------
ox, oy = (W + 2 * LIP_OUT) / 2, (D + 2 * LIP_OUT) / 2
top_outer = [
    e for e in body.edges().vals()
    if abs(e.Center().z - H) < 1e-6
    and (abs(e.Center().x) > ox - 1.0 or abs(e.Center().y) > oy - 1.0)
]
try:
    body = body.fillet(RIM_R, edgeList=top_outer)
except TypeError:
    body = cq.Workplane(obj=body.val().fillet(RIM_R, top_outer))

result = body