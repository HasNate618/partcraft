import cadquery as cq
import math

# ---- parameters (mm) ----
OX, OY = 245.0, 205.0      # outer footprint (fits a 250 x 210 bed)
H = 55.0                   # overall height
WALL = 6.0                 # wall thickness
BASE = 6.0                 # floor thickness at the lowest point of the seat
CORNER = 24.0              # outer corner radius
DISH_R = 400.0             # radius of the spherical seat

IX, IY = OX - 2.0 * WALL, OY - 2.0 * WALL
ICORNER = CORNER - WALL


def interior_prism():
    return (
        cq.Workplane("XY")
        .workplane(offset=BASE)
        .rect(IX, IY)
        .extrude(H)
        .edges("|Z").fillet(ICORNER)
    )


# ---- outer shell with 6 mm walls and 6 mm floor ----
body = cq.Workplane("XY").rect(OX, OY).extrude(H).edges("|Z").fillet(CORNER)
result = body.cut(interior_prism())

# ---- dished cradle seat, clipped to the interior so the rim stays intact ----
sphere = cq.Workplane("XY").workplane(offset=BASE + DISH_R).sphere(DISH_R)
seat = sphere.intersect(interior_prism())
result = result.cut(seat)

# ---- softened rim ----
result = result.edges(">Z").chamfer(1.0)

# ---- drain holes through the low point of the seat (for a wet helmet) ----
drain_pts = [(0.0, 0.0)] + [
    (32.0 * math.cos(math.radians(a)), 32.0 * math.sin(math.radians(a)))
    for a in (45.0, 135.0, 225.0, 315.0)
]
for x, y in drain_pts:
    result = result.cut(
        cq.Workplane("XY").workplane(offset=-1.0).center(x, y).circle(3.0).extrude(60.0)
    )

# ---- anti-slip rubber foot pockets in the underside ----
for x, y in [(-97.0, -76.0), (97.0, -76.0), (-97.0, 76.0), (97.0, 76.0)]:
    result = result.cut(
        cq.Workplane("XY").workplane(offset=-1.2).center(x, y).circle(11.0).extrude(1.2)
    )

result = result.clean()