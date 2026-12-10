import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_D      = 70.0     # round backing plate diameter
PLATE_T      = 8.0      # plate thickness
POCKET_D     = 60.0     # adhesive pad pocket diameter
POCKET_DEPTH = 2.0      # pocket depth into the back face
ROD_D        = 8.0      # hook arm thickness / diameter
BALL_D       = 15.0     # ball tip diameter
BEND_R       = 20.0     # bend radius of the upturn
PROJ         = 50.0     # projection of the hook from the front face
START_Z      = 3.0      # arm start (buried inside the plate)

ROD_R  = ROD_D / 2.0
BALL_R = BALL_D / 2.0
Z_TOP  = PLATE_T + PROJ - BALL_R        # 50.5 -> ball tangent at front face + 50
Z_ARC0 = Z_TOP - BEND_R                 # 30.5 -> start of the bend
K      = 0.70710678
C45    = BEND_R * (1.0 - K)             # arc midpoint y
Z45    = Z_ARC0 + BEND_R * K            # arc midpoint z

# ---------------- backing plate ----------------
plate = cq.Workplane("XY").circle(PLATE_D / 2.0).extrude(PLATE_T)
plate = plate.edges().fillet(2.0)                       # soft rims, flat front face

# 2 mm deep adhesive pad pocket in the back face
pocket = (cq.Workplane("XY").workplane(offset=-1.0)
          .circle(POCKET_D / 2.0).extrude(POCKET_DEPTH + 1.0))
plate = plate.cut(pocket)

# ---------------- hook arm (swept 8 mm rod) ----------------
path = (cq.Workplane("YZ")
        .moveTo(0.0, START_Z)
        .lineTo(0.0, Z_ARC0)
        .threePointArc((C45, Z45), (BEND_R, Z_TOP)))

hook = (cq.Workplane("XY").workplane(offset=START_Z)
        .circle(ROD_R)
        .sweep(path.wire(), makeSolid=True))

# ---------------- ball tip ----------------
ball = cq.Workplane("XY").sphere(BALL_R).translate((0.0, BEND_R + 5.0, Z_TOP))

# ---------------- assembly ----------------
result = plate.union(hook).union(ball)

# smooth root where the arm grows out of the front face
root_edges = result.edges(
    cq.selectors.BoxSelector(
        (-ROD_R - 0.6, -ROD_R - 0.6, PLATE_T - 1.2),
        (ROD_R + 0.6, ROD_R + 0.6, PLATE_T + 1.2),
    )
)
result = result.fillet(1.5, root_edges)
result = result.clean()