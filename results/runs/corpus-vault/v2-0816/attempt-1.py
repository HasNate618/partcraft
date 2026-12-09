import cadquery as cq

# ---- parameters (mm) ----
BODY_D   = 10.0   # spacer body diameter
GAP      = 12.0   # clear height between the two boards
FLANGE_D = 16.0   # flange diameter (spreads load, stops pull-through)
FLANGE_T = 2.0    # flange thickness
HOLE_D   = 3.4    # through hole, M3 screw clearance
CH       = 0.6    # chamfer size
FIL      = 1.0    # fillet radius at body/flange junction

R_h = HOLE_D / 2.0
R_b = BODY_D / 2.0
R_f = FLANGE_D / 2.0
TOP = FLANGE_T + GAP
# 45 deg point on the fillet arc (centre at R_b+FIL, FLANGE_T+FIL)
fil_mid = (R_b + FIL - FIL * 0.70711, FLANGE_T + FIL - FIL * 0.70711)

# half cross-section drawn in the XZ plane (x = radius, y = height)
profile = (
    cq.Workplane("XZ")
    .moveTo(R_h, 0)
    .lineTo(R_f, 0)                                  # flange underside
    .lineTo(R_f, FLANGE_T)                           # flange rim
    .lineTo(R_b + FIL, FLANGE_T)                     # flange top land
    .threePointArc(fil_mid, (R_b, FLANGE_T + FIL))   # fillet into body
    .lineTo(R_b, TOP - CH)                           # body outer wall
    .lineTo(R_b - CH, TOP)                           # top edge chamfer
    .lineTo(R_h + CH, TOP)                           # top land
    .lineTo(R_h, TOP - CH)                           # bore top chamfer
    .lineTo(R_h, CH)                                 # bore wall
    .lineTo(R_h + CH, 0)                             # bore bottom chamfer
    .close()
)

result = profile.revolve(360.0, (0, 0, 0), (0, 1, 0))