import cadquery as cq

base = cq.Workplane("XY").box(50, 40, 5, centered=(True, True, False))
left = cq.Workplane("XY").box(5, 40, 22, centered=(True, True, False)).translate((-22.5, 0, 5))
right = cq.Workplane("XY").box(5, 40, 22, centered=(True, True, False)).translate((22.5, 0, 5))
part = base.union(left).union(right)
slot = cq.Workplane("XY").slot2D(20, 6).extrude(10)
result = part.cut(slot)
