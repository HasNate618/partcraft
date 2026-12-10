import cadquery as cq
from math import sqrt

R_OUT  = 37.5   # 75 mm outer diameter
R_BORE = 34.5   # 69 mm bore above the step (3 mm walls)
R_RIM  = 31.5   # 63 mm rim hole -> 6 mm rim bead wall at the top
R_LOW  = 30.0   # 60 mm bore below the internal step
H      = 95.0   # overall height
FLOOR  = 4.0    # floor thickness
Z_STEP = 34.0   # step ledge 30 mm above the floor face
Z_BEAD = 92.0   # bead equator height
RB     = 3.0    # bead / fillet radius (6 mm bead)

s2 = sqrt(2.0)

# mid point of the outer rim-bead arc: centre (34.5, 92), r = 3
bead_mid = (R_BORE + RB / s2, Z_BEAD + RB / s2)
# mid point of the inner floor fillet: centre (33, 7), r = 3
fil_mid = (33.0 - RB / s2, 7.0 - RB / s2)

prof = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_OUT, 0)                      # bottom face
    .lineTo(R_OUT, Z_BEAD)                 # outer wall
    .threePointArc(bead_mid, (R_BORE, H))  # 6 mm rim bead, rounded over the top
    .lineTo(R_RIM, H)                      # top face of the bead
    .lineTo(R_RIM, Z_BEAD)                 # bead inner (6 mm thick rim)
    .lineTo(R_BORE, 89.0)                  # 45 deg lead-in to the bore
    .lineTo(R_BORE, Z_STEP)                # main bore
    .lineTo(R_LOW, Z_STEP)                 # internal step ledge
    .lineTo(R_LOW, 7.0)                    # lower bore, 60 mm
    .threePointArc(fil_mid, (33.0, FLOOR)) # floor fillet
    .lineTo(0, FLOOR)                      # floor face
    .close()
)

result = prof.revolve(360, (0, 0, 0), (0, 1, 0))