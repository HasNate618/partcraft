import cadquery as cq

# ---- parameters (mm) ----
SHAFT_D    = 12.0      # nominal shaft diameter the collar fits over
BORE_D     = 12.4      # printed clearance bore (slip fit)
OD         = 22.0
LENGTH     = 12.0
FLAT_DEPTH = 2.5       # milled flat, measured inward from the OD
SCREW_D    = 3.6       # pilot hole for an M4 set screw (self-tapping in plastic)
CHAM       = 0.6       # bore lead-in chamfer
CSK        = 0.6       # countersink at the screw hole entry

r_out   = OD / 2.0
r_bore  = BORE_D / 2.0
r_screw = SCREW_D / 2.0
flat_x  = r_out - FLAT_DEPTH          # 8.5 mm from the axis

# ---- outer body: cylinder (axis = Z, so the bore prints vertically) ----
body = cq.Workplane("XY").circle(r_out).extrude(LENGTH)

# ---- milled flat on the +X side, running the full length ----
body = body.cut(
    cq.Workplane("XY")
    .box(2 * r_out, 2 * r_out, LENGTH + 4, centered=(False, True, True))
    .translate((flat_x, 0.0, LENGTH / 2.0))
)

# ---- radial pilot hole for the set screw, through the flat into the bore ----
body = body.cut(
    cq.Workplane("YZ")
    .circle(r_screw)
    .extrude(r_out + 2.0)
    .translate((0.0, 0.0, LENGTH / 2.0))
)

# ---- countersink at the screw hole entry (so the set screw sits flush) ----
csk = cq.Solid.makeCone(
    r_screw, r_screw + CSK, CSK,
    cq.Vector(flat_x, 0.0, LENGTH / 2.0), cq.Vector(1.0, 0.0, 0.0)
)

# ---- bore with chamfered lead-ins at both ends ----
bore = cq.Solid.makeCylinder(r_bore, LENGTH, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
bore = bore.fuse(
    cq.Solid.makeCone(r_bore + CHAM, r_bore, CHAM, cq.Vector(0, 0, -CHAM), cq.Vector(0, 0, 1))
)
bore = bore.fuse(
    cq.Solid.makeCone(r_bore, r_bore + CHAM, CHAM, cq.Vector(0, 0, LENGTH), cq.Vector(0, 0, 1))
)

body = body.cut(cq.Workplane(obj=csk))
body = body.cut(cq.Workplane(obj=bore))

result = body