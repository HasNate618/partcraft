import cadquery as cq

# --- nominal dimensions (mm) ---
LIP_W = 15.0                       # lip projects 15 mm outward all round
BODY_L = 218.0                     # tub body length (218 + 2*15 = 248 overall, 1 mm bed clearance per end)
BODY_W = 150.0                     # tub body width  (as requested)
H      = 120.0                     # overall depth (as requested)
WALL, BASE = 3.0, 4.0              # wall thickness, base thickness
R_OUT  = 8.0                       # outer corner radius (plan view)
LIP_H  = 6.0                       # vertical height of the lip
R_ROLL = 2.8                       # rounding of the rolled rim

# ---------- main body: rounded rectangular tub ----------
body = (
    cq.Workplane("XY")
    .box(BODY_L, BODY_W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# ---------- open-top cavity (3 mm walls, 4 mm base) ----------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=BASE)
    .box(BODY_L - 2*WALL, BODY_W - 2*WALL, H - BASE + 2.0, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT - WALL)
)
# soften the inner floor / wall junction
cavity = cavity.edges("<Z").fillet(2.0)
body = body.cut(cavity)

# ---------- rolled lip around the top edge ----------
lip = (
    cq.Workplane("XY")
    .workplane(offset=H - LIP_H)
    .box(BODY_L + 2*LIP_W, BODY_W + 2*LIP_W, LIP_H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT + LIP_W)
    .edges(">Z")
    .fillet(R_ROLL)
    .edges("<Z")
    .fillet(R_ROLL)
)
# hollow the lip; it overlaps 2 mm into the 3 mm wall so the union is solid
lip_cut = (
    cq.Workplane("XY")
    .workplane(offset=H - LIP_H - 1.0)
    .box(BODY_L - 2.0, BODY_W - 2.0, LIP_H + 2.0, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT - 1.0)
)
lip = lip.cut(lip_cut)

result = body.union(lip)

# ---------- finishing: ease the lip / wall junction and the mouth rim ----------
# concave edge loop where the underside of the lip meets the outer wall
junction = [
    e for e in result.edges().vals()
    if abs(e.BoundingBox().zmin - (H - LIP_H)) < 1e-6
    and abs(e.BoundingBox().zmax - (H - LIP_H)) < 1e-6
]
if junction:
    result = result.fillet(2.0, junction)

# convex edge loop of the cavity opening (inside the rolled rim)
mouth = [
    e for e in result.edges(">Z").vals()
    if e.BoundingBox().xmax < BODY_L/2 - 1.0 and e.BoundingBox().ymax < BODY_W/2 - 1.0
]
if mouth:
    result = result.fillet(1.2, mouth)