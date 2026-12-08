import cadquery as cq
panel = cq.Workplane("XY").box(18, 14, 1.5, centered=(True, True, False))
lip = (cq.Workplane("XY", origin=(0, 0, 1.5))
       .rect(15.6, 11.6).rect(14.0, 10.0).extrude(1.2))
result = panel.union(lip)