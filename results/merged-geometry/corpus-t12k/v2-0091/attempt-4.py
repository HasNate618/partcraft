import cadquery as cq
from cadquery import selectors

# ---------------- parameters (mm) ----------------
PLATE_W  = 110.0
PLATE_H  = 100.0
PLATE_T  = 6.0
CORNER_R = 16.0

CUP_OD    = 62.0
WALL      = 3.0
CUP_H     = 95.0
FLOOR_T   = 3.0
CUP_EMBED = 1.0

CUP_ID = CUP_OD - 2.0 * WALL          # 56
CUP_CY = CUP_EMBED + CUP_OD / 2.0     # 32

SCREW_D = 4.5
CBORE_D = 9.5
CBORE_T = 3.5
SCREW_X = 42.0
SCREW_Z = (20.0, 75.0)

# ---------------- back plate ----------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_W, PLATE_T, PLATE_H, centered=(True, False, False))
)
plate = plate.edges(">Z and |Y").fillet(CORNER_R)
plate = plate.edges("<Z and |Y").fillet(8.0)

# ---------------- pen cup ----------------
cup = (
    cq.Workplane("XY")
    .center(0, CUP_CY)
    .circle(CUP_OD / 2.0)
    .extrude(CUP_H)
)

body = plate.union(cup)

# hollow the cup (closed bottom of FLOOR_T)
bore = (
    cq.Workplane("XY")
    .center(0, CUP_CY)
    .circle(CUP_ID / 2.0)
    .extrude(CUP_H + 5.0)
    .translate((0, 0, FLOOR_T))
)
body = body.cut(bore)

# soften the cup / plate junction
try:
    body = (
        body.edges("|Z")
        .edges(selectors.BoxSelector((-25.0, 0.0, 0.0), (25.0, 8.0, CUP_H)))
        .fillet(2.0)
    )
except Exception:
    pass


# finger notch scooped out of the front rim
notch = cq.Solid.makeCylinder(
    16.0, 44.0, cq.Vector(-22.0, CUP_CY + CUP_OD / 2.0, CUP_H + 10.0), cq.Vector(1, 0, 0)
)
body = body.cut(notch)


# ---------------- wall mounting holes ----------------
def y_cyl(x, z, r, y0, y1):
    return cq.Solid.makeCylinder(
        r, y1 - y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0)
    )


cutters = []
for x in (-SCREW_X, SCREW_X):
    for z in SCREW_Z:
        cutters.append(y_cyl(x, z, SCREW_D / 2.0, -1.0, PLATE_T + 1.0))
        cutters.append(y_cyl(x, z, CBORE_D / 2.0, PLATE_T - CBORE_T, PLATE_T + 1.0))

for c in cutters:
    body = body.cut(c)

result = body