import cadquery as cq

# ---------------- parameters ----------------
PLATE_W, PLATE_D, PLATE_T = 62.0, 40.0, 6.0
HOLE_X = 23.5          # screw centres at (+-23.5, 0)
BELL_R = 18.0          # bell skirt radius
SKIRT_TOP = 12.0       # top of straight skirt
DOME_TOP = 29.0        # apex height
NSLOT = 8
SLOT_W = 1.0
SLOT_Z0, SLOT_Z1 = 15.0, 25.0
SLOT_R0, SLOT_R1 = 3.0, 27.0

# ---------------- base plate with countersunk M4 holes ----------------
plate = (
    cq.Workplane("XY")
    .rect(PLATE_W, PLATE_D)
    .extrude(PLATE_T)
    .edges("|Z")
    .fillet(8.0)
    .faces(">Z")
    .workplane()
    .pushPoints([(-HOLE_X, 0), (HOLE_X, 0)])
    .cskHole(4.5, 9.0, 90)
)

# ---------------- compliant bell (revolved profile) ----------------
mid_x = BELL_R * 0.70711
mid_z = SKIRT_TOP + (DOME_TOP - SKIRT_TOP) * 0.70711

bell = (
    cq.Workplane("XZ")
    .moveTo(0, 4)                       # buried 2 mm into the plate
    .lineTo(BELL_R, 4)
    .lineTo(BELL_R, SKIRT_TOP)
    .threePointArc((mid_x, mid_z), (0, DOME_TOP))
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

body = plate.union(bell)

# ---------------- radial slits -> spring petals ----------------
for i in range(NSLOT):
    slit = (
        cq.Workplane("XY")
        .box(SLOT_R1 - SLOT_R0, SLOT_W, SLOT_Z1 - SLOT_Z0, centered=(False, True, False))
        .translate((SLOT_R0, 0, SLOT_Z0))
        .rotate((0, 0, 0), (0, 0, 1), i * 360.0 / NSLOT)
    )
    body = body.cut(slit)

# stress-relief fillet where the compliant bell meets the mounting plate
body = body.edges(cq.selectors.NearestToPointSelector((BELL_R, 0, PLATE_T))).fillet(1.5)

result = body.clean()