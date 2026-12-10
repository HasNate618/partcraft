import cadquery as cq

BASE_W, BASE_D, BASE_T = 200.0, 170.0, 12.0
BASE_R = 24.0

base = (
    cq.Workplane("XY")
    .rect(BASE_W, BASE_D)
    .extrude(BASE_T)
    .edges("|Z").fillet(BASE_R)
    .edges(">Z").fillet(4.0)
    .edges("<Z").fillet(2.0)
)

for sx in (-1, 1):
    for sy in (-1, 1):
        base = base.cut(
            cq.Workplane("XY", origin=(sx * 70.0, sy * 58.0, 0.0))
            .circle(9.0).extrude(2.0)
        )

post = (
    cq.Workplane("XY")
    .workplane(offset=4.0).center(0.0, 0.0).ellipse(34.0, 27.0)
    .workplane(offset=41.0).center(0.0, -2.5).ellipse(26.0, 19.0)
    .workplane(offset=268.0 - 45.0).center(0.0, -16.0).ellipse(20.0, 15.0)
    .loft()
)

result = base