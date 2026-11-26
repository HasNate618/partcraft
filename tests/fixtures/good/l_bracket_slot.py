import cadquery as cq

base = cq.Workplane("XY").box(50, 30, 5, centered=(True, True, False))
wall = cq.Workplane("XY").box(5, 30, 30, centered=(True, True, False)).translate((22.5, 0, 5))
part = base.union(wall)
slot = cq.Workplane("XY").center(-10, 0).slot2D(18, 5).extrude(10)
result = part.cut(slot)
