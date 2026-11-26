import cadquery as cq

result = (
    cq.Workplane("XY")
    .box(80, 50, 4, centered=(True, True, False))
    .faces(">Z")
    .workplane()
    .pushPoints([(-30, -18), (-30, 18), (30, -18), (30, 18)])
    .hole(5)
)
