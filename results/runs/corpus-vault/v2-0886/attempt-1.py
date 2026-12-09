import cadquery as cq

# ---------------- dimensions (mm) ----------------
BOLT_BORE_D = 6.4     # clearance bore for an M6 bolt shank
BARREL_OD   = 9.8     # slip fit into a 10 mm hole
BARREL_LEN  = 10.0    # barrel length below the flange
FLANGE_OD   = 16.0    # flange bears on the workpiece face
FLANGE_T    = 2.5

CH_BORE   = 0.6       # lead-in chamfer on the bore, both ends
CH_BARREL = 0.6       # lead-in chamfer on the barrel tip
CH_FLANGE = 0.5       # break on the flange underside edge

rb = BOLT_BORE_D / 2.0
ro = BARREL_OD / 2.0
rf = FLANGE_OD / 2.0
z0 = 0.0                    # flange underside (print bed face)
z1 = FLANGE_T               # flange top
z2 = FLANGE_T + BARREL_LEN  # barrel tip

# Closed revolved profile: (radius, height) in the XZ plane
profile = [
    (rb + CH_BORE,   z0),          # flange underside -> bore bottom chamfer
    (rb,             z0 + CH_BORE),
    (rb,             z2 - CH_BORE),# bore wall
    (rb + CH_BORE,   z2),          # bore top chamfer
    (ro - CH_BARREL, z2),          # barrel tip face
    (ro,             z2 - CH_BARREL),
    (ro,             z1),          # barrel wall down to flange
    (rf,             z1),          # flange top face
    (rf,             z0 + CH_FLANGE),
    (rf - CH_FLANGE, z0),          # flange underside
]

result = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
)

result = result.clean()