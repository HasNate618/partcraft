import cadquery as cq

# Bearing-retaining shaft collar for an 8 mm shaft / 608-series bearing.
# The reduced-diameter nose forms a bearing contact shoulder; the larger body
# carries an M4 set screw. Print upright on the flange face.

shaft_d = 8.2          # clearance bore for 8 mm shaft
body_od = 16.0         # main collar outside diameter
body_len = 10.0        # main collar length
flange_od = 13.0       # bearing-side contact shoulder diameter
flange_len = 1.5       # shoulder thickness
set_screw_d = 3.6      # tapping/self-tapping pilot for M4 set screw
set_screw_z = flange_len + 5.0

# Main collar body
body = (
    cq.Workplane("XY")
    .circle(body_od / 2.0)
    .extrude(body_len)
    .translate((0.0, 0.0, flange_len))
)

# Bearing-side reduced shoulder
flange = cq.Workplane("XY").circle(flange_od / 2.0).extrude(flange_len)

collar = body.union(flange)

# Through bore
bore = (
    cq.Workplane("XY")
    .circle(shaft_d / 2.0)
    .extrude(flange_len + body_len + 2.0)
    .translate((0.0, 0.0, -1.0))
)
collar = collar.cut(bore)

# Radial set-screw hole through one side only
screw_hole = (
    cq.Workplane("XY")
    .circle(set_screw_d / 2.0)
    .extrude(body_od / 2.0 + 2.0)
    .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0)
    .translate((0.0, 0.0, set_screw_z))
)
collar = collar.cut(screw_hole)

# Break sharp edges at both ends
collar = collar.faces(">Z").edges().chamfer(0.4)
collar = collar.faces("<Z").edges().chamfer(0.4)

result = collar