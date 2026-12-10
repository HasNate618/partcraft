import cadquery as cq

# ---- parameters (mm) ----
PLATE = 320.0        # square back plate side
TH = 5.0             # plate thickness
BOTTOM_LIP = 40.0    # bottom lip projection (perpendicular to plate)
BOTTOM_T = 10.0      # bottom lip wall thickness
SIDE_LIP = 25.0      # side lip projection
SIDE_T = 6.0         # side lip wall thickness
FOOT_W = 12.0        # base foot width (front-to-back, on the floor)
FOOT_H = 12.0        # base foot height
TILT = 15.0          # degrees back from vertical

# ---- build flat: plate in XY (x=-160..160, y=0..320), front = +Z ----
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

# ---- tilt back 15 deg from vertical (rotate 75 deg about X) ----
body = body.rotate((0, 0, 0), (1, 0, 0), 90.0 - TILT)

# ---- base foot: 12 mm wide, full width, flush with the plate back plane ----
foot = (cq.Workplane("XY")
        .box(PLATE, FOOT_W, FOOT_H, centered=(True, False, False))
        .translate((0, -FOOT_W, 0)))

result = body.union(foot)

# sanity: sit exactly on z = 0
bb = result.val().BoundingBox()
result = result.translate((0, 0, -bb.zmin))