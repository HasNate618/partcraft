import cadquery as cq

base = cq.Workplane("XY").box(60, 35, 5, centered=(True, True, False))
wall = cq.Workplane("XY").box(5, 35, 35, centered=(True, True, False)).translate((-27.5, 0, 5))
result = base.union(wall).faces(">Z").workplane().pushPoints([(15, 0)]).hole(6)
