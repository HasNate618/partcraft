import cadquery as cq

# Hidden shelf bracket (pair, identical) sliding into a 12 mm deep rebate.
# Assumptions where dimensions were omitted:
#   - Bracket plate 80 mm long x 40 mm wide x 11 mm thick (1 mm clearance in the 12 mm rebate)
#   - Tongue = front section of the plate, styled like a steel rod:
#       R6 rounded front corners + fully rounded (R5) top/bottom nose edges
#   - Two 5 mm dowel holes, through the thickness, 20 mm from the front edge,
#     spaced 24 mm apart across the width
#   - 4 mm screw hole through the thickness, centred, 8 mm in from the back end
#   - Outer (front-left) corner radiused R10

L, W, T = 80.0, 40.0, 11.0          # length, width, thickness
DOWEL_D, DOWEL_FROM_FRONT, DOWEL_SPACING = 5.0, 20.0, 24.0
SCREW_D, SCREW_FROM_BACK = 4.0, 8.0
R_OUTER, R_NOSE = 10.0, 6.0         # outer corner radius, rod-style nose radius

# Base plate: front at +X, back at -X, bottom at Z=0
bracket = cq.Workplane("XY").box(L, W, T, centered=(True, True, False))

# Outer front corner -> R10
bracket = bracket.edges("|Z and >X and <Y").fillet(R_OUTER)
# Other front corner -> R6 rod-style tongue nose
bracket = bracket.edges("|Z and >X").fillet(R_NOSE)
# Round the top and bottom edges of the front face for the steel-rod look
bracket = bracket.faces(">X").edges("%LINE").fillet(5.0)

# Cut holes (through the full thickness)
dowel_pts = [(L/2 - DOWEL_FROM_FRONT,  DOWEL_SPACING/2),
             (L/2 - DOWEL_FROM_FRONT, -DOWEL_SPACING/2)]
screw_pt = [(-L/2 + SCREW_FROM_BACK, 0.0)]

bracket = bracket.cut(
    cq.Workplane("XY").pushPoints(dowel_pts).circle(DOWEL_D/2)
      .extrude(T + 2).translate((0, 0, -1))
)
bracket = bracket.cut(
    cq.Workplane("XY").pushPoints(screw_pt).circle(SCREW_D/2)
      .extrude(T + 2).translate((0, 0, -1))
)

result = bracket