import cadquery as cq

# ---- dimensions (mm) ----
W, D, H = 120.0, 100.0, 140.0     # footprint / height
WALL = 3.0
FLOOR = 7.0
CR_OUT = 22.0                     # outer vertical corner radius
PLATE_T = 8.0                     # top plate thickness
CAV_TOP = H - PLATE_T             # 132
MOUTH_R_TOP = 34.0                # mouth radius at top face -> dia 68
SLOPE = 1.0                       # cone widening downward, 45 deg overhang
CONE_BOT_Z = CAV_TOP - 2.0
CONE_BOT_R = MOUTH_R_TOP + (H - CONE_BOT_Z) * SLOPE
CONE_TOP_Z = H + 2.0
CONE_TOP_R = MOUTH_R_TOP - (CONE_TOP_Z - H) * SLOPE
CONE_H = CONE_TOP_Z - CONE_BOT_Z

# ---- outer shell ----
body = (
    cq.Workplane("XY")
    .rect(W, D)
    .extrude(H)
    .edges("|Z").fillet(CR_OUT)
    .faces(">Z").edges().fillet(3.0)
    .faces("<Z").edges().chamfer(2.0)
)

# ---- inner cavity : offset of outer profile by wall thickness ----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(W - 2 * WALL, D - 2 * WALL)
    .extrude(CAV_TOP - FLOOR)
    .edges("|Z").fillet(CR_OUT - WALL)
)
body = body.cut(cavity)

# ---- funnel mouth through the top plate ----
cone = cq.Solid.makeCone(
    CONE_BOT_R, CONE_TOP_R, CONE_H,
    cq.Vector(0, 0, CONE_BOT_Z), cq.Vector(0, 0, 1),
)
body = body.cut(cq.Workplane(obj=cone))

# ---- soften the mouth lip ----
mouth_edge = body.edges(
    cq.selectors.BoxSelector((-36, -36, 139), (36, 36, 141))
)
body = mouth_edge.fillet(2.0)

result = body