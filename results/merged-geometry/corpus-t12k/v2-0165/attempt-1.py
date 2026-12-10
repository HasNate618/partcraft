import cadquery as cq

# ---------------- parameters (mm) ----------------
W, T, H = 30.0, 3.0, 120.0     # width, sheet thickness, flat back section height
GAP, R_IN = 35.0, 6.0          # clear door gap, inner bend radius
R_OUT = R_IN + T
Z_T = 5.0                      # top of the flat back section
Z_B = Z_T - H                  # -115 (bottom of back plate)
D = 0.70710678

# ---------------- back plate + U-bend over the door ----------------
prof = (
    cq.Workplane("XZ")
    .moveTo(-T, Z_B)
    .lineTo(-T, Z_T)
    .threePointArc((R_IN - R_OUT * D, Z_T + R_OUT * D), (R_IN, Z_T + R_OUT))
    .lineTo(GAP - R_IN, Z_T + R_OUT)
    .threePointArc((GAP - R_IN + R_OUT * D, Z_T + R_OUT * D), (GAP + T, Z_T))
    .lineTo(GAP + T, -25.0)
    .lineTo(GAP + T + 4.0, -40.0)
    .lineTo(GAP + 4.0, -40.0)
    .lineTo(GAP, -25.0)
    .lineTo(GAP, Z_T)
    .threePointArc((GAP - R_IN + R_IN * D, Z_T + R_IN * D), (GAP - R_IN, Z_T + R_IN))
    .lineTo(R_IN, Z_T + R_IN)
    .threePointArc((R_IN - R_IN * D, Z_T + R_IN * D), (0, Z_T))
    .lineTo(0, Z_B)
    .close()
    .extrude(W / 2, both=True)
)

# ---------------- 8 mm round towel hook at the bottom ----------------
RA = 4.0          # arm radius
Z_A = -110.0      # arm axis height (arm top at -106)
XB = -33.0        # lip axis, 30 mm forward of the plate face (-3)

arm = cq.Solid.makeCylinder(RA, 27.0, pnt=cq.Vector(-1, 0, Z_A), dir=cq.Vector(-1, 0, 0))
torus = cq.Solid.makeTorus(6.0, RA, pnt=cq.Vector(-27, 0, Z_A + 6.0), dir=cq.Vector(0, 1, 0))
clip = cq.Solid.makeBox(20, 20, 20, pnt=cq.Vector(-47, -10, Z_A + 6.0 - 20))
bend = torus.intersect(clip)
lip = cq.Solid.makeCylinder(RA, 7.0, pnt=cq.Vector(XB, 0, Z_A + 5.0), dir=cq.Vector(0, 0, 1))
tip = cq.Solid.makeSphere(RA, pnt=cq.Vector(XB, 0, Z_A + 12.0))
hook = arm.fuse(bend, lip, tip)

result = prof.union(cq.Workplane("XY").add(hook)).clean()