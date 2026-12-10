import cadquery as cq

L, W, H, H_TIP = 160.0, 60.0, 45.0, 6.0
SLOPE = (H - H_TIP) / L

# ---------------- main wedge body ----------------
body = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (L, 0), (L, H_TIP), (0, H)])
    .close()
    .extrude(W / 2.0, both=True)
)

# soften the two long edges of the sloped top face
top_edges = [
    e for e in body.edges().vals()
    if abs(e.tangentAt(0).x) > 0.99 and e.Center().z > 10.0
]
body = body.fillet(4.0, top_edges)

# ---------------- ballast cavity (open underside, 30 mm deep) ----------------
C0, C1, CD, TW, CHW = 30.0, 120.0, 30.0, 5.0, 24.0
xk = (H - TW - CD) / SLOPE          # where the flat 30 mm ceiling meets the slope
zf = H - SLOPE * C1 - TW            # ceiling height at the front end of the cavity
cavity = (
    cq.Workplane("XZ")
    .polyline([(C0, 0), (C0, CD), (xk, CD), (C1, zf), (C1, 0)])
    .close()
    .extrude(CHW, both=True)
)
body = body.cut(cavity)

# ---------------- 12 mm lanyard hole through the tall end ----------------
lanyard = cq.Workplane("XZ").moveTo(14.0, 30.0).circle(6.0).extrude(40.0, both=True)
body = body.cut(lanyard)

# ---------------- 10 mm rubber-grip slot across the base ----------------
slot = cq.Workplane("XY").center(135.0, 0.0).rect(10.0, W + 4).extrude(4.0)
body = body.cut(slot)

result = body