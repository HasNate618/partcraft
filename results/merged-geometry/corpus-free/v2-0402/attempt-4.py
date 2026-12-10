import cadquery as cq

column = (
    cq.Workplane("XY")
    .workplane(offset=4).slot2D(56, 40)
    .workplane(offset=8).slot2D(54, 38)
    .workplane(offset=138).slot2D(32, 22)
    .workplane(offset=40).slot2D(52, 24)
    .workplane(offset=24).slot2D(68, 25)
    .loft()
)

result = column