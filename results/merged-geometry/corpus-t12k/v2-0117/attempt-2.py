import cadquery as cq

# ---- parameters (mm) ----
BASE_L, BASE_W, BASE_H, BASE_R = 100.0, 52.0, 6.0, 16.0
POST_X = 24.0      # post centre spacing from mid-plane (+/-)
POST_W, POST_D, POST_H = 22.0, 34.0, 22.0
GROOVE_R = 8.0

# ---- base plate ----
base = (
    cq.Workplane("XY")
    .rect(BASE_L, BASE_W)
    .extrude(BASE_H)
    .edges("|Z").fillet(BASE_R)
    .edges(">Z").fillet(2.0)
)

result = base

# ---- two cradle posts with a transverse groove ----
for sx in (-1.0, 1.0):
    cx = sx * POST_X
    post = (
        cq.Workplane("XY")
        .box(POST_W, POST_D, POST_H + 1.0, centered=(True, True, False))
        .translate((cx, 0.0, BASE_H - 1.0))
        .edges("|Z").fillet(4.0)
        .edges(">Z").fillet(2.0)
    )
    groove = cq.Solid.makeCylinder(
        GROOVE_R,
        POST_D + 6.0,
        cq.Vector(cx, -(POST_D / 2.0 + 3.0), BASE_H + POST_H),
        cq.Vector(0.0, 1.0, 0.0),
    )
    post = post.cut(groove)
    result = result.union(post)

# soften the post/base junctions for strength and looks
for sx in (-1.0, 1.0):
    cx = sx * POST_X
    sel = cq.selectors.BoxSelector(
        (cx - POST_W, -(POST_D / 2.0 + 1.0), BASE_H - 0.2),
        (cx + POST_W, POST_D / 2.0 + 1.0, BASE_H + 0.2),
    )
    result = result.edges(sel).fillet(3.0)

result = result.clean()