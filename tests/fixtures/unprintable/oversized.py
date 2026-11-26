import cadquery as cq

result = cq.Workplane("XY").box(260, 20, 4, centered=(True, True, False))
