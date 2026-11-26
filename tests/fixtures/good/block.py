import cadquery as cq

result = cq.Workplane("XY").box(30, 20, 12, centered=(True, True, False))
