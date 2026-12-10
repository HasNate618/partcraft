import cadquery as cq
from math import radians, sin

# ---------------- parameters (mm) ----------------
W        = 180.0   # back plate width
H        = 205.0   # back plate height (largest that fits the 250x210x210 bed at 10 deg tilt)
T        = 4.0     # back plate thickness
LEDGE_D  = 25.0    # bottom lip: depth in front of plate face
LEDGE_H  = 12.0    # bottom ledge thickness (in-plane)
LIP_H    = 25.0    # front retaining lip height above ledge top
LIP_T    = 6.0     # front lip thickness
SIDE_T   = 4.0     # side lip thickness
SIDE_D   = 12.0    # side lip depth in front of plate face
SIDE_H   = 60.0    # side lip height from plate bottom
TILT     = 10.0    # back tilt (deg)
SCREW_X  = 70.0    # +/- -> 140 mm spacing
SCREW_D  = 4.5     # screw clearance hole
CSK_D    = 9.0     # countersink head dia
SCREW_Y  = 170.0   # screw hole height (local)
EMB      = 1.0     # embed lips into plate for a robust fuse

# ---------------- back plate ----------------
# x: -90..90, y: 0..H, z: 0..T  (z = 0 is the back / wall face)
plate = cq.Workplane("XY").box(W, H, T, centered=(True, False, False))

# ---------------- bottom lip (25 mm ledge + 25 mm front retaining lip) ----------------
ledge = (
    cq.Workplane("XY")
    .box(W, LEDGE_H, LEDGE_D + EMB, centered=(True, False, False))
    .translate((0, 0, T - EMB))          # protrudes 25 mm in front of plate face
)
front_lip = (
    cq.Workplane("XY")
    .box(W, LEDGE_H + LIP_H, LIP_T, centered=(True, False, False))
    .translate((0, 0, T + LEDGE_D - LIP_T))
)

# ---------------- side lips: 12 mm deep, 60 mm tall ----------------
dock = plate.union(ledge).union(front_lip)
for sx in (-1, 1):
    side = (
        cq.Workplane("XY")
        .box(SIDE_T, SIDE_H, SIDE_D + EMB, centered=(True, False, False))
        .translate((sx * (W / 2 - SIDE_T / 2), 0, T - EMB))
    )
    dock = dock.union(side)

# ---------------- two countersunk screw holes, 140 mm apart ----------------
for sx in (-1, 1):
    x = sx * SCREW_X
    thru = cq.Solid.makeCylinder(
        SCREW_D / 2, T + 4, cq.Vector(x, SCREW_Y, -2), cq.Vector(0, 0, 1)
    )
    csk = cq.Solid.makeCone(
        CSK_D / 2, SCREW_D / 2, (CSK_D - SCREW_D) / 2,
        cq.Vector(x, SCREW_Y, T), cq.Vector(0, 0, -1)
    )
    dock = dock.cut(thru).cut(csk)

# ---------------- tilt back 10 deg: bottom away from wall, top edge on wall ----------------
dock = (
    dock.rotate((0, 0, 0), (1, 0, 0), -TILT)
    .translate((0, 0, H * sin(radians(TILT))))
)

result = dock