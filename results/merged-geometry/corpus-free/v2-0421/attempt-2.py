import cadquery as cq
import math

# ---------------- parameters ----------------
BASE_W, BASE_D, BASE_T = 200.0, 170.0, 12.0
BASE_R = 24.0

POST_TOP = 268.0            # post runs into the cradle plate
LEAN = 16.0                 # post top offset in -Y (leaning back)

CRAD_W, CRAD_D, CRAD_T = 180.0, 120.0, 20.0
CRAD_R = 18.0
DISH_R, DISH_DEPTH = 110.0, 10.0
TILT = -12.0                              # deg about X, front edge down
CRAD_ORIGIN = cq.Vector(0.0, -16.0, 258.0)

# ---------------- base ----------------
base = (
    cq.Workplane("XY")
    .rect(BASE_W, BASE_D)
    .extrude(BASE_T)
    .edges("|Z").fillet(BASE_R)
    .edges(">Z").fillet(4.0)
    .edges("<Z").fillet(2.0)
)

for sx in (-1, 1):
    for sy in (-1, 1):
        base = base.cut(
            cq.Workplane("XY", origin=(sx * 70.0, sy * 58.0, 0.0))
            .circle(9.0).extrude(2.0)
        )

# ---------------- post: flared foot, tapering oval, leaning back ----------------
post = (
    cq.Workplane("XY")
    .workplane(offset=4.0).center(0.0, 0.0).ellipse(34.0, 27.0)
    .workplane(offset=41.0).center(0.0, -2.5).ellipse(26.0, 19.0)
    .workplane(offset=POST_TOP - 45.0).center(0.0, -LEAN).ellipse(20.0, 15.0)
    .loft()
)

# ---------------- cradle: dished plate + rear strap lip (built flat) ----------------
plate = (
    cq.Workplane("XY")
    .rect(CRAD_W, CRAD_D)
    .extrude(CRAD_T)
    .edges("|Z").fillet(CRAD_R)
    .edges(">Z").fillet(3.0)
)

dish_axis_z = (CRAD_T - DISH_DEPTH) + DISH_R
cradle = plate.cut(
    cq.Workplane("YZ").center(0.0, dish_axis_z).circle(DISH_R).extrude(300, both=True)
)

lip = (
    cq.Workplane("XY", origin=(0.0, -(CRAD_D / 2.0) + 5.0, CRAD_T))
    .rect(140.0, 10.0)
    .extrude(34.0)
    .edges("|Z").fillet(4.0)
    .edges(">Z").fillet(5.0)
)
cradle = cradle.union(lip).rotate((0, 0, 0), (1, 0, 0), TILT).translate(CRAD_ORIGIN)

# ---------------- assemble ----------------
result = base.union(post).union(cradle)