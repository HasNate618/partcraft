import cadquery as cq

# ---- parameters (mm) ----
H        = 16.0      # overall height
R_OB     = 59.5      # outer radius at bottom
R_OT     = 63.0      # outer radius at top (draft for printing)
SLOPE    = (R_OT - R_OB) / H
CH       = 1.5       # edge bevels
R_IN     = 57.0      # inner rim radius (pot sits inside here)
Z_FLOOR  = 3.0       # floor thickness above the bed
R_FLOOR  = 55.0      # catch-floor radius
FR       = 2.0       # floor-to-wall fillet
R_PAD    = 41.0      # raised pad the pot stands on
Z_PAD    = 8.0       # pad top height (above the water sump)
PR       = 1.5       # pad edge fillet
K        = 0.7071067812

def wr(z):
    return R_OB + SLOPE * z

# ---- meridian profile in the XZ plane (local x = radius, local y = height) ----
prof = (
    cq.Workplane("XZ")
    .moveTo(58.5, 0)                                            # bottom face, outer edge
    .lineTo(wr(CH), CH)                                         # bottom bevel up to outer wall
    .lineTo(wr(H - CH), H - CH)                                 # tapered outer wall
    .lineTo(wr(H - CH) - CH, H)                                 # top bevel
    .lineTo(R_IN + 0.8, H)                                      # rim top face
    .lineTo(R_IN, H - 0.8)                                      # soft inner rim chamfer
    .lineTo(R_IN, Z_FLOOR + FR)                                 # vertical inner rim wall
    .threePointArc((R_FLOOR + FR * K, Z_FLOOR + FR - FR * K),
                   (R_FLOOR, Z_FLOOR))                          # cove into the catch floor
    .lineTo(R_PAD, Z_FLOOR)                                     # water catch floor
    .lineTo(R_PAD, Z_PAD - PR)                                  # raised pad side
    .threePointArc((R_PAD - PR + PR * K, Z_PAD - PR + PR * K),
                   (R_PAD - PR, Z_PAD))                         # pad top edge radius
    .lineTo(0, Z_PAD)                                           # flat pot seat
    .lineTo(0, 0)                                               # axis
    .close()
)

result = prof.revolve(360.0, (0, 0, 0), (0, 1, 0))