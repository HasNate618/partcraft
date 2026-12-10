import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
PAD_R       = 12.0
FOOT_R      = 28.0
SHAFT_R_LO  = 14.0
SHAFT_R_HI  = 12.0
SHAFT_TOP_Z = 356.0

ARM_ROOT_R  = 7.5
ARM_TIP_R   = 5.0
ARM_ROOT    = (-5.0, 328.0)   # (x, z) arm root centre
ARM_TIP     = (22.0, 398.0)   # (x, z) arm tip centre

dx = ARM_TIP[0] - ARM_ROOT[0]
dz = ARM_TIP[1] - ARM_ROOT[1]
ARM_LEN  = math.hypot(dx, dz)
ARM_TILT = math.degrees(math.atan2(dx, dz))

def cyl(r, h, z):
    return cq.Solid.makeCylinder(r, h, pnt=cq.Vector(0, 0, z), dir=cq.Vector(0, 0, 1))

def cone(r1, r2, h, z):
    return cq.Solid.makeCone(r1, r2, h, pnt=cq.Vector(0, 0, z), dir=cq.Vector(0, 0, 1))

# ---------------- foot + shaft, stacked solids of revolution ----------------
parts = [
    cyl(PAD_R, 4.0, 0.0),                          # flat ground pad
    cone(PAD_R, FOOT_R, 22.0, 4.0),                # flared foot, 36 deg off vertical
    cyl(FOOT_R, 10.0, 26.0),                       # foot band
    cone(FOOT_R, SHAFT_R_LO, 14.0, 36.0),          # concave return into shaft
    cone(SHAFT_R_LO, SHAFT_R_HI, SHAFT_TOP_Z - 50.0, 50.0),   # tapering shaft
]

# ---------------- Y-fork head: two splayed tapered arms ----------------
for sign in (1, -1):
    arm = (
        cq.Solid.makeCone(ARM_ROOT_R, ARM_TIP_R, ARM_LEN,
                          pnt=cq.Vector(0, 0, 0), dir=cq.Vector(0, 0, 1))
        .rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), sign * ARM_TILT)
        .translate(cq.Vector(sign * ARM_ROOT[0], 0, ARM_ROOT[1]))
    )
    parts.append(arm)

wp = cq.Workplane("XY")
for p in parts:
    wp = wp.add(p)

result = wp.combine().val()