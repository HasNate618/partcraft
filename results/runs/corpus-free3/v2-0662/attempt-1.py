import cadquery as cq

# ---- parameters (mm) ---------------------------------------------------
DISC_D      = 60.0   # base disc diameter
DISC_T      = 3.0    # base thickness
POST_H      = 8.0    # post height above the base
CENTRES     = 25.0   # post centre-to-centre distance
GAP         = 5.0    # clear winding gap between the posts
POST_D      = CENTRES - GAP            # 20.0 -> gives exactly 5 mm gap
NOTCH_W     = 4.0    # cable entry notch width
NOTCH_DEPTH = 4.0    # notch depth from the rim

# ---- base disc, flat bottom -------------------------------------------
base = cq.Workplane("XY").circle(DISC_D / 2).extrude(DISC_T)
base = base.faces(">Z").edges().fillet(1.5)   # soft top rim, convex only

# ---- two retention posts ----------------------------------------------
posts = (
    cq.Workplane("XY")
    .pushPoints([(-CENTRES / 2, 0.0), (CENTRES / 2, 0.0)])
    .circle(POST_D / 2)
    .extrude(DISC_T + POST_H)                 # 3 -> 11, i.e. 8 mm proud
)

body = base.union(posts).clean()

# ---- soften the post tops ---------------------------------------------
top_sel = cq.selectors.BoxSelector((-31, -31, DISC_T + POST_H - 0.6),
                                   (31, 31, DISC_T + POST_H + 0.6))
body = body.edges(top_sel).fillet(1.0)

# ---- 4 mm cable entry notch in the rim, aligned with the winding gap ---
notch = (
    cq.Workplane("XY")
    .box(NOTCH_W, 6.0, DISC_T + 2.0)
    .translate((0.0, DISC_D / 2 - NOTCH_DEPTH + 3.0, DISC_T / 2))
)
body = body.cut(notch).clean()

result = body