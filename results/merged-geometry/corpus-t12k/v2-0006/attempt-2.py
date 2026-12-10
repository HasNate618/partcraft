import cadquery as cq

L = 100.0
W_BACK = 45.0
W_NOSE = 8.0
H_BACK = 30.0
H_NOSE = 3.0

body = (
    cq.Workplane("XY")
    .polyline([(-W_BACK / 2, 0), (W_BACK / 2, 0), (W_NOSE / 2, L), (-W_NOSE / 2, L)])
    .close()
    .extrude(H_BACK)
)

dz = H_BACK - H_NOSE
ramp = cq.Plane(
    origin=cq.Vector(L / 2, 0, (H_BACK + H_NOSE) / 2),
    xDir=cq.Vector(L, 0, -dz),
    normal=cq.Vector(dz, 0, L),
)
body = body.cut(cq.Workplane(ramp).box(400, 400, 200, centered=(True, True, False)))

result = body