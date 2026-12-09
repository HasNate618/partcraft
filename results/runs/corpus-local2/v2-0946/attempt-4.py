import cadquery as cq
import math

# ---- parameters (mm) -------------------------------------------------
OD_R      = 20.0     # rim radius  -> 40 mm outside diameter
HALF_W    = 8.0      # half of the 16 mm face width
BORE_R    = 5.0      # 10 mm axle bore
BORE_CH   = 0.8      # bore edge chamfer
RIM_CH    = 1.0      # rim corner chamfer
GROOVE_H  = 5.0      # groove half-mouth at the OD -> 10 mm wide opening
ROOT_R    = 15.0     # sharp V root radius (90 deg groove, 5 mm deep)
FILLET_R  = 1.5      # root fillet

# fillet geometry for the 90 deg V notch
t   = FILLET_R * math.sqrt(2.0)   # fillet centre offset along the mid plane
cx  = ROOT_R + t                  # fillet centre radius
tx  = ROOT_R + t / 2.0            # tangency point radial coord
tz  = t / 2.0                     # tangency point axial coord
mid = cx - FILLET_R               # arc apex (deepest point) radius

prof = (
    cq.Workplane("XZ")
    .moveTo(BORE_R, -(HALF_W - BORE_CH))          # bore wall, bottom side
    .lineTo(BORE_R + BORE_CH, -HALF_W)            # bore chamfer
    .lineTo(OD_R - RIM_CH, -HALF_W)               # bottom face
    .lineTo(OD_R, -(HALF_W - RIM_CH))             # rim chamfer
    .lineTo(OD_R, -GROOVE_H)                      # outer rim (lower flange)
    .lineTo(tx, -tz)                              # lower groove flank
    .threePointArc((mid, 0.0), (tx, tz))          # filleted V root
    .lineTo(OD_R, GROOVE_H)                       # upper groove flank
    .lineTo(OD_R, HALF_W - RIM_CH)                # outer rim (upper flange)
    .lineTo(OD_R - RIM_CH, HALF_W)                # rim chamfer
    .lineTo(BORE_R + BORE_CH, HALF_W)             # top face
    .lineTo(BORE_R, HALF_W - BORE_CH)             # bore chamfer
    .close()                                      # back down the bore wall
)

# revolve about the wheel axis (world Z = local Y of the XZ workplane)
result = prof.revolve(360.0, (0, 0, 0), (0, 1, 0))