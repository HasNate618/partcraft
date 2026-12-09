import cadquery as cq

# ---------------- dimensions (mm) ----------------
TOTAL_H  = 200.0        # overall height, printed base down  (diagnostic)
BASE_D   = 120.0
BASE_T   = 10.0
POST_D   = 16.0
POST_R   = POST_D / 2.0
SADDLE_W = 90.0
R_OUT    = 25.0
WALL     = 5.0
R_IN     = R_OUT - WALL
ARC_CZ   = TOTAL_H - R_OUT
HOOK_Z   = 150.0
HOOK_T   = 8.0

base = cq.Workplane("XY").circle(BASE_D / 2.0).extrude(BASE_T)
base = base.faces("<Z").edges().chamfer(1.0)
base = base.faces(">Z").edges().fillet(4.0)

post = cq.Workplane("XY").circle(POST_R).extrude(ARC_CZ + 21.5)
flare = cq.Solid.makeCone(18.0, POST_R, 14.0,
                          cq.Vector(0, 0, BASE_T), cq.Vector(0, 0, 1))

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

web = (
    cq.Workplane("YZ", origin=(-6.0, 0, 0))
    .moveTo(5.0, ARC_CZ - 23.5)
    .lineTo(20.5, ARC_CZ - 8.0)
    .threePointArc((0.0, ARC_CZ + 22.0), (-20.5, ARC_CZ - 8.0))
    .lineTo(-5.0, ARC_CZ - 23.5)
    .close()
    .extrude(12.0)
)

hp = [(-5.0, HOOK_Z - 18.0), (-23.0, HOOK_Z), (-23.0, HOOK_Z + 14.0),
      (-16.0, HOOK_Z + 14.0), (-16.0, HOOK_Z + 3.0), (-5.0, HOOK_Z + 7.0)]
hook = (
    cq.Workplane("YZ", origin=(-HOOK_T / 2.0, 0, 0))
    .polyline(hp).close().extrude(HOOK_T)
)

result = base.val().fuse(post.val(), flare, saddle.val(), web.val(), hook.val()).clean()