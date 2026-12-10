import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 200.0   # overall width  (X)
D        = 90.0    # overall depth  (Y)
H        = 160.0   # overall height (Z)
BASE_T   = 8.0     # base thickness
WALL_T   = 10.0    # side wall thickness
LIP_T    = 10.0    # front lip thickness (Y)
LIP_H    = 20.0    # front lip height
BACK_T   = 10.0    # back panel thickness (Y)
BACK_H   = 110.0   # back panel height
SLOT_W   = 5.0     # slot width (X)
PITCH    = 30.0    # slot pitch
SLOT_D   = 5.0     # slot depth (into base)
SLOT_L   = 60.0    # slot length (Y)
R        = 4.0     # fillet radius

# ---------------- outer body ----------------
body = cq.Workplane("XY").box(W, D, H, centered=(False, False, False))

# cavity: between side walls, above base, in front of back panel
cav = (cq.Workplane("XY")
       .box(W - 2*WALL_T, D - LIP_T - BACK_T, H + 20, centered=(False, False, False))
       .translate((WALL_T, LIP_T, BASE_T)))
body = body.cut(cav)

# open the front above the lip
front_cut = (cq.Workplane("XY")
             .box(W - 2*WALL_T, LIP_T + 1.0, H, centered=(False, False, False))
             .translate((WALL_T, -1.0, LIP_H)))
body = body.cut(front_cut)

# trim back panel to its height
back_cut = (cq.Workplane("XY")
            .box(W - 2*WALL_T, BACK_T + 1.0, H, centered=(False, False, False))
            .translate((WALL_T, D - BACK_T, BACK_H)))
body = body.cut(back_cut)

# ---------------- 4 mm fillets ----------------
# vertical edges: 4 outer corners + 4 inner cavity corners
body = body.edges("|Z").fillet(R)

# top edges of the side walls (Z = H)
body = body.edges(">Z").fillet(R)

# front lip top edges (Z = LIP_H)
lip_sel = cq.selectors.BoxSelector((-1, -1, LIP_H - 0.5), (W + 1, LIP_T + 1.0, LIP_H + 0.5))
body = body.edges(lip_sel).fillet(R)

# back panel top edges (Z = BACK_H)
back_sel = cq.selectors.BoxSelector((-1, D - BACK_T - 1.0, BACK_H - 0.5), (W + 1, D + 1, BACK_H + 0.5))
body = body.edges(back_sel).fillet(R)

# ---------------- five board slots ----------------
for i in range(5):
    cx = W/2.0 + (i - 2) * PITCH
    s = (cq.Workplane("XY")
         .box(SLOT_W, SLOT_L, SLOT_D + 3.0, centered=(False, False, False))
         .translate((cx - SLOT_W/2.0, LIP_T, BASE_T - SLOT_D)))
    body = body.cut(s)

result = body