import cadquery as cq
import math

# ---- profile in the XZ plane (r, z), revolved about global Z ----
pts = [
    (0.0, 0.0),      # centre of base
    (30.0, 0.0),     # outer bottom radius 30 (60 mm dia)
    (40.0, 74.0),    # outer wall, taper out to ~80 mm dia at top
    (38.6, 75.0),    # chamfered top outer edge
    (36.4, 75.0),    # flat rim (2.2 mm wide)
    (27.21, 7.0),    # inner wall
    (25.21, 5.0),    # 45 deg relief chamfer at the inner floor corner
    (0.0, 5.0),      # inner floor (5 mm thick)
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# ---- recessed base: leaves a contact foot ring, lets the pot breathe ----
body = body.cut(
    cq.Workplane("XY").workplane(offset=-1.0).circle(20.0).extrude(3.0)
)

# ---- drainage: central hole + three satellite holes ----
body = body.cut(
    cq.Workplane("XY").workplane(offset=-1.0).circle(4.0).extrude(9.0)
)

sat = [(13.0 * math.cos(a), 13.0 * math.sin(a)) for a in (0.0, 2.0943951, 4.1887902)]
body = body.cut(
    cq.Workplane("XY").workplane(offset=-1.0).pushPoints(sat).circle(2.0).extrude(9.0)
)

result = body