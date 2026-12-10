import cadquery as cq
import math

# ---------------- parameters ----------------
BASE_W, BASE_D, BASE_T = 200.0, 170.0, 12.0
BASE_R = 24.0

POST_Z0, POST_Z1 = 4.0, 252.0          # post runs from inside base up to just under cradle
LEAN = 16.0                            # post top offset in -Y (leaning back)

CRAD_W, CRAD_D, CRAD_T = 180.0, 120.0, 20.0
CRAD_R = 18.0                          # corner radius of cradle plate
DISH_R, DISH_DEPTH = 110.0, 10.0       # concave seating dish
TILT = -12.0                           # degrees about X (front edge down)
CRAD_ORIGIN = (0.0, -16.0, 258.0)      # bottom-centre of cradle plate

# ---------------- base ----------------
base = (
    cq.Workplane("XY")
    .rect(BASE_W, BASE_D)
    .extrude(BASE_T)
    .edges("|Z").fillet(BASE_R)
    .edges(">Z").fillet(4.0)
    .edges("<Z").fillet(2.0)
)

# foot pockets underneath
for sx in (-1, 1):
    for sy in (-1, 1):
        base = base.cut(
            cq.Workplane("XY", origin=(sx * 70.0, sy * 58.0, 0))
            .circle(9.0).extrude(2.0)
        )

# ---------------- post (tapered oval loft, leaning back) ----------------
post = (
    cq.Workplane("XY")
    .workplane(offset=POST_Z0).center(0, 0).ellipse(26.0, 19.0)
    .workplane(offset=POST_Z1 - POST_Z0).center(0, -LEAN).ellipse(20.0, 15.0)
    .loft()
)

# cut the post top with the (tilted) cradle underside plane, 1 mm inside the cradle
cut_box = (
    cq.Workplane("XY")
    .rect(500, 500)
    .extrude(500)
    .rotate((0, 0, 0), (1, 0, 0), TILT)
    .translate((CRAD_ORIGIN[0], CRAD_ORIGIN[1], CRAD_ORIGIN[2] - 1.0))
)
post = post.cut(cut_box)

# ---------------- cradle (built flat, then rotated into place) ----------------
plate = (
    cq.Workplane("XY")
    .rect(CRAD_W, CRAD_D)
    .extrude(CRAD_T)
    .edges("|Z").fillet(CRAD_R)
    .edges(">Z").fillet(3.0)
)

# concave seating dish (cylinder along X)
dish_axis_z = (CRAD_T - DISH_DEPTH) + DISH_R
dish = (
    cq.Workplane("YZ")
    .center(0, dish_axis_z)
    .circle(DISH_R)
    .extrude(300, both=True)
)
cradle = plate.cut(dish)

# rear lip / strap rest
lip = (
    cq.Workplane("XY", origin=(0, -(CRAD_D / 2.0) + 5.0, CRAD_T))
    .rect(140, 10)
    .extrude(34)
    .edges("|Z").fillet(4.0)
    .edges(">Z").fillet(5.0)
)
cradle = cradle.union(lip)

cradle = (
    cradle
    .rotate((0, 0, 0), (1, 0, 0), TILT)
    .translate(CRAD_ORIGIN)
)

# ---------------- assemble ----------------
result = base.union(post).union(cradle)