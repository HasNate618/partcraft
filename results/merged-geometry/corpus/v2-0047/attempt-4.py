import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
PLATE_T = 9.0      # wall plate thickness (X, against the wall)
PLATE_H = 85.0     # wall plate height  (Y)
W       = 30.0     # constant width of the flat bar (Z) -> print height
ARM_TOP = 58.0     # y of the arm upper (hose cradle) surface
ARM_T   = 36.0     # arm thickness in Y
ROOT_X  = 120.0    # x where the crook arc begins
CROOK_R = 45.0     # crook inner radius (hose cradle)
SWEEP   = 105.0    # crook sweep, degrees
FIL_ARM = 8.0      # blend radius, arm <-> plate
FIL_TOP = 6.0      # plate top corner radius
HOLE_D  = 5.5      # screw clearance hole dia (#8 / M5)
HOLE_Y  = (15.0, 70.0)

CY    = ARM_TOP + CROOK_R     # crook centre Y
Y_BOT = ARM_TOP - ARM_T       # 22
R_OUT = CROOK_R + ARM_T       # 81
CX    = ROOT_X
A0    = -90.0
A1    = A0 + SWEEP
AM    = A0 + SWEEP / 2.0
S     = math.sqrt(2.0) / 2.0

def P(r, deg):
    a = math.radians(deg)
    return (CX + r * math.cos(a), CY + r * math.sin(a))

# ---- J-shaped side profile (X = out from wall, Y = up) ----
profile = (
    cq.Workplane("XY")
    .moveTo(0.0, 0.0)                                    # plate, bottom back
    .lineTo(PLATE_T, 0.0)                                # plate bottom
    .lineTo(PLATE_T, Y_BOT + FIL_ARM)                    # up the plate front face
    .threePointArc((PLATE_T + FIL_ARM * (1 - S), Y_BOT + FIL_ARM * (1 - S)),
                   (PLATE_T + FIL_ARM, Y_BOT))           # blend into arm underside
    .lineTo(ROOT_X, Y_BOT)                               # arm underside, straight
    .threePointArc(P(R_OUT, AM), P(R_OUT, A1))           # crook outer arc
    .lineTo(*P(CROOK_R, A1))                             # tip end face (radial)
    .threePointArc(P(CROOK_R, AM), P(CROOK_R, A0))       # crook inner (cradle) arc
    .lineTo(PLATE_T + FIL_ARM, ARM_TOP)                  # arm top, back to wall
    .threePointArc((PLATE_T + FIL_ARM * (1 - S), ARM_TOP - FIL_ARM * (1 - S)),
                   (PLATE_T, ARM_TOP - FIL_ARM))         # blend into plate front face
    .lineTo(PLATE_T, PLATE_H - FIL_TOP)
    .threePointArc((PLATE_T - FIL_TOP * (1 - S), PLATE_H - FIL_TOP * (1 - S)),
                   (PLATE_T - FIL_TOP, PLATE_H))         # top-right round
    .lineTo(FIL_TOP, PLATE_H)
    .threePointArc((FIL_TOP * (1 - S), PLATE_H - FIL_TOP * (1 - S)),
                   (0.0, PLATE_H - FIL_TOP))             # top-left round
    .close()
)

part = profile.extrude(W)

# ---- screw holes through the plate (axis along X) ----
cutter = (
    cq.Workplane("YZ", origin=(-2.0, 0.0, 0.0))
    .pushPoints([(y, W / 2.0) for y in HOLE_Y])
    .circle(HOLE_D / 2.0)
    .extrude(PLATE_T + 4.0)
)
probe = part.val().isValid()
part = part.cut(cutter)
print("valid before cut:", probe, " after:", part.val().isValid())

result = part