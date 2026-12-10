import cadquery as cq

L = 100.0
H_BACK = 30.0
H_NOSE = 3.0

prof = (
    cq.Workplane("XY")
    .polyline([(0, 0), (L, 0), (L, H_NOSE), (0, H_BACK)])
    .close()
    .extrude(60.0)
)
print("extruded bb:", prof.val().BoundingBox().xlen, prof.val().BoundingBox().ylen, prof.val().BoundingBox().zlen)

prof_r = prof.rotate((0, 0, 0), (1, 0, 0), 90)
bb = prof_r.val().BoundingBox()
print("rotated bb:", bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)

result = prof_r