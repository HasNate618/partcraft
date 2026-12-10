import cadquery as cq
import math

# ---- key dimensions (mm) ----
R_BASE_OUT = 31.0     # outer radius at the foot ring
R_TOP_OUT  = 38.0     # outer radius at the top (before the lip)
H          = 73.0     # overall height
FLOOR_TOP  = 11.0     # inner soil floor height
RECESS_TOP = 7.0      # centre height of the drainage recess ceiling
RECESS_R   = 27.0     # radius where the recess cone meets the bed plane
AXIS = ((0, 0, 0), (0, 0, 1))


def spin(pts):
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, *AXIS)


# ---- outer shell ----
outer = spin([
    (30.4, 0.0),        # bed contact (small chamfer on the outside of the foot)
    (31.0, 1.0),
    (R_TOP_OUT, 66.0),  # main tapered body
    (38.8, 68.5),       # rolled rim flare
    (38.8, 71.5),
    (37.0, 73.0),       # top chamfer
    (0.0, 73.0),
    (0.0, 0.0),
])

# ---- soil cavity ----
cavity = spin([
    (28.78, FLOOR_TOP),  # inner wall at the floor
    (35.5, 73.0),        # inner wall at the rim
    (0.0, 73.0),
    (0.0, FLOOR_TOP),
])

# ---- drainage recess under the floor (cone so it prints without bridging) ----
recess = spin([
    (0.0, RECESS_TOP),
    (5.0, RECESS_TOP),
    (RECESS_R, 0.0),
    (0.0, 0.0),
])

result = outer.cut(cavity).cut(recess)

# ---- drainage holes through the soil floor into the recess ----
holes = [(0.0, 0.0, 3.0)]
for i in range(6):
    a = math.radians(60 * i)
    holes.append((15.0 * math.cos(a), 15.0 * math.sin(a), 2.25))

for (x, y, r) in holes:
    cutter = cq.Solid.makeCylinder(r, 30.0, cq.Vector(x, y, -1.0), cq.Vector(0, 0, 1))
    result = result.cut(cutter)

result = result.clean()