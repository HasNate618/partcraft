import cadquery as cq

result = cq.Workplane("XY").box(45, 35, 18, centered=(True, True, False))
