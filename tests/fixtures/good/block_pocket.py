import cadquery as cq

result = (
    cq.Workplane("XY")
    .box(50, 35, 10, centered=(True, True, False))
    .faces(">Z")
    .workplane()
    .rect(20, 12)
    .cutBlind(-4)
)
