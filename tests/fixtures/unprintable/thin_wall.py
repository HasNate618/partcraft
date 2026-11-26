import cadquery as cq

result = cq.Workplane("XY").box(0.4, 20, 20, centered=(True, True, False))
