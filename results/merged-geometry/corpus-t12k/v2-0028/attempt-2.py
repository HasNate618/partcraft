import cadquery as cq

# ---------------------------------------------------------------
# Under-desk headphone hook
#   plate : 70 x 40 x 3 mm, top face at z = 0 (screwed to desk)
#   arm   : 6 mm thick, 25 mm wide, sweeps out +X and down,
#           ending in a 180 deg up-curl that forms the cradle
# ---------------------------------------------------------------

PLATE_L = 70.0
PLATE_W = 40.0
PLATE_T = 3.0
ARM_W = 25.0
ARM_T = 6.0
HOLE_D = 4.0

# ---- mounting plate (z from -PLATE_T to 0) ----
plate = (
    cq.Workplane("XY", origin=(0, 0, -PLATE_T))
    .box(PLATE_L, PLATE_W, PLATE_T, centered=(True, True, False))
    .edges("|Z")
    .fillet(6.0)
)

# ---- arm centreline, in the XZ plane (y = 0) ----
# start under the middle of the plate, exit tangentially at the front edge
path = (
    cq.Workplane("XZ")
    .moveTo(20.0, -3.0)
    .threePointArc((31.314, -7.686), (36.0, -19.0))   # R16, 90 deg bend down
    .lineTo(36.0, -23.0)
    .threePointArc((26.0, -33.0), (16.0, -23.0))      # R10 cradle curl, 180 deg
)

# rectangular section, perpendicular to the path start (+X)
profile = cq.Workplane("YZ", origin=(20.0, 0.0, -3.0)).rect(ARM_W, ARM_T)

arm = profile.sweep(path, isFrenet=False)

part = plate.union(arm)

# ---- two 4 mm screw holes through the plate ----
part = part.cut(
    cq.Workplane("XY", origin=(0, 0, -PLATE_T - 1.0))
    .pushPoints([(-25.0, 0.0), (5.0, 0.0)])
    .circle(HOLE_D / 2.0)
    .extrude(PLATE_T + 2.0)
)

result = part