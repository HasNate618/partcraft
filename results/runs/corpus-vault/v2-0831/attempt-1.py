import math
import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_W    = 30.0    # across the pipe
PLATE_H    = 55.0    # vertical
PLATE_T    = 4.0     # back-plate thickness
CORNER_R   = 4.0
HOLE_D     = 4.5
HOLE_PITCH = 40.0

R_IN     = 24.0      # cradle bore radius
WALL     = 5.0       # cradle wall
R_OUT    = R_IN + WALL          # 29
CRADLE_W = 30.0      # cradle length along the pipe axis
CY       = 16.0      # cradle arc centre, out from the wall plane
CZ       = 14.5      # cradle arc centre height (keeps cradle centred on the plate)

# ---------------- back plate ----------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_W, PLATE_T, PLATE_H, centered=(True, False, True))
    .edges("|Y")
    .fillet(CORNER_R)
)

# two 4.5 mm fixing holes on 40 mm centres
holes = (
    cq.Workplane("XZ")
    .pushPoints([(0.0, HOLE_PITCH / 2), (0.0, -HOLE_PITCH / 2)])
    .circle(HOLE_D / 2)
    .extrude(PLATE_T * 2, both=True)
)
plate = plate.cut(holes)

# ---------------- semicircular cradle (half annulus, opening upwards) ----------------
BIG = 200.0
cradle = (
    cq.Workplane("YZ")
    .center(CY, CZ)
    .circle(R_OUT)
    .circle(R_IN)
    .extrude(CRADLE_W / 2, both=True)
)
# keep the lower half only
cradle = cradle.cut(
    cq.Workplane("XY").box(BIG, BIG, BIG, centered=(True, True, False)).translate((0, 0, CZ))
)
# trim flush with the wall plane so the back of the part is flat
cradle = cradle.cut(
    cq.Workplane("XY").box(BIG, BIG, BIG, centered=(True, True, True)).translate((0, -BIG / 2, 0))
)

part = plate.union(cradle)

# ---------------- blend cradle into the plate ----------------
z_out = CZ - math.sqrt(R_OUT ** 2 - (CY - PLATE_T) ** 2)   # outer blend line
z_in  = CZ - math.sqrt(R_IN ** 2 - (CY - PLATE_T) ** 2)    # inner (bore) blend line
xa, xb = -PLATE_W / 2 - 0.2, PLATE_W / 2 + 0.2

part = part.edges(
    cq.selectors.BoxSelector((xa, PLATE_T - 0.3, z_out - 0.3), (xb, PLATE_T + 0.3, z_out + 0.3))
).fillet(2.0)
part = part.edges(
    cq.selectors.BoxSelector((xa, PLATE_T - 0.3, z_in - 0.3), (xb, PLATE_T + 0.3, z_in + 0.3))
).fillet(1.5)

result = part