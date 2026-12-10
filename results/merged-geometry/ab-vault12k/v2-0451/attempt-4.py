import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BASE_W = 170.0     # overall width  (X)
BASE_D = 120.0     # overall depth  (Y)
BASE_T = 6.0       # base plate thickness
CORNER_R = 10.0    # base corner radius

ARM_H = 40.0       # arm height above the base top face
R_IN = 30.0        # cradle radius (matches the grips)
WALL = 5.0         # wall thickness
R_OUT = R_IN + WALL
LIP = 8.0          # retaining lip width (points inward)
ARM_LEN = 70.0     # arm length along Y

ARM_OUT_X = 82.0            # outer face of the arm at its foot
CX = ARM_OUT_X - R_OUT      # cradle arc centre  = 47
Z0 = BASE_T + WALL          # arc start height   = 11
ARM_TOP = BASE_T + ARM_H    # arm top            = 46
IN_X = CX + R_IN            # inner face at foot = 77
IN_TOP = Z0 + R_IN          # top of inner arc   = 41

NOTCH_W = 12.0     # USB cable notch width
NOTCH_D = 25.0     # notch depth from the rear edge

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .rect(BASE_W, BASE_D)
    .extrude(BASE_T)
    .edges("|Z")
    .fillet(CORNER_R)
)

# ---------------- cradle arm (right hand side) ----------------
c45 = math.cos(math.radians(45))
mid_in = (CX + R_IN * c45, Z0 + R_IN * c45)      # midpoint of inner R30 arc
mid_out = (CX + R_OUT * c45, Z0 + R_OUT * c45)   # midpoint of outer R35 arc

arm_profile = (
    cq.Workplane("XZ")
    .moveTo(IN_X, BASE_T)
    .lineTo(IN_X, Z0)
    .threePointArc(mid_in, (CX, IN_TOP))          # inner R30 cradle surface
    .lineTo(CX - LIP, IN_TOP)                     # retaining lip underside
    .lineTo(CX - LIP, ARM_TOP)                    # lip inner end
    .lineTo(CX, ARM_TOP)                          # arm top face
    .threePointArc(mid_out, (ARM_OUT_X, Z0))      # outer R35 wall
    .lineTo(ARM_OUT_X, BASE_T)
    .close()
)

right_arm = arm_profile.extrude(ARM_LEN / 2.0, both=True)
left_arm = right_arm.mirror("YZ")

dock = base.union(right_arm).union(left_arm)

# soften the arm / base junction (stress relief + finish)
dock = dock.edges(cq.selectors.BoxSelector((-84, -36, 5.4), (84, 36, 6.6))).fillet(2.0)

# ---------------- USB cable notch at the rear centre ----------------
rear = BASE_D / 2.0
slot = (
    cq.Workplane("XY")
    .center(0, rear - NOTCH_D)
    .circle(NOTCH_W / 2.0)
    .extrude(BASE_T + 4)
    .translate((0, 0, -2))
    .union(
        cq.Workplane("XY")
        .center(0, (rear - NOTCH_D + rear + 5) / 2.0)
        .rect(NOTCH_W, NOTCH_D + 5)
        .extrude(BASE_T + 4)
        .translate((0, 0, -2))
    )
)

result = dock.cut(slot)