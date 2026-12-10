import cadquery as cq

# ------------------------------------------------------------------
# Wall-mounted oven-mitt hook rack, built directly in print
# orientation: back plate lying on the bed, hooks growing upward.
#   print X = width across the wall
#   print Y = "up" in use
#   print Z = outward from the wall
# ------------------------------------------------------------------
PLATE_W, PLATE_H, PLATE_T = 120.0, 50.0, 6.0
HOOK_X   = 33.0          # hook centres
BAR_W    = 10.0          # hook width across X
BAR_T    = 7.0           # hook thickness in the bend plane
BEND_R   = 8.0           # bend radius of the hook centreline
ARM_Y    = 2.0           # hook axis position (-> 27 mm up in use)
ARM_OUT  = 20.0          # how far the arm reaches out from the wall
TIP      = 8.0           # length of the upturned tip

# ---- back plate ------------------------------------------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_W, PLATE_H, PLATE_T, centered=(True, True, False))
    .edges("|Z").fillet(8.0)
)

# two countersunk wall-screw holes
plate = (
    plate.faces(">Z").workplane()
    .pushPoints([(-50.0, 0.0), (50.0, 0.0)])
    .cskHole(4.2, 8.5, 90)
)

# ---- hook ------------------------------------------------------
def make_hook(x):
    mid = (ARM_Y + BEND_R - BEND_R * 0.70710678,
           ARM_OUT + BEND_R * 0.70710678)
    end = (ARM_Y + BEND_R, ARM_OUT + BEND_R)

    path = (
        cq.Workplane("YZ", origin=(x, 0, 0))
        .moveTo(ARM_Y, 3.0)
        .lineTo(ARM_Y, ARM_OUT)
        .threePointArc(mid, end)
        .lineTo(ARM_Y + BEND_R + TIP, ARM_OUT + BEND_R)
    )

    prof = cq.Workplane("XY", origin=(x, ARM_Y, 3.0)).slot2D(BAR_W, BAR_T)

    return prof.sweep(path, makeSolid=True, isFrenet=False)

part = plate.union(make_hook(-HOOK_X)).union(make_hook(HOOK_X))

# soften / reinforce the hook-to-plate junctions
def root_rim(e):
    bb = e.BoundingBox()
    if abs(bb.zmin - PLATE_T) > 0.05 or abs(bb.zmax - PLATE_T) > 0.05:
        return False
    return abs(abs(e.Center().x) - HOOK_X) < 6.0

rim = [
    e for e in part.edges().vals()
    if abs(e.BoundingBox().zmin - PLATE_T) < 0.05
    and abs(e.BoundingBox().zmax - PLATE_T) < 0.05
    and abs(abs(e.Center().x) - HOOK_X) < 6.0
]
part = part.newObject(rim).fillet(2.0)

result = part