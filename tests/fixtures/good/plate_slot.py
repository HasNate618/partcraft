import cadquery as cq

result = (
    cq.Workplane("XY")
    .box(70, 25, 3, centered=(True, True, False))
    .faces(">Z")
    .workplane()
    .slot2D(24, 6)
    .cutThruAll()
)
