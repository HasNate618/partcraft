import cadquery as cq
from cadquery import Vector

# ------------------------------------------------------------------
# Wall-mounted garden hose hanger / winder
#  - mounting plate (4 countersunk screws) against the wall (Y=0)
#  - J-shaped arm: grasshopper hook the coiled hose drapes over
#  - arm is a hollow tube (OD 60) so the hose gets a generous bend radius
# ------------------------------------------------------------------

PLATE_W = 110.0     # X
PLATE_H = 140.0     # Z
PLATE_T = 8.0       # Y thickness

TUBE_RO = 30.0      # outer radius of arm
WALL    = 6.0
TUBE_RI = TUBE_RO - WALL

RUN_Y   = 105.0     # end of the straight horizontal run
BEND_R  = 45.0      # radius of the up-bend
TIP_Z   = 98.0      # top of the retaining lip
BORE_START_Y = 24.0 # bore starts inside the tube (closed root)

K = 0.70710678


def j_path(y0, ztop):
    """Path: straight run along +Y, 90 deg bend up, straight up to ztop."""
    return (cq.Workplane("YZ")
            .moveTo(y0, 0)
            .lineTo(RUN_Y, 0)
            .threePointArc((RUN_Y + BEND_R * K, BEND_R * (1.0 - K)),
                           (RUN_Y + BEND_R, BEND_R))
            .lineTo(RUN_Y + BEND_R, ztop)
            .wire())


outer_path = j_path(PLATE_T, TIP_Z)
inner_path = j_path(BORE_START_Y, TIP_Z + 12.0)

arm_outer = (cq.Workplane("XZ", origin=(0, PLATE_T, 0))
             .circle(TUBE_RO)
             .sweep(outer_path))
arm_inner = (cq.Workplane("XZ", origin=(0, BORE_START_Y, 0))
             .circle(TUBE_RI)
             .sweep(inner_path))
arm = arm_outer.cut(arm_inner)

# ---- mounting plate
plate = (cq.Workplane("XY")
         .box(PLATE_W, PLATE_T, PLATE_H, centered=(True, False, True))
         .edges("|Y").fillet(9.0))

# ---- screw holes: 4x M5, countersunk from the front face
for x in (-38.0, 38.0):
    for z in (-48.0, 48.0):
        thru = cq.Solid.makeCylinder(4.5, PLATE_T + 2.0,
                                     Vector(x, -1.0, z), Vector(0, 1, 0))
        csk = cq.Solid.makeCone(8.5, 4.5, 4.0,
                                Vector(x, PLATE_T, z), Vector(0, -1, 0))
        plate = plate.cut(thru).cut(csk)

# ---- spray-nozzle / hose-end peg under the arm (L shaped, rounded tip)
peg_y = 44.0
peg_z = -55.0
peg = cq.Solid.makeCylinder(7.0, peg_y - PLATE_T + 2.0,
                            Vector(0, PLATE_T - 1.0, peg_z), Vector(0, 1, 0))
peg = peg.fuse(cq.Solid.makeCylinder(7.0, 24.0,
                                     Vector(0, peg_y, peg_z), Vector(0, 0, 1)))
peg = peg.fuse(cq.Solid.makeSphere(7.0, Vector(0, peg_y, peg_z + 24.0)))
peg = peg.fuse(cq.Solid.makeSphere(7.0, Vector(0, peg_y, peg_z)))

result = plate.union(arm).union(peg).clean()