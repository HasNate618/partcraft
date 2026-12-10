import cadquery as cq

# ------------------------------------------------------------------
# Dishcloth hanger for a tap
# All bends happen in the YZ plane; the part is a constant 25 mm
# wide strip, 3 mm thick, so the whole thing is one extruded profile.
#   Y = 0..3   strap faces (thickness 3 mm)
#   Z = 0      underside of the lower arm
#   Z = 90     top of the hook
# ------------------------------------------------------------------
T = 3.0          # strip thickness
W = 25.0         # strip width (X)

# --- profile nodes (u = Y, v = Z) ---------------------------------
# bottom strap->arm bend: outer R9 centred (9,9), inner R6 same centre
# upturned end:            outer R5 centred (30,5), inner R2 same centre
# hook:                    outer R15.5 / inner R12.5 centred (15.5,74.5) -> 25 mm inside
# hook rear leg ends at Z = 62  -> internal hook height = 87 - 62 = 25 mm
# arm tip front face Y = 35, lip top Z = 10 (rounded cap R1.5)

prof = (
    cq.Workplane("YZ")
    .moveTo(0.0, 9.0)
    .threePointArc((2.63604, 2.63604), (9.0, 0.0))        # outer bend, strap -> arm
    .lineTo(30.0, 0.0)                                     # arm underside
    .threePointArc((33.53553, 1.46447), (35.0, 5.0))       # outer bend, upturn
    .lineTo(35.0, 10.0)                                    # lip front face
    .threePointArc((33.5, 11.5), (32.0, 10.0))             # rounded lip top
    .lineTo(32.0, 5.0)                                     # lip back face
    .threePointArc((31.41421, 3.58579), (30.0, 3.0))       # inner bend, upturn
    .lineTo(9.0, 3.0)                                      # arm top face
    .threePointArc((4.75736, 4.75736), (3.0, 9.0))         # inner bend, arm -> strap
    .lineTo(3.0, 74.5)                                     # strap back face
    .threePointArc((15.5, 87.0), (28.0, 74.5))             # hook inner arc R12.5
    .lineTo(28.0, 62.0)                                    # hook rear leg inner face
    .threePointArc((29.5, 60.5), (31.0, 62.0))             # rounded leg end
    .lineTo(31.0, 74.5)                                    # hook rear leg outer face
    .threePointArc((15.5, 90.0), (0.0, 74.5))              # hook outer arc R15.5
    .close()                                               # strap front face down to start
    .extrude(W)
)

# --- two 4 mm drainage holes through the flat of the lower arm ----
holes = (
    cq.Workplane("XY", origin=(0, 0, -5))
    .pushPoints([(12.5, 15.0), (12.5, 25.0)])
    .circle(2.0)
    .extrude(12.0)
)

result = prof.cut(holes)