import cadquery as cq

# ---------------- parameters ----------------
BASE_L, BASE_W, BASE_H = 130.0, 78.0, 8.0
CORNER_R = 14.0

# headphone winding posts
POST_X, POST_Y1, POST_Y2 = -44.0, -14.0, 20.0
POST_R, POST_FLARE_R = 6.5, 9.0
POST_SHAFT_TOP = 38.0
POST_TIP = 42.0

# cable clips (y_center, block width, groove radius, half mouth width)
CLIP_X0, CLIP_X1 = 36.0, 54.0
CLIP_TOP = 30.0
CLIPS = [(-25.0, 8.0, 1.8, 1.4),
         (0.0, 9.0, 2.4, 1.9),
         (25.0, 10.0, 3.2, 2.6)]

TRAY_W, TRAY_L, TRAY_D = 34.0, 38.0, 4.0

# ---------------- base ----------------
station = (
    cq.Workplane("XY")
    .box(BASE_L, BASE_W, BASE_H, centered=(True, True, False))
    .edges("|Z").fillet(CORNER_R)
    .edges(">Z").fillet(2.0)
    .edges("<Z").chamfer(1.0)
)

# ---------------- winding posts ----------------
for y in (POST_Y1, POST_Y2):
    body = cq.Solid.makeCylinder(POST_R, POST_SHAFT_TOP,
                                 cq.Vector(POST_X, y, 0), cq.Vector(0, 0, 1))
    cap = cq.Solid.makeCone(POST_R, POST_FLARE_R, POST_TIP - POST_SHAFT_TOP,
                            cq.Vector(POST_X, y, POST_SHAFT_TOP), cq.Vector(0, 0, 1))
    post = cq.Workplane("XY").add(body.fuse(cap))
    post = post.faces(">Z").edges().fillet(1.0)
    station = station.union(post)

# ---------------- cable clips ----------------
CX = (CLIP_X0 + CLIP_X1) / 2.0
cutters = []
for yc, bw, r, mouth in CLIPS:
    blk = (cq.Workplane("XY")
           .box(CLIP_X1 - CLIP_X0, bw, CLIP_TOP - BASE_H, centered=(True, True, False))
           .translate((CX, yc, BASE_H))
           .edges("|Z").fillet(min(2.5, bw / 2.0 - 0.6))
           .edges(">Z").fillet(1.0))
    station = station.union(blk)
    zc = CLIP_TOP - r - 2.0
    cyl = cq.Solid.makeCylinder(r, CLIP_X1 - CLIP_X0 + 2.0,
                                cq.Vector(CLIP_X0 - 1.0, yc, zc), cq.Vector(1, 0, 0))
    slot = (cq.Workplane("XY").workplane(offset=zc).center(CX, yc)
            .rect(CLIP_X1 - CLIP_X0 + 2.0, 2 * mouth).extrude(CLIP_TOP + 2.0 - zc))
    funnel = (cq.Workplane("XY").workplane(offset=CLIP_TOP - 1.5).center(CX, yc)
              .rect(CLIP_X1 - CLIP_X0 + 2.0, 2 * mouth)
              .workplane(offset=3.5)
              .rect(CLIP_X1 - CLIP_X0 + 2.0, 2 * (mouth + 1.0))
              .loft())
    cutters.append(cyl.fuse(slot.val()).fuse(funnel.val()))

# ---------------- earbud / plug tray ----------------
pocket = (cq.Workplane("XY").workplane(offset=BASE_H - TRAY_D)
          .rect(TRAY_W, TRAY_L).extrude(TRAY_D + 2.0)
          .edges("|Z").fillet(6.0)
          .edges("<Z").fillet(1.5))
cutters.append(pocket.val())

for c in cutters:
    station = station.cut(cq.Workplane("XY").add(c))

result = station