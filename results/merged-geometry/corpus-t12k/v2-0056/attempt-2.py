import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
PLATE_W = 245.0      # backplate width (245 so the part fits a 250 mm bed)
PLATE_H = 100.0      # backplate height
T       = 4.0        # wall thickness (plate, shelf, lip)
DEPTH   = 90.0       # shelf depth
LIP_H   = 20.0       # front lip height
TILT    = 10.0       # shelf upward angle (deg)
GAP     = 4.0        # gap between the two shelves
SHELF_W = (PLATE_W - GAP) / 2.0      # 148 mm each
SHELF_Z = 10.0       # back-bottom of shelf above plate bottom
HOLE_D  = 5.0
HOLE_X  = 120.0
HOLE_Z  = 75.0

# ---------------- backplate (XZ plane, front face at y = 0) ----------------
back = (cq.Workplane("XY")
        .box(PLATE_W, T, PLATE_H, centered=(True, False, False))
        .translate((0, -T, 0)))


def make_shelf(width, xc):
    """Tilted shelf plank + front lip, built flat then rotated up 10 deg."""
    body = (cq.Workplane("XY")
            .box(width, DEPTH + T, T, centered=(True, False, False))
            .translate((0, -T, 0)))                     # y: -4 .. 90, z: 0..4
    lip = (cq.Workplane("XY")
           .box(width, T, LIP_H, centered=(True, False, False))
           .translate((0, DEPTH - T, T)))               # front edge wall 20 mm tall
    s = body.union(lip)
    s = s.rotate((0, 0, 0), (1, 0, 0), TILT)            # front edge lifts up
    s = s.translate((xc, 0, SHELF_Z))
    return s


x_off = SHELF_W / 2.0 + GAP / 2.0                       # 76 mm
s1 = make_shelf(SHELF_W, -x_off)
s2 = make_shelf(SHELF_W, x_off)

part = back.union(s1).union(s2)

# ---------------- two 5 mm mounting holes through the backplate ----------------
holes = None
for x in (-HOLE_X, HOLE_X):
    h = (cq.Workplane("XZ")
         .center(x, HOLE_Z)
         .circle(HOLE_D / 2.0)
         .extrude(12, both=True))
    holes = h if holes is None else holes.union(h)

result = part.cut(holes).clean()

print("solids:", result.solids().size())
print("volume:", result.val().Volume() / 1000.0, "cm^3")