import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W, H, T = 150.0, 40.0, 4.0          # back plate width / height / thickness

HOLE_D     = 4.5                    # clearance hole for screw
HOLE_PITCH = 120.0                  # hole spacing
CSK_D      = 9.0                    # countersink head diameter
CSK_DEG    = 90.0

HOOK_D     = 10.0
HOOK_R     = HOOK_D / 2.0
HOOK_PITCH = 45.0                   # hook spacing
REACH      = 22.0                   # forward projection from plate front face
BEND_R     = 6.0                    # centreline bend radius ( > HOOK_R, no cusp )
TIP_UP     = 5.0                    # straight upturned tip above the bend
HOOK_Z     = 18.0                   # hook axis height above plate bottom

# ---------------- back plate ----------------
plate = (
    cq.Workplane("XY")
    .box(W, T, H, centered=(True, True, False))
    .translate((0, T / 2.0, 0))
)

# ---------------- mounting holes + countersinks ----------------
csk_depth = (CSK_D - HOLE_D) / 2.0 / math.tan(math.radians(CSK_DEG / 2.0))

for sx in (-1, 1):
    hx = sx * HOLE_PITCH / 2.0
    through = cq.Solid.makeCylinder(
        HOLE_D / 2.0, T + 4.0, cq.Vector(hx, -2.0, H / 2.0), cq.Vector(0, 1, 0)
    )
    csk = cq.Solid.makeCone(
        HOLE_D / 2.0, CSK_D / 2.0, csk_depth,
        cq.Vector(hx, T - csk_depth, H / 2.0), cq.Vector(0, 1, 0)
    )
    plate = plate.cut(through).cut(csk)

# ---------------- hooks ----------------
y_tip  = T + REACH - HOOK_R          # 21 : axis of the upturned tip
y_arc0 = y_tip - BEND_R              # 15 : start of the bend
arc_mid = (
    y_arc0 + BEND_R * math.cos(math.radians(-45.0)),
    HOOK_Z + BEND_R + BEND_R * math.sin(math.radians(-45.0)),
)

def make_hook(x):
    profile = cq.Workplane("XZ", origin=(x, 3.0, HOOK_Z)).circle(HOOK_R)
    path = (
        cq.Workplane("YZ", origin=(x, 0, 0))
        .moveTo(3.0, HOOK_Z)
        .lineTo(y_arc0, HOOK_Z)
        .threePointArc(arc_mid, (y_tip, HOOK_Z + BEND_R))
        .lineTo(y_tip, HOOK_Z + BEND_R + TIP_UP)
    )
    return profile.sweep(path)

result = plate
for hx in (-HOOK_PITCH, 0.0, HOOK_PITCH):
    result = result.union(make_hook(hx))

result = result.clean()