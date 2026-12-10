import cadquery as cq

W = 500.0      # overall width  (X)
D = 220.0      # overall depth  (Y)
H = 90.0       # overall height (Z)
T = 6.0        # top plate / side wall thickness
R = 3.0        # 3 mm fillet radius (outer edges)
RIN = 4.0      # radius used on the two re-entrant inner corners
HOLE_D = 40.0  # cable hole diameter
HOLE_Y = 75.0  # hole centre, offset from mid-depth toward the back (+Y)

hw = W / 2.0       # 250
hd = D / 2.0       # 110
zi = H - T         # 84  underside of the top plate
xi = hw - T        # 244 inner face of the side panel

k = 0.7071067811865476

# ---- 2D cross-section: inverted U, every corner already rounded ----
prof = (
    cq.Workplane("XZ")
    .moveTo(-hw, R)                                    # bottom of left leg
    .lineTo(-hw, H - R)                                # up outer left face
    .threePointArc((-hw + R - R * k, H - R + R * k), (-hw + R, H))
    .lineTo(hw - R, H)                                 # across the top
    .threePointArc((hw - R + R * k, H - R + R * k), (hw, H - R))
    .lineTo(hw, R)                                     # down outer right face
    .threePointArc((hw - R, 0.0), (xi, R))             # round right leg bottom
    .lineTo(xi, zi - RIN)                              # up inner right face
    .threePointArc((xi - RIN + RIN * k, zi - RIN + RIN * k), (xi - RIN, zi))
    .lineTo(-xi + RIN, zi)                             # under the top plate
    .threePointArc((-xi + RIN - RIN * k, zi - RIN + RIN * k), (-xi, zi - RIN))
    .lineTo(-xi, R)                                    # down inner left face
    .threePointArc((-hw + R, 0.0), (-hw, R))           # round left leg bottom
    .close()
)

body = prof.extrude(D)

# centre the solid on the origin in Y
bb = body.val().BoundingBox()
body = body.translate((0.0, -(bb.ymin + bb.ymax) / 2.0, 0.0))

# ---- round the front and back face outlines (all remaining edges) ----
body = body.edges("|Y").fillet(R)
body = body.edges("<Y").fillet(R)
body = body.edges(">Y").fillet(R)

# ---- 40 mm cable hole through the top plate, back centre ----
# body = (
#     body.faces(">Z").workplane()
#     .center(0.0, HOLE_Y)
#     .hole(HOLE_D)
# )

result = body