import cadquery as cq

L = 100.0        # length, back -> nose
W_BACK = 45.0    # width at the wide back end
W_NOSE = 8.0     # width at the nose
H_BACK = 30.0    # height at the back
H_NOSE = 3.0     # lip height at the nose

RECESS_W = 20.0  # rubber-grip recess width
RECESS_X0 = 6.0
RECESS_X1 = 52.0
RECESS_D = 2.5

HOLE_D = 6.0     # lanyard hole
HOLE_X = 12.0
HOLE_Z = 19.0

# 1) plan-view taper: trapezoid 45 mm at back -> 8 mm at nose
plan = (
    cq.Workplane("XY")
    .polyline([(-W_BACK / 2, 0), (W_BACK / 2, 0), (W_NOSE / 2, L), (-W_NOSE / 2, L)])
    .close()
    .extrude(H_BACK)
)

# 2) side-profile wedge: 30 mm at back -> 3 mm lip at nose (15 deg ramp)
prof = (
    cq.Workplane("XY")
    .polyline([(0, 0), (L, 0), (L, H_NOSE), (0, H_BACK)])
    .close()
    .extrude(60.0)
    .rotate((0, 0, 0), (1, 0, 0), 90)
    .translate((0, 30, 0))
)

body = plan.intersect(prof)

# 3) rubber-grip recess in the underside: 20 mm wide, 2.5 mm deep
recess = (
    cq.Workplane("XY")
    .rect(RECESS_X1 - RECESS_X0, RECESS_W)
    .extrude(RECESS_D + 0.1)
    .translate(((RECESS_X0 + RECESS_X1) / 2, 0, -0.1))
)
recess = recess.edges("|Z").fillet(3.0)
body = body.cut(recess)

# 4) 6 mm lanyard hole through the tall back end
hole = cq.Workplane(
    obj=cq.Solid.makeCylinder(
        HOLE_D / 2, 80.0, cq.Vector(HOLE_X, -40, HOLE_Z), cq.Vector(0, 1, 0)
    )
)
body = body.cut(hole)

result = body