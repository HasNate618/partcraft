import cadquery as cq

result = (
    cq.Workplane("XY")
    .box(40, 30, 12, centered=(True, True, False))
    .faces(">Z")
    .workplane()
    .hole(8)
)
