import cadquery as cq
from cadquery import selectors

# ---------------- parameters (mm) ----------------
PLATE_R  = 25.0     # 50 mm round backplate
PLATE_T  = 5.0      # backplate thickness
HOOK_R   = 3.5      # 7 mm hook body thickness
BALL_R   = 5.0      # 10 mm ball tip
SCREW_R  = 2.5      # 5 mm screw hole
SCREW_Z  = 15.0     # screw hole position (near the top)
RIM_FIL  = 1.5      # soft rim on the backplate
BASE_FIL = 2.0      # blend where the stem leaves the plate
REACH    = 50.0     # ball centre -> 55 mm total forward projection
RISE     = 10.0     # ball centre height

VERT = cq.Plane(origin=(0, 0, 0), xDir=(1, 0, 0), normal=(0, 1, 0))

# ---------------- backplate ----------------
plate = cq.Workplane(VERT).circle(PLATE_R).extrude(PLATE_T)
plate = plate.faces(">Y").edges().fillet(RIM_FIL)

# ---------------- hook stem (swept, gently rising) ----------------
path = (
    cq.Workplane("YZ")
    .moveTo(2.0, 0.0)
    .spline(
        [(12.0, 0.2), (24.0, 1.3), (35.0, 3.5), (44.0, 6.5), (REACH, RISE)],
        includeCurrent=True,
    )
    .wire()
)

stem = (
    cq.Workplane(cq.Plane(origin=(0, 2.0, 0.0), xDir=(1, 0, 0), normal=(0, 1, 0)))
    .circle(HOOK_R)
    .sweep(path, isFrenet=True)
)

# ---------------- ball tip ----------------
ball = cq.Workplane(
    cq.Plane(origin=(0, REACH, RISE), xDir=(1, 0, 0), normal=(0, 1, 0))
).sphere(BALL_R)

body = plate.union(stem).union(ball)

# ---------------- blend stem into the plate ----------------
body = body.edges(
    selectors.BoxSelector((-4.2, 4.7, -4.2), (4.2, 5.3, 4.2))
).fillet(BASE_FIL)

# ---------------- screw hole + countersink ----------------
hole = (
    cq.Workplane(cq.Plane(origin=(0, -1.0, SCREW_Z), xDir=(1, 0, 0), normal=(0, 1, 0)))
    .circle(SCREW_R)
    .extrude(PLATE_T + 2.0)
)
csk = (
    cq.Solid.makeCone(SCREW_R, 4.5, 2.0)
    .rotate((0, 0, 0), (1, 0, 0), -90)
    .translate((0, PLATE_T - 2.0, SCREW_Z))
)

body = body.cut(hole).cut(csk)

result = body.clean()