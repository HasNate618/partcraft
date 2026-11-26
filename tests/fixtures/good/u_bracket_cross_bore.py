import cadquery as cq

base = cq.Workplane("XY").box(44, 30, 4, centered=(True, True, False))
left = cq.Workplane("XY").box(4, 30, 35, centered=(True, True, False)).translate((-20, 0, 4))
right = cq.Workplane("XY").box(4, 30, 35, centered=(True, True, False)).translate((20, 0, 4))
part = base.union(left).union(right)
bores = cq.Workplane("YZ").circle(2).extrude(50, both=True).translate((0, 0, 22))
result = part.cut(bores)
