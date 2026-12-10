import cadquery as cq
result = cq.Workplane("XY").box(20, 20, 20).translate((0, 0, 10))