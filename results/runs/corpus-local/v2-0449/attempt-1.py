import cadquery as cq

# ---------------- dimensions (mm) ----------------
TOTAL_H  = 280.0        # overall height, printed base down
BASE_D   = 120.0        # round base diameter
BASE_T   = 10.0         # base thickness
POST_D   = 16.0         # post diameter
POST_R   = POST_D / 2.0
SADDLE_W = 90.0         # saddle width along X
R_OUT    = 25.0         # outer saddle curve radius
WALL     = 5.0          # saddle wall thickness
R_IN     = R_OUT - WALL
ARC_CZ   = TOTAL_H - R_OUT          # 255 : centre of saddle arc
HOOK_Z   = 150.0        # cable hook height
HOOK_T   = 8.0          # hook plate thickness (X)
HOOK_D   = 15.0         # hook depth behind post surface

# ---------------- base ----------------
base = cq.Workplane("XY").circle(BASE_D / 2.0).extrude(BASE_T)
base = base.faces("<Z").edges().chamfer(1.0)
base = base.faces(">Z").edges().fillet(4.0)

# ---------------- post (runs up into the saddle shell) ----------------
post = cq.Workplane("XY").circle(POST_R).extrude(ARC_CZ + 21.5)
flare = cq.Solid.makeCone(18.0, POST_R, 14.0,
                          cq.Vector(0, 0, BASE_T), cq.Vector(0, 0, 1))

# ---------------- curved top saddle (half-annulus, 5 mm wall) ----------------
saddle = (
    cq.Workplane("YZ", origin=(-SADDLE_W / 2.0, 0, ARC_CZ))
    .circle(R_OUT)
    .circle(R_IN)
    .extrude(SADDLE_W)
)
cutbox = (cq.Workplane("XY")
          .box(2 * SADDLE_W, 2 * R_OUT + 10, 40)
          .translate((0, 0, ARC_CZ - 20)))
saddle = saddle.cut(cutbox)

# ---------------- cable hook on the back (-Y) ----------------
hp = [(-5.0, HOOK_Z - 18.0), (-23.0, HOOK_Z), (-23.0, HOOK_Z + 14.0),
      (-16.0, HOOK_Z + 14.0), (-16.0, HOOK_Z + 3.0), (-5.0, HOOK_Z + 7.0)]
hook = (
    cq.Workplane("YZ", origin=(-HOOK_T / 2.0, 0, 0))
    .polyline(hp).close().extrude(HOOK_T)
)

# ---------------- one connected solid ----------------
result = base.val().fuse(post.val(), flare, saddle.val(), hook.val()).clean()