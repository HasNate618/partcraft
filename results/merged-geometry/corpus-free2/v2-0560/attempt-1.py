import cadquery as cq
from cadquery import selectors

# ---------------- dimensions (mm) ----------------
W        = 120.0   # width of plate and base (X)
D        = 110.0   # base depth (Y)
H        = 160.0   # total height = plate height (Z)
T_PLATE  = 8.0     # vertical plate thickness
BASE_H   = 30.0    # base height
WALL     = 4.0     # wall thickness of the hollow base
R_CORNER = 4.0     # plan-view corner radius
R_COVE   = 8.0     # internal fillet plate/base joint
R_TOP    = 3.0     # top edge round-over

wp = cq.Workplane("XY")

# ---------------- outer L-shaped body ----------------
# base: Y 0..110, Z 0..30 ; plate: Y 0..8, Z 0..160 (flush at the back)
base  = wp.box(W, D, BASE_H, centered=(True, False, False))
plate = wp.box(W, T_PLATE, H, centered=(True, False, False))
body  = base.union(plate)

# ---------------- 1) cove fillet: plate front face -> base top face ----------------
body = body.edges(
    selectors.BoxSelector((-W/2 + 1, T_PLATE - 2, BASE_H - 2),
                          ( W/2 - 1, T_PLATE + 2, BASE_H + 2))
).fillet(R_COVE)

# ---------------- 2) back vertical corners (full height) ----------------
body = body.edges(
    selectors.BoxSelector((-W/2 - 2, -2, 5), (W/2 + 2, 2, H - 5))
).fillet(R_CORNER)

# ---------------- 3) front vertical corners of the base ----------------
body = body.edges(
    selectors.BoxSelector((-W/2 - 2, D - 2, 2), (W/2 + 2, D + 2, BASE_H - 2))
).fillet(R_CORNER)

# ---------------- 4) round the top edges of the plate ----------------
body = body.faces(">Z").edges().fillet(R_TOP)

# ---------------- 5) hidden weight cavity, open at the bottom ----------------
# interior: X -56..56, Y 8..106 (8 mm plate at back), Z 0..26
cav = wp.box(W - 2 * WALL, D - T_PLATE - WALL, BASE_H - WALL,
             centered=(True, False, False)).translate((0, T_PLATE, 0))
body = body.cut(cav)

result = body