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

# ---------------- column (tapered, flared into the head) ----------------
column = (
    cq.Workplane("XY")
    .workplane(offset=4).slot2D(56, 40)
    .workplane(offset=8).slot2D(54, 38)
    .workplane(offset=138).slot2D(32, 22)
    .workplane(offset=40).slot2D(52, 24)
    .workplane(offset=24).slot2D(68, 25)
    .loft()
    .faces("<Z").edges().fillet(12)
)

# ---------------- head cradle (rounded bar) ----------------
head = (
    cq.Workplane("XY")
    .workplane(offset=208).slot2D(70, 26).extrude(18)
    .faces(">Z").edges().fillet(7)
)

result = base.union(column).union(head)