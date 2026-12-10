import cadquery as cq

# ---- parameters (mm) ----
R_OUT     = 70.0   # 140 outer dia
R_RIM_IN  = 67.0   # rim 3 mm thick -> 134 dia bore above the shelf
R_SEAT    = 55.0   # 110 dia inner seat / reservoir bore
H         = 18.0   # overall height of the saucer body
Z_SHELF   = 8.0    # height of the pot seat shelf (4 mm reservoir above the base)
BASE_T    = 4.0    # base thickness
R_HOLE    = 3.0    # 6 mm central drainage hole
FOOT_R    = 5.0    # feet 10 mm wide
FOOT_POS  = 60.0   # feet centre radius
FOOT_H    = 3.0    # feet project 3 mm below the base

# ---- revolved cross section, all corners filleted in 2D ----
prof = (
    cq.Workplane("XZ")
    .moveTo(R_HOLE, 0)
    .lineTo(R_OUT, 0)
    .lineTo(R_OUT, H)
    .lineTo(R_RIM_IN, H)
    .lineTo(R_RIM_IN, Z_SHELF)
    .lineTo(R_SEAT, Z_SHELF)
    .lineTo(R_SEAT, BASE_T)
    .lineTo(R_HOLE, BASE_T)
    .close()
)

def fv(wp, u, v, r):
    return wp.vertices(cq.selectors.NearestToPointSelector((u, 0.0, v))).fillet2D(r)

for (u, v, r) in [
    (70.0,  0.0, 2.0),   # outer bottom edge
    (70.0, 18.0, 1.5),   # rim outer top
    (67.0, 18.0, 1.0),   # rim inner top
    (67.0,  8.0, 1.5),   # concave, under rim
    (55.0,  8.0, 1.5),   # convex shelf edge
    (55.0,  4.0, 1.5),   # concave, reservoir floor corner
    ( 3.0,  0.0, 1.0),   # drain hole bottom rim
    ( 3.0,  4.0, 1.0),   # drain hole top rim
]:
    prof = fv(prof, u, v, r)

body = prof.revolve(360, (0, 0, 0), (0, 0, 1))

# ---- four feet, 10 mm dia pads, 3 mm proud, all edges rounded ----
feet = None
for i in range(4):
    f = (
        cq.Workplane("XY")
        .workplane(offset=-FOOT_H)
        .center(FOOT_POS, 0)
        .circle(FOOT_R)
        .extrude(FOOT_H)
    )
    f = f.edges(
        cq.selectors.BoxSelector(
            (FOOT_POS - 6, -6, -FOOT_H - 0.2),
            (FOOT_POS + 6, 6, -FOOT_H + 0.2),
        )
    ).fillet(1.0)
    f = f.rotate((0, 0, 0), (0, 0, 1), 90 * i)
    feet = f if feet is None else feet.union(f)

result = body.union(feet)

# ---- soften the foot / base junction seams ----
try:
    sel = cq.selectors.BoxSelector((-72, -72, -0.3), (72, 72, 0.3))
    result = result.edges(sel).fillet(0.8)
except Exception as e:
    print("foot seam fillet skipped:", e)

result = result.clean()