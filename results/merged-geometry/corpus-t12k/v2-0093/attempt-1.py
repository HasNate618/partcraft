import cadquery as cq
import math

# ---- parameters (mm) ----
OX, OY = 250.0, 210.0      # outer footprint
H = 55.0                   # overall height
WALL = 6.0                 # wall thickness
BASE = 6.0                 # floor thickness at centre of dished seat
CORNER = 25.0              # outer corner radius
DISH_R = 400.0             # radius of spherical seat

IX, IY = OX - 2.0 * WALL, OY - 2.0 * WALL
ICORNER = CORNER - WALL

# ---- outer shell ----
body = (
    cq.Workplane("XY")
    .rect(OX, OY)
    .extrude(H)
    .edges("|Z").fillet(CORNER)
)

# ---- hollow it out (6 mm walls, 6 mm floor) ----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=BASE)
    .rect(IX, IY)
    .extrude(H)
    .edges("|Z").fillet(ICORNER)
)

result = body.cut(cavity)

# ---- dished cradle seat for the helmet dome ----
dish = cq.Workplane("XY").workplane(offset=BASE + DISH_R).sphere(DISH_R)
result = result.cut(dish)

# ---- softened rim ----
result = result.edges(">Z").chamfer(1.0)

# ---- drain holes through the low point of the seat (wet helmet) ----
drain_pts = [(0.0, 0.0)] + [
    (32.0 * math.cos(math.radians(a)), 32.0 * math.sin(math.radians(a)))
    for a in (45, 135, 225, 315)
]
for x, y in drain_pts:
    result = result.cut(
        cq.Workplane("XY").workplane(offset=-1.0).center(x, y).circle(3.0).extrude(60.0)
    )

# ---- anti-slip rubber foot pockets in the underside ----
for x, y in [(-100.0, -78.0), (100.0, -78.0), (-100.0, 78.0), (100.0, 78.0)]:
    result = result.cut(
        cq.Workplane("XY").workplane(offset=-1.2).center(x, y).circle(11.0).extrude(1.2)
    )

result = result.clean()