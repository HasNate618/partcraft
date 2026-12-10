import cadquery as cq

W, D, H = 400.0, 250.0, 80.0
print("box vol", W * D * H)

b = cq.Workplane("XY").rect(W, D).extrude(H)
print("extrude vol", b.val().Volume())

c = (cq.Workplane("XY").box(92.0, D + 2.0, 76.0, centered=False).translate((6.0, -1.0, -1.0)))
print("cutbox bbox", c.val().BoundingBox().xlen, c.val().BoundingBox().ylen, c.val().BoundingBox().zlen)
print("cutbox vol", c.val().Volume())

b2 = b.cut(c)
print("after one bay cut", b2.val().Volume())

result = b2