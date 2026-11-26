import cadquery as cq

base = cq.Workplane("XY").box(40, 25, 4, centered=(True, True, False))
wall = cq.Workplane("XY").box(4, 25, 30, centered=(True, True, False)).translate((18, 0, 4))
result = base.union(wall)
