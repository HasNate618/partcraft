import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
OVERALL_H   = 400.0
PAD_R       = 12.0
FOOT_R      = 28.0
SHAFT_R_LO  = 14.0
SHAFT_R_HI  = 12.0
SHAFT_TOP_Z = 356.0

ARM_ROOT_R  = 7.5
ARM_TIP_R   = 5.0
ARM_ROOT    = (-5.0, 328.0)   # (x, z) of arm root centre
ARM_TIP     = (22.0, 398.0)   # (x, z) of arm tip centre

dx = ARM_TIP[0] - ARM_ROOT[0]
dz = ARM_TIP[1] - ARM_ROOT[1]
ARM_LEN  = math.hypot(dx, dz)
ARM_TILT = math.degrees(math.atan2(dx, dz))

# ---------------- shaft + foot : one solid of revolution ----------------
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(PAD_R, 0)            # flat ground pad
    .lineTo(PAD_R, 4)
    .lineTo(FOOT_R, 26)          # flared foot (37 deg from vertical)
    .lineTo(FOOT_R, 36)
    .lineTo(SHAFT_R_LO, 50)      # concave return into the shaft
    .lineTo(SHAFT_R_HI, SHAFT_TOP_Z)
    .lineTo(0, SHAFT_TOP_Z)
    .close()
)
shaft = profile.revolve(360, (0, 0, 0), (0, 0, 1))

# ---------------- Y-fork head: two splayed tapered arms ----------------
def make_arm(sign):
    cone = cq.Solid.makeCone(ARM_ROOT_R, ARM_TIP_R, ARM_LEN,
                             pnt=(0, 0, 0), dir=(0, 0, 1))
    return (
        cq.Workplane("XY")
        .add(cone)
        .rotate((0, 0, 0), (0, 1, 0), sign * ARM_TILT)
        .translate((sign * ARM_ROOT[0], 0, ARM_ROOT[1]))
    )

result = shaft.union(make_arm(1)).union(make_arm(-1)).clean()