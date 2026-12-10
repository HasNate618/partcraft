import cadquery as cq

# ---------------------------------------------------------------
# Wall mounted curtain holdback
# Printed with the wall face of the plate on the bed, so the arm
# grows straight up out of the plate -> no supports needed.
# ---------------------------------------------------------------

PLATE_W  = 64.0    # width along the wall          (X)
PLATE_H  = 40.0    # height when installed         (Y)
PLATE_T  = 8.0     # thickness / stand-off of wall face
CORNER_R = 8.0

SCREW_X  = 23.0    # screw positions along the plate
HOLE_D   = 5.0     # 4 mm screw clearance
CSK_D    = 9.5
CSK_A    = 90.0

# ---------------- wall plate ----------------
plate = (
    cq.Workplane("XY")
    .rect(PLATE_W, PLATE_H)
    .extrude(PLATE_T)
    .edges("|Z")
    .fillet(CORNER_R)
)

# countersunk fixing holes (screw heads sit on the front face,
# hidden behind the arm once installed)
plate = (
    plate.faces(">Z").workplane()
    .pushPoints([(-SCREW_X, 0.0), (SCREW_X, 0.0)])
    .cskHole(HOLE_D, CSK_D, CSK_A)
)

# ---------------- arm + finial, revolved about Z ----------------
profile = (
    cq.Workplane("XZ")
    .moveTo(0.0, 6.0)          # start just inside the plate
    .lineTo(16.0, 6.0)         # buried base gives a clean boolean
    .lineTo(16.0, PLATE_T)     # exits the plate face
    .lineTo(14.0, 16.0)        # base flare / gusset
    .lineTo(9.0, 78.0)         # tapered arm (26 -> 18 diameter)
    .lineTo(17.0, 92.0)        # finial flare, ~60 deg from horizontal
    .lineTo(17.0, 94.0)
    .threePointArc((12.0, 96.5), (0.0, 97.5))   # domed cap
    .close()
)

arm = profile.revolve(360.0, (0.0, 0.0), (0.0, 1.0))

result = plate.union(arm)