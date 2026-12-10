import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W         = 180.0   # base width (X)
BASE_T    = 8.0     # base plate thickness
ARM_L     = 120.0   # arm length along its own axis
ARM_T     = 6.0     # arm plate thickness
ANG_DEG   = 60.0    # arm angle from horizontal
GAP       = 70.0    # clear gap between the two arm inner faces
LIP_L     = 12.0    # lip length (horizontal, into the slot)
LIP_H     = 6.0     # lip height above base top
BRACE     = 20.0    # rear brace bar (Y x Z)
EMB       = 2.0     # embed into base for clean unions
FRONT_EXT = 13.0    # base overhang in front of front arm

a  = math.radians(ANG_DEG)
s  = math.sin(a)     # 0.8660
c  = math.cos(a)     # 0.5
tn = math.tan(a)     # 1.7321

run   = ARM_L * c          # 60.0
rise  = ARM_L * s          # 103.92
z_top = BASE_T + rise      # 111.92
z_bot = BASE_T - EMB       # 6.0
dy_b  = EMB / tn           # 1.1547

# front arm inner face meets base top (z=8) at y = 0
yF_in  = 0.0
yF_out = yF_in - ARM_T / s      # -6.928
yF_top = yF_in + run            # 60.0

# rear arm inner face, perpendicular gap GAP behind
yR_in  = yF_in + GAP / s        # 80.83
yR_out = yR_in + ARM_T / s      # 87.76
yR_top = yR_in + run            # 140.83

base_front = yF_out - FRONT_EXT # -19.93
base_back  = yR_out + BRACE     # 107.76

def plate(pts):
    return (cq.Workplane("YZ").polyline(pts).close()
            .extrude(W).translate((-W / 2, 0, 0)))

# front arm: inner face, top end, outer face, bottom edge (buried in base)
front_arm = plate([(yF_in - dy_b, z_bot),
                   (yF_top, z_top),
                   (yF_top - ARM_T * s, z_top + ARM_T * c),
                   (yF_out - dy_b, z_bot)])

rear_arm = plate([(yR_in + dy_b, z_bot),
                  (yR_top, z_top),
                  (yR_top + ARM_T * s, z_top + ARM_T * c),
                  (yR_out + dy_b, z_bot)])

base = (cq.Workplane("XY")
        .box(W, base_back - base_front, BASE_T, centered=(True, False, False))
        .translate((0, base_front, 0)))

front_lip = (cq.Workplane("XY")
             .box(W, LIP_L, LIP_H + EMB, centered=(True, False, False))
             .translate((0, yF_in, z_bot)))

rear_lip = (cq.Workplane("XY")
            .box(W, LIP_L, LIP_H + EMB, centered=(True, False, False))
            .translate((0, yR_in - LIP_L, z_bot)))

brace = (cq.Workplane("XY")
         .box(W, BRACE, BRACE + EMB, centered=(True, False, False))
         .translate((0, yR_out, z_bot)))

result = (base.union(front_arm).union(rear_arm)
              .union(front_lip).union(rear_lip).union(brace).clean())