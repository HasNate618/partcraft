import cadquery as cq

R      = 17.0     # arm outer radius  (26 mm bore + 2 x 4 mm wall -> 34 mm OD)
BORE_R = 13.0     # 26 mm socket bore
ARM    = 70.0     # arm length measured from the corner
DEPTH  = 25.0     # socket depth
FIL    = 5.0      # junction fillet radius

# ---------- two perpendicular arms, axes crossing at the origin ----------
body = (cq.Workplane("YZ").circle(R).extrude(ARM)
        .union(cq.Workplane("XY").circle(R).extrude(ARM)))

# ---------- 26 mm sockets, 25 mm deep, opening at the free ends ----------
body = (body
        .cut(cq.Workplane("YZ").workplane(offset=ARM).circle(BORE_R).extrude(-DEPTH))
        .cut(cq.Workplane("XY").workplane(offset=ARM).circle(BORE_R).extrude(-DEPTH)))

# ---------- 5 mm fillet at the junction ----------
# quarter-round prism running along Y, tangent to both arm end faces at the
# inner corner; clipped back by the two arm cylinders so the blend runs out
# smoothly instead of poking through the tube walls.
m = -FIL + FIL / 2.0 ** 0.5
prof = (cq.Workplane("XZ")
        .moveTo(0.0, -FIL)
        .threePointArc((m, m), (-FIL, 0.0))
        .lineTo(-FIL, 1.0)
        .lineTo(1.0, 1.0)
        .lineTo(1.0, -FIL)
        .close()
        .extrude(20.0, both=True))

L = 500.0
infA = cq.Solid.makeCylinder(R, L, cq.Vector(-L / 2, 0, 0), cq.Vector(1, 0, 0))
infB = cq.Solid.makeCylinder(R, L, cq.Vector(0, 0, -L / 2), cq.Vector(0, 0, 1))
blend = prof.intersect(cq.Workplane(obj=infA.fuse(infB)))

body = body.union(blend)

result = body