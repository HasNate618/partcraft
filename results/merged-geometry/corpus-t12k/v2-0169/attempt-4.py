import cadquery as cq
import math

PLATE_W, PLATE_H, PLATE_T = 60.0, 100.0, 6.0
ARM_T, ARM_W = 5.0, 30.0
Ri, Ro = 15.0, 20.0
Z_ARM_BOT = -50.0
Zc = Z_ARM_BOT + Ro - ARM_T     # -30
Xc = PLATE_T + 60.0 - Ro        # 46
Z_IN = Zc - Ri                  # -45

plate = cq.Workplane("XY").box(PLATE_T, PLATE_W, PLATE_H, centered=(False, True, True))
arm = (cq.Workplane("XY")
       .box(Xc + 8 - PLATE_T, ARM_W, ARM_T, centered=(False, True, False))
       .translate((PLATE_T, 0, Z_ARM_BOT)))

a = math.radians(-45.0)
inner_mid = (Xc + Ri * math.cos(a), Zc + Ri * math.sin(a))
outer_mid = (Xc + Ro * math.cos(a), Zc + Ro * math.sin(a))
cradle = (cq.Workplane("XZ")
          .moveTo(Xc, Z_IN)
          .threePointArc(inner_mid, (Xc + Ri, Zc))
          .lineTo(Xc + Ro, Zc)
          .threePointArc(outer_mid, (Xc, Z_ARM_BOT))
          .close()
          .extrude(ARM_W / 2.0, both=True))

result = plate.union(arm).union(cradle)