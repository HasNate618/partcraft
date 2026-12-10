import cadquery as cq

# ---- Dimensions (mm) ----
H        = 25.0    # overall height
FLOOR    = 3.0     # floor thickness
R_TOP_O  = 100.0   # outer radius at rim (200 mm OD)
R_RIM_I  = 85.0    # inner radius at rim  -> 15 mm wide flat rim
R_FLOOR_I= 90.0    # cavity radius at floor level (gentle inward taper going up)
R_BOT_O  = 91.48   # outer radius at z=0 (2.5 mm wall at the bottom, outward slope)

# ---- Revolved cross section (r, z) ----
pts = [
    (0.0,        0.0),      # bottom centre
    (R_BOT_O,    0.0),      # outer bottom edge
    (R_TOP_O,    H),        # outer top edge
    (R_RIM_I,    H),        # rim inner edge (flat annular top)
    (R_FLOOR_I,  FLOOR),    # cavity floor edge
    (0.0,        FLOOR),    # floor centre
]

dish = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# soften the concave floor-to-wall junction (easier cleaning, better print)
dish = dish.edges(
    cq.selectors.NearestToPointSelector((R_FLOOR_I, 0.0, FLOOR))
).fillet(3.0)

# small edge break on the bottom outer edge
dish = dish.edges(
    cq.selectors.NearestToPointSelector((R_BOT_O, 0.0, 0.0))
).fillet(1.5)

result = dish