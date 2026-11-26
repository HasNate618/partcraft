import cadquery as cq

base = cq.Workplane("XY").box(55, 35, 4, centered=(True, True, False))
left = cq.Workplane("XY").box(4, 35, 25, centered=(True, True, False)).translate((-25.5, 0, 4))
right = cq.Workplane("XY").box(4, 35, 25, centered=(True, True, False)).translate((25.5, 0, 4))
result = base.union(left).union(right).faces(">Z").workplane().hole(6)
