import cadquery as cq

# ---------------- parameters (mm) ----------------
BW, BD, BH = 120.0, 116.0, 10.0     # base plate width (X), depth (Y), thickness
PX, PT     = 45.0, 10.0             # side plate centre offset in X, thickness
BASIN_X, BASIN_Y = 64.0, 40.0       # drip basin footprint
BASIN_FLOOR, BASIN_DEPTH = 4.0, 24.0

# Side-plate outline in the Y-Z plane.
# V-notch apex (20,39) cradles the lid rim; long 35 deg back-leaning edge
# carries the lid's convex face, tip flattened at (98,146)->(104,146).
pts = [(10, 0), (10, 52), (20, 39), (31, 52), (98, 146), (104, 146), (104, 0)]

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