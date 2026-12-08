import cadquery as cq
panel = cq.Workplane("XY").box(18, 14, 1.5, centered=(True, True, False))
pin = cq.Workplane("XY").add(cq.Solid.makeCylinder(1.0, 12.0, cq.Vector(-9, -6, 0.75), cq.Vector(0, 1, 0)))
result = panel.union(pin)