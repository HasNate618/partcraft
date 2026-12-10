import cadquery as cq

# PROBE A: is the gusset cone where I think it is?
c = cq.Solid.makeCone(39.0, 45.0, 6.0, cq.Vector(0, 0, 71), cq.Vector(0, 0, 1))
result = cq.Workplane("XY").add(c)