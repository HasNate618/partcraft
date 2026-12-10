import cadquery as cq

D = 250.0
c = (cq.Workplane("XY")
     .box(92.0, D + 2.0, 76.0, centered=False)
     .translate((6.0, -1.0, -1.0)))

result = c