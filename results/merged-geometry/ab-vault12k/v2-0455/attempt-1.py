import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BASE_W, BASE_D, BASE_T = 180.0, 100.0, 8.0   # base plate
ARM_LEN, ARM_T = 120.0, 6.0                  # arm slope length, thickness
GAP = 70.0                                   # clear gap between arms
ANG = 60.0                                   # arm angle from horizontal
LIP_H, LIP_D = 12.0, 6.0                     # front lip: height above base, depth
SEAT = 16.0                                  # where arm front face meets base top
BRACE_L, BRACE_T = 20.0, 6.0                 # rear brace bar

s, c = math.sin(math.radians(ANG)), math.cos(math.radians(ANG))

# ---- arm + lip profile in the (y,z) plane ----
top = (SEAT + ARM_LEN * c, BASE_T + ARM_LEN * s)          # arm front face top
back_top = (top[0] + ARM_T * s, top[1] - ARM_T * c)       # arm back face top
tb = back_top[1] / s
back_bot = (back_top[0] - tb * c, 0.0)                    # back face at base bottom

pts = [
    (0.0, 0.0),
    (0.0, BASE_T + LIP_H),        # lip front face
    (LIP_D, BASE_T + LIP_H),      # lip top
    (LIP_D, BASE_T),              # lip back face down to base top
    (SEAT, BASE_T),               # flat seat for the tablet edge
    top,                          # arm front (tablet contact) face
    back_top,                     # arm top end face
    back_bot,                     # arm back face
]

arm = cq.Workplane("YZ").polyline(pts).close().extrude(ARM_T)
arm_l = arm.translate((GAP / 2.0, 0, 0))                       # inner face at x=+35
arm_r = arm.translate((-(GAP / 2.0 + ARM_T), 0, 0))            # inner face at x=-35

# ---- rear brace bar, flush with the arm backs near the top ----
b1 = (back_top[0] - s, back_top[1] + c)                        # 1 mm into the arms
b2 = (b1[0] - BRACE_L * c, b1[1] - BRACE_L * s)
b3 = (b2[0] + BRACE_T * s, b2[1] - BRACE_T * c)
b4 = (b1[0] + BRACE_T * s, b1[1] - BRACE_T * c)
brace = cq.Workplane("YZ").polyline([b1, b2, b3, b4]).close().extrude(GAP + 2.0 * ARM_T)
brace = brace.translate((-(GAP / 2.0 + ARM_T), 0, 0))

# ---- base plate ----
base = cq.Workplane("XY").box(BASE_W, BASE_D, BASE_T, centered=(True, False, False))

result = base.union(arm_l).union(arm_r).union(brace)
result = result.translate((0, -BASE_D / 2.0, 0))