import cadquery as cq

# ---- parameters (mm) ----
R_OUT     = 70.0   # 140 outer dia
R_RIM_IN  = 67.0   # rim 3 mm thick
R_SEAT    = 55.0   # 110 dia pot seat / water reservoir bore
H         = 18.0   # overall saucer height
Z_SHELF   = 8.0    # shelf the pot rests on
BASE_T    = 4.0    # base thickness
R_HOLE    = 3.0    # 6 mm central drainage hole
FOOT_R    = 5.0    # 10 mm wide feet
FOOT_POS  = 60.0
FOOT_H    = 3.0

# ---- sharp revolved cross section (built in the XZ plane) ----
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
body = prof.revolve(360, (0, 0, 0), (0, 0, 1))

# ---- round every revolved edge, level by level ----
for z, rad in [(H, 1.0), (Z_SHELF, 1.5), (BASE_T, 1.5), (0.0, 1.5)]:
    body = body.edges(
        cq.selectors.BoxSelector((-75, -75, z - 0.2), (75, 75, z + 0.2))
    ).fillet(rad)

# ---- four 10 mm wide feet, 3 mm proud, edges rounded ----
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
            (FOOT_POS - 6, -6, -FOOT_H - 0.2), (FOOT_POS + 6, 6, -FOOT_H + 0.2)
        )
    ).fillet(1.0)
    f = f.rotate((0, 0, 0), (0, 0, 1), 90 * i)
    feet = f if feet is None else feet.union(f)

result = body.union(feet)

# ---- soften the foot / base junction seams ----
try:
    result = result.edges(
        cq.selectors.BoxSelector((-72, -72, -0.25), (72, 72, 0.25))
    ).fillet(0.8)
except Exception as e:
    print("foot seam fillet skipped:", e)

result = result.clean()