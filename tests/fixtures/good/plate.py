import cadquery as cq

result = cq.Workplane("XY").box(40, 25, 4, centered=(True, True, False))
