import cadquery as cq

p = cq.Workplane("XZ").moveTo(5, -8).lineTo(20, -8).lineTo(20, 8).lineTo(5, 8).close()
s = p.revolve(360, (0, 0, 0), (0, 1, 0))
print("solids:", s.solids().size(), "volume:", s.val().Volume(), "type:", s.val().ShapeType())
result = s