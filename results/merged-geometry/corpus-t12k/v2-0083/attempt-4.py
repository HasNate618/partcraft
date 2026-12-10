import cadquery as cq
result = cq.Workplane("XY").box(40, 40, 10, centered=(True, True, False))