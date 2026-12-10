import cadquery as cq
import math

FLOOR_TOP  = 11.0
RECESS_TOP = 7.0
RECESS_R   = 27.0
AXIS = ((0, 0, 0), (0, 0, 1))


def spin(pts):
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, *AXIS).val()


# ---- outer shell ----
outer = spin([
    (30.4, 0.0),        # bed contact (chamfer on the outside of the foot ring)
    (31.0, 1.0),
    (38.0, 66.0),       # tapered body
    (38.8, 68.5),       # rolled rim flare
    (38.8, 71.5),
    (37.0, 73.0),       # top chamfer
    (0.0, 73.0),
    (0.0, 0.0),
])

# ---- soil cavity ----
cavity = spin([
    (28.78, FLOOR_TOP),
    (35.5, 73.0),
    (0.0, 73.0),
    (0.0, FLOOR_TOP),
])

# ---- drainage recess under the floor (cone: no long bridge to print) ----
recess = spin([
    (0.0, RECESS_TOP),
    (5.0, RECESS_TOP),
    (RECESS_R, 0.0),
    (0.0, 0.0),
])

pot = outer.cut(cavity).cut(recess)

# ---- drainage holes ----
cutter = None
specs = [(0.0, 0.0, 3.0)]
for i in range(6):
    a = math.radians(60.0 * i)
    specs.append((15.0 * math.cos(a), 15.0 * math.sin(a), 2.25))
for (x, y, r) in specs:
    c = cq.Solid.makeCylinder(r, 30.0, cq.Vector(x, y, -1.0), cq.Vector(0, 0, 1))
    cutter = c if cutter is None else cutter.fuse(c)

body = pot.cut(cutter).clean()

solids = cq.Workplane("XY").newObject([body]).solids().vals()
solids = sorted(solids, key=lambda s: s.Volume(), reverse=True)
result = solids[0]