import cadquery as cq

PLATE_L = 160.0
PLATE_W = 78.0
PLATE_T = 8.0
POST_X = 40.0
R_POST = 8.5
R_FLARE = 11.0
R_CAP = 13.5

# ---------------- base plate ----------------
plate = cq.Workplane("XY").box(PLATE_L, PLATE_W, PLATE_T, centered=(True, True, False))
plate = plate.edges("|Z").fillet(12.0)
plate = plate.faces(">Z").edges().fillet(2.0)
plate = plate.faces("<Z").edges().chamfer(1.0)

# ---------------- cord end keyhole grips ----------------
for sx in (-1, 1):
    plate = plate.cut(
        cq.Workplane("XY").workplane(offset=-1.0).center(sx * 64.0, 0.0)
        .circle(6.0).extrude(PLATE_T + 2.0)
    )
    plate = plate.cut(
        cq.Workplane("XY").workplane(offset=-1.0).center(sx * 75.5, 0.0)
        .rect(11.0, 7.0).extrude(PLATE_T + 2.0)
    )

# ---------------- mounting holes (M4, counterbored from top) ----------------
for sx in (-1, 1):
    for sy in (-1, 1):
        plate = plate.cut(
            cq.Workplane("XY").workplane(offset=-1.0).center(sx * 64.0, sy * 27.0)
            .circle(2.25).extrude(PLATE_T + 2.0)
        )
        plate = plate.cut(
            cq.Workplane("XY").workplane(offset=PLATE_T - 4.2).center(sx * 64.0, sy * 27.0)
            .circle(3.75).extrude(6.0)
        )

# ---------------- mushroom winding posts ----------------
post = (
    cq.Workplane("XZ")
    .moveTo(0.0, PLATE_T)
    .lineTo(R_FLARE, PLATE_T)
    .lineTo(R_POST, PLATE_T + 6.0)
    .lineTo(R_POST, 48.0)
    .lineTo(R_CAP, 56.0)
    .lineTo(R_CAP, 58.0)
    .lineTo(R_CAP - 2.5, 60.5)
    .lineTo(0.0, 60.5)
    .close()
    .revolve(360.0, (0, 0, 0), (0, 1, 0))
)

p1 = post.val().translate(cq.Vector(POST_X, 0, 0))
p2 = post.val().translate(cq.Vector(-POST_X, 0, 0))

result = plate.union(p1).union(p2)