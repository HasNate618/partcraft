import cadquery as cq

L = 100.0
W_BACK = 45.0
W_NOSE = 8.0
H_BACK = 30.0
H_NOSE = 3.0
RECESS_W = 20.0
RECESS_X0 = 6.0
RECESS_X1 = 52.0
RECESS_D = 2.5
HOLE_D = 6.0
HOLE_X = 12.0
HOLE_Z = 19.0

# --- 1. Tapered plan prism: 45 mm wide at the back, 8 mm at the nose ---
body = (
    cq.Workplane("XY")
    .polyline([(-W_BACK / 2, 0), (W_BACK / 2, 0), (W_NOSE / 2, L), (-W_NOSE / 2, L)])
    .close()
    .extrude(H_BACK)
)

# --- 2. Cut the top ramp: 30 mm at back down to a 3 mm lip at the nose ---
dz = H_BACK - H_NOSE
ramp = cq.Plane(
    origin=cq.Vector(L / 2, 0, (H_BACK + H_NOSE) / 2),
    xDir=cq.Vector(L, 0, -dz),
    normal=cq.Vector(dz, 0, L),
)
body = body.cut(cq.Workplane(ramp).box(400, 400, 200, centered=(True, True, False)))

# --- 3. Rubber-grip recess in the underside: 20 mm wide, 2.5 mm deep ---
recess = (
    cq.Workplane("XY")
    .rect(RECESS_X1 - RECESS_X0, RECESS_W)
    .extrude(RECESS_D + 0.1)
    .translate(((RECESS_X0 + RECESS_X1) / 2, 0, -0.1))
)
recess = recess.edges("|Z").fillet(3.0)
body = body.cut(recess)

# --- 4. 6 mm lanyard hole through the tall back end ---
hole = cq.Workplane(
    obj=cq.Solid.makeCylinder(
        HOLE_D / 2, 80.0, cq.Vector(HOLE_X, -40, HOLE_Z), cq.Vector(0, 1, 0)
    )
)
body = body.cut(hole)

result = body