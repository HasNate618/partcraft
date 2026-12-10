import cadquery as cq

# ------------------------------------------------------------------
# Wall-mounted garden-hose hook  (mounted coords: X = width,
# Y = out of wall, Z = up).  Printed in the mounting orientation:
# the plate stands on its bottom edge, the arm lies flat on the bed,
# the hook curves up -> no supports needed.
# ------------------------------------------------------------------
R    = 24.0    # bend centre-line radius
T    = 12.0    # bar thickness (in the bend plane)
W    = 16.0    # bar width across X
ARM  = 50.0    # straight arm length out from the wall face
TOP  = 64.0    # height of the top of the tip
PW, PH, PT = 64.0, 64.0, 8.0   # wall plate width / height / thickness
GUS  = 30.0    # gusset apex on the wall
FILL = 3.0     # bar edge round

ro  = R + T / 2.0        # 30  outer bend radius
ri  = R - T / 2.0        # 18  inner bend radius
c45 = 0.70710678

# ---------------- arm + J hook (one extruded profile) ----------------
arm = (
    cq.Workplane("YZ")
    .moveTo(-1.0, 0.0)                                    # inside the plate
    .lineTo(ARM, 0.0)                                     # arm underside (flat, on the bed)
    .threePointArc((ARM + ro * c45, R + T / 2 - ro * c45),   # outer surface of the bend
                   (ARM + ro, R + T / 2))
    .lineTo(ARM + ro, TOP)                                # outer face of the tip
    .lineTo(ARM + ri, TOP)                                # tip top
    .lineTo(ARM + ri, R + T / 2)                          # inner face of the tip
    .threePointArc((ARM + ri * c45, R + T / 2 - ri * c45),   # inner surface of the bend
                   (ARM, T))
    .lineTo(18.0, T)                                      # arm top face
    .lineTo(-1.0, GUS)                                    # 45 deg gusset into the plate
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0.0, 0.0))
    .edges().fillet(FILL)
)

# ---------------- wall plate ----------------
plate = (
    cq.Workplane("XY")
    .box(PW, PT, PH)
    .translate((0.0, -PT / 2.0, PH / 2.0))     # Y in [-8,0], Z in [0,64]
    .edges("|Y").fillet(10.0)                  # rounded corners
)
plate = plate.edges(cq.selectors.BoxSelector((-40, -20, 0.6), (40, 20, 70))).fillet(2.0)

# ---------------- screw holes + countersinks ----------------
for x, z in ((-20.0, 16.0), (20.0, 16.0), (-20.0, 48.0), (20.0, 48.0)):
    bore = cq.Solid.makeCylinder(2.75, 30.0, cq.Vector(x, -15.0, z), cq.Vector(0, 1, 0))
    csnk = cq.Solid.makeCone(2.75, 5.5, 2.75, cq.Vector(x, -2.25, z), cq.Vector(0, 1, 0))
    plate = plate.cut(bore).cut(csnk)

# ---------------- combine ----------------
result = plate.union(arm)