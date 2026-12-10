import cadquery as cq

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .rect(132, 92)
    .extrude(12)
    .edges("|Z").fillet(20)
    .faces(">Z").edges().fillet(4)
    .faces("<Z").edges().fillet(2)
)

# ---------------- column + head cradle ----------------
column = (
    cq.Workplane("XY")
    .workplane(offset=4).slot2D(56, 40)
    .workplane(offset=8).slot2D(54, 38)
    .workplane(offset=138).slot2D(32, 22)
    .workplane(offset=40).slot2D(52, 24)
    .workplane(offset=26).slot2D(68, 26)
    .workplane(offset=8).slot2D(70, 26)
    .loft()
    .faces("<Z").edges().fillet(12)
    .faces(">Z").edges().fillet(8)
)

result = base.union(column)