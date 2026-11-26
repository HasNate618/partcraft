import cadquery as cq

# A U-bracket: 48 mm overall, 40 mm clear gap, 4 mm arm walls.
base = cq.Workplane("XY").box(48, 30, 4, centered=(True, True, False))
left = cq.Workplane("XY").box(4, 30, 30, centered=(True, True, False)).translate((-22, 0, 4))
right = cq.Workplane("XY").box(4, 30, 30, centered=(True, True, False)).translate((22, 0, 4))
result = base.union(left).union(right)
