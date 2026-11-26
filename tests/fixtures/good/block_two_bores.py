import cadquery as cq

result = (
    cq.Workplane("XY")
    .box(55, 40, 14, centered=(True, True, False))
    .faces(">Z")
    .workplane()
    .pushPoints([(-15, 0), (15, 0)])
    .hole(6)
)
