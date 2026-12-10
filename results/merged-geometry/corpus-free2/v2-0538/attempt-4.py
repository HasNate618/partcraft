import cadquery as cq
import math

# ---- parameters (mm) ----
PLATE = 320.0        # 12 inch sleeve: square back plate side
TH = 5.0             # back plate thickness
BOTTOM_LIP = 40.0    # bottom lip projection (perpendicular to plate)
BOTTOM_T = 10.0      # bottom lip wall thickness
SIDE_LIP = 25.0      # side lip projection
SIDE_T = 6.0         # side lip wall thickness
FOOT_W = 12.0        # base foot width (floor contact, front to back)
FOOT_H = 12.0        # base foot height
TILT = 15.0          # back plate tilted 15 deg back from vertical
ROT = 90.0 - TILT

# ---- build "flat": plate in XY (x = -160..160, y = 0..320), front = +Z ----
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
# tilt 15 deg back from vertical: rotate 75 deg about X so +Z -> forward & up
body = body.rotate((0, 0, 0), (1, 0, 0), ROT)

# ---- base foot: 12 mm wide floor contact, full width, rear flush with plate ----
nx, ny, nz = 0.0, -math.sin(math.radians(ROT)), math.cos(math.radians(ROT))
cutter = (cq.Workplane("XY")
          .box(2000, 2000, 2000, centered=True)
          .rotate((0, 0, 0), (1, 0, 0), ROT)
          .translate((-1000 * nx, -1000 * ny, -1000 * nz)))
foot = (cq.Workplane("XY")
        .box(PLATE, 2 * FOOT_W, FOOT_H, centered=(True, True, False))
        .cut(cutter))

result = body.union(foot)

# sit exactly on the floor plane z = 0
bb = result.val().BoundingBox()
result = result.translate((0, 0, -bb.zmin))