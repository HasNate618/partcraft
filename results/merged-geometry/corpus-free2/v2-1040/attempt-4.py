import cadquery as cq

head_r     = 12.00
head_h     = 12.00
minor_r    = 3.25
shoulder_z = 15.00
tip_z      = 34.00

head = cq.Solid.makeCylinder(head_r, head_h - 1.0, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
head_ch = cq.Solid.makeCone(head_r, head_r - 1.0, 1.0, cq.Vector(0, 0, head_h - 1.0), cq.Vector(0, 0, 1))
shoulder = cq.Solid.makeCone(6.0, minor_r, shoulder_z - head_h, cq.Vector(0, 0, head_h), cq.Vector(0, 0, 1))
shaft = cq.Solid.makeCylinder(minor_r, tip_z - 0.6 - (shoulder_z - 1.0), cq.Vector(0, 0, shoulder_z - 1.0), cq.Vector(0, 0, 1))
tip = cq.Solid.makeCone(minor_r, minor_r - 0.85, 0.6, cq.Vector(0, 0, tip_z - 0.6), cq.Vector(0, 0, 1))

body = head.fuse(head_ch, shoulder, shaft, tip).clean()

result = cq.Workplane().add(body)