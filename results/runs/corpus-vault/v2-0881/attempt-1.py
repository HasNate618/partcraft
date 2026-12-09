import cadquery as cq

# ---- parameters (mm) ----
SHAFT_D    = 12.0      # nominal shaft diameter
BORE_D     = 12.4      # printed clearance bore (slip fit over a 12 mm shaft)
OD         = 22.0
LENGTH     = 12.0
FLAT_DEPTH = 2.5       # milled flat, measured inward from the OD
SCREW_D    = 3.6       # pilot hole for an M4 set screw (self-tapping in plastic)
CHAM       = 0.6

r_out  = OD / 2.0
r_bore = BORE_D / 2.0
flat_x = r_out - FLAT_DEPTH          # 8.5 mm from the axis

# ---- ring body (axis = Z, so the bore prints vertically) ----
body = (
    cq.Workplane("XY")
    .circle(r_out)
    .circle(r_bore)
    .extrude(LENGTH)
)

# ---- milled flat on the +X side, full length ----
body = body.cut(
    cq.Workplane("XY")
    .box(2 * r_out, 2 * r_out, LENGTH + 4, centered=(False, True, True))
    .translate((flat_x, 0.0, LENGTH / 2.0))
)

# ---- radial pilot hole for the set screw, drilled through the flat into the bore ----
body = body.cut(
    cq.Workplane("YZ")
    .circle(SCREW_D / 2.0)
    .extrude(r_out + 2.0)
    .translate((0.0, 0.0, LENGTH / 2.0))
)

# ---- lead-in chamfers on the bore (helps slide the collar onto the shaft) ----
body = body.edges(cq.selectors.RadiusSelector(r_bore)).chamfer(CHAM)

result = body