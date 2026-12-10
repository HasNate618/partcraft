import cadquery as cq

# ---------------- back plate: 50 W x 100 H x 5 T, back face on y = 0 ----------------
plate = cq.Workplane("XY").box(50, 5, 100).translate((0, 2.5, 50))   # y: 0..5, z: 0..100
plate = plate.edges("|Y and >Z").fillet(8)                          # rounded top corners

# ---------------- cradle arm: 60 mm forward, 5 mm thick, 6 mm tip upstand ----------------
arm = (
    cq.Workplane("YZ")
    .moveTo(0, 0)                       # buried in the plate so the union is clean
    .lineTo(65, 0)                      # 60 mm projection, flat underside
    .lineTo(65, 11)                     # front face of the tip upstand
    .lineTo(60, 11)                     # upstand top, 6 mm above the arm surface
    .lineTo(60, 5)                      # back face of the upstand
    .lineTo(57.08, 5)
    .threePointArc((44, 2), (30.92, 5)) # 30 mm internal radius cradle seat (2 mm floor)
    .lineTo(9, 5)                       # flat 5 mm thick arm back to the plate
    .threePointArc((6.17, 6.17), (5, 9))# R4 fillet where arm top meets plate face
    .lineTo(0, 9)
    .close()
    .extrude(20, both=True)             # 40 mm wide arm
)

part = plate.union(arm)

# ---------------- two 5 mm mounting holes, 70 mm apart on the centre line ----------------
for z in (15, 85):
    part = part.cut(
        cq.Workplane("XY").add(
            cq.Solid.makeCylinder(2.5, 20, cq.Vector(0, -5, z), cq.Vector(0, 1, 0))
        )
    )

result = part