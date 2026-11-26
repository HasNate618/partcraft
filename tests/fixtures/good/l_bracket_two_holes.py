import cadquery as cq

base = cq.Workplane("XY").box(45, 30, 4, centered=(True, True, False))
wall = cq.Workplane("XY").box(4, 30, 25, centered=(True, True, False)).translate((20.5, 0, 4))
result = base.union(wall).faces(">Z").workplane().pushPoints([(-12, 0), (0, 0)]).hole(4)
