import cadquery as cq
import math
from cadquery import selectors

# ---------------- parameters (mm) ----------------
BASE_L, BASE_W, BASE_T = 80.0, 35.0, 5.0     # base plate
ARM_GAP, ARM_T, ARM_H, ARM_W = 40.0, 4.0, 25.0, 30.0  # saddle arms
R_IN = 36.0                                   # inner radius of arm curvature
R_OUT = R_IN + ARM_T
CX = ARM_GAP / 2.0 - R_IN                     # centre of arm curvature (x)

# ---------------- base plate ----------------
base = (cq.Workplane("XY")
        .box(BASE_L, BASE_W, BASE_T, centered=(True, True, False))
        .edges("|Z").fillet(6.0))

# ---------------- nose cut-out: 20 mm wide, 10 mm deep, base centre ----------------
nose = (cq.Workplane("XY")
        .moveTo(-10.0, 25.0)
        .lineTo(-10.0, 11.5)
        .threePointArc((-8.8284, 8.6716), (-6.0, 7.5))
        .lineTo(6.0, 7.5)
        .threePointArc((8.8284, 8.6716), (10.0, 11.5))
        .lineTo(10.0, 25.0)
        .close()
        .extrude(BASE_T + 2.0)
        .translate((0.0, 0.0, -1.0)))
base = base.cut(nose)

# round the vertical edges left by the cut-out
try:
    base = base.edges("|Z").fillet(2.5)
except Exception:
    pass

# round top and bottom perimeters
for f_sel in (">Z", "<Z"):
    for r in (1.2, 0.8, 0.5):
        try:
            base = base.faces(f_sel).edges().fillet(r)
            break
        except Exception:
            continue

# ---------------- curved arm profile (built in the XZ plane) ----------------
th_in = math.asin(ARM_H / R_IN)
th_out = math.asin(ARM_H / R_OUT)
A = (ARM_GAP / 2.0, BASE_T)                                   # inner foot
B = (CX + R_IN * math.cos(th_in), BASE_T + ARM_H)             # inner top
C = (CX + R_OUT * math.cos(th_out), BASE_T + ARM_H)           # outer top
D = (ARM_GAP / 2.0 + ARM_T, BASE_T)                           # outer foot
Mi = (CX + R_IN * math.cos(th_in / 2.0), BASE_T + R_IN * math.sin(th_in / 2.0))
Mo = (CX + R_OUT * math.cos(th_out / 2.0), BASE_T + R_OUT * math.sin(th_out / 2.0))

prof = (cq.Workplane("XZ")
        .moveTo(*A)                      # (x, z) -> global (x, 0, z)
        .threePointArc(Mi, B)
        .lineTo(*C)
        .threePointArc(Mo, D)
        .close())
arm_r = prof.extrude(ARM_W / 2.0, both=True)

# round the arm (everything except the edges lying on the base top face)
for r in (1.0, 0.7, 0.4):
    try:
        arm_r = (arm_r.edges()
                 .filter(lambda e: e.Center().z > BASE_T + 0.1)
                 .fillet(r))
        break
    except Exception:
        continue

arm_l = arm_r.mirror("YZ")

# ---------------- assembly ----------------
result = base.union(arm_r).union(arm_l)

# round the concave joints where the arms meet the base
for box in (((19.0, -16.0, 4.3), (25.5, 16.0, 5.3)),
            ((-25.5, -16.0, 4.3), (-19.0, 16.0, 5.3))):
    for r in (1.5, 1.0, 0.6):
        try:
            result = result.edges(selectors.BoxSelector(box[0], box[1])).fillet(r)
            break
        except Exception:
            continue

result = result.clean()