import cadquery as cq

result = (
    cq.Workplane("XY")
    .box(50, 30, 4, centered=(True, True, False))
    .faces(">Z")
    .workplane()
    .pushPoints([(-12, 0), (12, 0)])
    .hole(4)
)
