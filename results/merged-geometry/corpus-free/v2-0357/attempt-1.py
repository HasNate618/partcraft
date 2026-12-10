import cadquery as cq

# --- nominal dimensions (mm) ---
L, W, H = 250.0, 150.0, 120.0      # outer length, width, height
WALL, BASE = 3.0, 4.0              # wall thickness, base thickness
R_OUT = 8.0                        # outer corner radius (plan view)
LIP_W = 15.0                       # how far the lip projects outward
LIP_H = 6.0                        # vertical height of the lip
R_ROLL = 2.8                       # rounding of the rolled rim

# ---------- main body: rounded rectangular tub ----------
body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# ---------- open-top cavity (3 mm walls, 4 mm base) ----------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=BASE)
    .box(L - 2*WALL, W - 2*WALL, H - BASE + 2.0, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT - WALL)
)
# soften the inner floor/wall junction
cavity = cavity.edges("<Z").fillet(2.0)
body = body.cut(cavity)

# ---------- rolled lip around the top edge ----------
lip = (
    cq.Workplane("XY")
    .workplane(offset=H - LIP_H)
    .box(L + 2*LIP_W, W + 2*LIP_W, LIP_H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT + LIP_W)
    .edges(">Z")
    .fillet(R_ROLL)
    .edges("<Z")
    .fillet(R_ROLL)
)
# hollow the lip so it fuses into the wall (overlap 2 mm into the 3 mm wall)
lip_cut = (
    cq.Workplane("XY")
    .workplane(offset=H - LIP_H - 1.0)
    .box(L - 2.0, W - 2.0, LIP_H + 2.0, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT - 1.0)
)
lip = lip.cut(lip_cut)

result = body.union(lip)