import cadquery as cq
import math

# ---- key dimensions (mm) ----
R_BASE_OUT = 31.0     # outer radius at the foot ring
R_TOP_OUT  = 38.0     # outer radius at the top (before the lip)
H          = 73.0     # overall height
FLOOR_TOP  = 11.0     # inner soil floor height
RECESS_TOP = 7.0      # centre height of the drainage recess ceiling
RECESS_R   = 27.0     # radius where the recess cone meets the bed plane

# ---- revolved cross-section (x = radius, z = height) ----
prof = [
    (30.4, 0.0),        # bed contact, small chamfer on the outside of the foot ring
    (31.0, 1.0),
    (R_TOP_OUT, 66.0),  # main tapered body
    (38.8, 68.5),       # rolled rim flare
    (38.8, 71.5),
    (37.0, 73.0),       # top chamfer
    (35.5, 73.0),       # rim flat
    (28.78, FLOOR_TOP), # inner wall down to the soil floor
    (0.0, FLOOR_TOP),   # soil floor
    (0.0, RECESS_TOP),  # centre of the drainage recess ceiling
    (5.0, RECESS_TOP),
    (RECESS_R, 0.0),    # recess cone runs out to the bed plane
]

body = (
    cq.Workplane("XZ")
    .polyline(prof)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# ---- drainage holes through the soil floor into the recess ----
holes = [(0.0, 0.0, 3.0)]
for i in range(6):
    a = math.radians(60 * i)
    holes.append((15.0 * math.cos(a), 15.0 * math.sin(a), 2.25))

result = body
for (x, y, r) in holes:
    cutter = cq.Solid.makeCylinder(r, 30.0, cq.Vector(x, y, -1.0), cq.Vector(0, 0, 1))
    result = result.cut(cutter)

result = result.clean()