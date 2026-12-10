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

# ---- sharp revolved cross section (XZ plane) ----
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

def horizontal_edges(wp, z, tol=0.05):
    out = []
    for e in wp.edges().vals():
        bb = e.BoundingBox()
        if abs(bb.zmin - z) < tol and abs(bb.zmax - z) < tol:
            out.append(e)
    return out

# ---- round every revolved edge, level by level ----
for z, rad in [(H, 1.0), (Z_SHELF, 1.5), (BASE_T, 1.5), (0.0, 1.5)]:
    es = horizontal_edges(body, z)
    if es:
        body = body.fillet(rad, es)
    else:
        print("no edges at z =", z)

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
    es = horizontal_edges(f, -FOOT_H)
    if es:
        f = f.fillet(1.0, es)
    f = f.rotate((0, 0, 0), (0, 0, 1), 90 * i)
    feet = f if feet is None else feet.union(f)

result = body.union(feet)

# ---- soften the foot / base junction seams ----
try:
    seams = horizontal_edges(result, 0.0)
    seams = [e for e in seams if e.BoundingBox().xlen < 100]
    if seams:
        result = result.fillet(0.8, seams)
except Exception as e:
    print("foot seam fillet skipped:", e)

result = result.clean()