import cadquery as cq
import math

# ---- parameters (mm) ----
PLATE = 320.0
TH = 5.0
BOTTOM_LIP = 40.0
BOTTOM_T = 10.0
SIDE_LIP = 25.0
SIDE_T = 6.0
FOOT_W = 12.0
FOOT_H = 12.0
TILT = 15.0
ROT = 90.0 - TILT
S = 0.6  # diagnostic scale only

plate = cq.Workplane("XY").box(PLATE, PLATE, TH, centered=(True, False, False))
lip_b = (cq.Workplane("XY")
         .box(PLATE, BOTTOM_T, BOTTOM_LIP, centered=(True, False, False))
         .translate((0, 0, TH)))
lip_l = (cq.Workplane("XY")
         .box(SIDE_T, PLATE, SIDE_LIP, centered=(False, False, False))
         .translate((-PLATE / 2, 0, TH)))
lip_r = (cq.Workplane("XY")
         .box(SIDE_T, PLATE, SIDE_LIP, centered=(False, False, False))
         .translate((PLATE / 2 - SIDE_T, 0, TH)))

body = plate.union(lip_b).union(lip_l).union(lip_r)
body = body.rotate((0, 0, 0), (1, 0, 0), ROT)

nx, ny, nz = 0.0, -math.sin(math.radians(ROT)), math.cos(math.radians(ROT))
cutter = (cq.Workplane("XY")
          .box(2000, 2000, 2000, centered=True)
          .rotate((0, 0, 0), (1, 0, 0), ROT)
          .translate((-1000 * nx, -1000 * ny, -1000 * nz)))
foot = (cq.Workplane("XY")
        .box(PLATE, 2 * FOOT_W, FOOT_H, centered=(True, True, False))
        .cut(cutter))

result = body.union(foot)
bb = result.val().BoundingBox()
result = result.translate((0, 0, -bb.zmin))
result = result.val().scale(S)