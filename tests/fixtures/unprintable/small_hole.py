import cadquery as cq

result = cq.Workplane("XY").box(20, 20, 10).faces(">Z").workplane().hole(1)
