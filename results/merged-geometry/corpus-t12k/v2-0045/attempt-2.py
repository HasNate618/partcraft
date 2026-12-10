import cadquery as cq

# ---------------- parameters (mm) ----------------
BW, BD, BH = 120.0, 124.0, 10.0     # base plate width (X), depth (Y), thickness
PX, PT     = 45.0, 10.0             # side plate centre offset in X, thickness
BASIN_X, BASIN_Y = 64.0, 40.0       # drip basin footprint
BASIN_FLOOR, BASIN_DEPTH = 4.0, 24.0

# Side-plate outline in the Y-Z plane.
# V-notch apex (22,37) cradles the lid rim at X=+/-45 (rim point 23,39 for a
# 240 dia lid leaning 35 deg from vertical).  Rail (63.5,52)->(111.4,120.4) is
# tangent to the lid's convex face at (108,115.5), extended 6 mm past contact.
pts = [(10, 0), (10, 52), (22, 37), (33, 52), (63.5, 52), (111.4, 120.4), (111.4, 0)]

# ---------------- base tray ----------------
base = (
    cq.Workplane("XY")
      .rect(BW, BD)
      .extrude(BH)
      .edges("|Z")
      .fillet(12)
      .translate((0, BD / 2.0, 0))
)

# ---------------- the two leaning side plates ----------------
plate = cq.Workplane("YZ").polyline(pts).close().extrude(PT)
right = plate.translate((PX - PT / 2.0, 0, 0))
left  = plate.translate((-PX - PT / 2.0, 0, 0))

# ---------------- drip basin ----------------
basin = (
    cq.Workplane("XY")
      .rect(BASIN_X, BASIN_Y)
      .extrude(BASIN_DEPTH)
      .edges("|Z")
      .fillet(6)
      .translate((0, 26, BASIN_FLOOR))
)

result = base.union(right).union(left).cut(basin)

result = result.clean()