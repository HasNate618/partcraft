import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BASE_L   = 240.0     # X, length along the drawer
BASE_W   = 85.0      # Y, depth
BASE_T   = 6.0
CORNER_R = 10.0

WALL_L   = 220.0
WALL_T   = 6.0
WALL_H   = 66.0      # wall height above base top

PEG_Z    = 60.0      # peg axis height above the base bottom
PEG_LEN  = 50.0      # peg length from the wall face
PEG_R    = 6.0       # peg radius (D12 -> fits 25 mm cores and up)
PEG_FR   = 2.5       # root fillet radius
PEG_XS   = (-80.0, 0.0, 80.0)

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .box(BASE_L, BASE_W, BASE_T, centered=(True, False, False))
    .edges("|Z")
    .fillet(CORNER_R)
)

# ---------------- back wall ----------------
wall = (
    cq.Workplane("XY")
    .box(WALL_L, WALL_T, WALL_H, centered=(True, False, False))
    .translate((0, 0, BASE_T))
    .edges("|Z")
    .fillet(2.0)
    .faces(">Z")
    .edges()
    .fillet(1.5)
)

# ---------------- one cantilever peg (revolved profile) ----------------
def make_peg(length, r, fr):
    # profile drawn in the YZ plane: local u -> global Y (peg axis), local v -> global Z (radius)
    a = 0.29289 * fr            # 1 - cos45 for the root fillet arc midpoint
    tip_mx = length - r + r * 0.70711
    tip_my = r * 0.70711
    prof = (
        cq.Workplane("YZ")
        .moveTo(0.0, 0.0)
        .lineTo(0.0, r + fr)
        .threePointArc((a, r + a), (fr, r))                 # root fillet
        .lineTo(length - r, r)                              # peg body
        .threePointArc((tip_mx, tip_my), (length, 0.0))     # rounded tip
        .lineTo(0.0, 0.0)
        .close()
    )
    # NOTE: revolve axis is given in workplane-local coords; local x == global Y here
    return prof.revolve(360.0, (0, 0, 0), (1, 0, 0))

part = base.union(wall)
for x in PEG_XS:
    part = part.union(make_peg(PEG_LEN, PEG_R, PEG_FR).translate((x, WALL_T, PEG_Z)))

result = part.clean()

# ---------------- report ----------------
bb = result.val().BoundingBox()
print("bbox  X: %.1f..%.1f  Y: %.1f..%.1f  Z: %.1f..%.1f"
      % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
print("volume: %.0f mm^3" % result.val().Volume())
print("solid valid:", result.val().isValid())