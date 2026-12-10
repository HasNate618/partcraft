import cadquery as cq
result = cq.Workplane("XY").box(50, 50, 20, centered=(True, True, False))