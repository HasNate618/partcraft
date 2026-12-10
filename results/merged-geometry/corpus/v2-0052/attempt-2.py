import cadquery as cq

# ---------------- Bag clip: 90 x 18 x 10 mm, living hinge + snap-lock tab ----------------
L, W, H = 90.0, 18.0, 10.0
ARM = 4.0                 # arm plate thickness
ZB1 = 4.0                 # bottom arm inner (jaw) face
ZT0 = 6.0                 # top arm inner (jaw) face  -> 2 mm closed gap
HC = (4.25, 5.0)          # living-hinge centre in the XZ plane
R_IN, R_OUT = 2.25, 4.25  # hinge web = 2.0 mm wall

X_BACK = HC[0]
X_BOT_F = 86.0            # bottom arm front face
X_TOP_F = 90.0            # top arm front face

# ---- arms --------------------------------------------------------------------
bottom = (cq.Workplane("XY").box(X_BOT_F - X_BACK, W, ARM, centered=(False, True, False))
          .translate((X_BACK, 0, 0)))
top = (cq.Workplane("XY").box(X_TOP_F - X_BACK, W, ARM, centered=(False, True, False))
       .translate((X_BACK, 0, ZT0)))

# ---- living hinge: 2 mm half-annulus in XZ, extruded across the full width ----
hinge = (cq.Workplane("XZ")
         .moveTo(HC[0], HC[1] - R_OUT)
         .threePointArc((HC[0] - R_OUT, HC[1]), (HC[0], HC[1] + R_OUT))
         .lineTo(HC[0], HC[1] + R_IN)
         .threePointArc((HC[0] - R_IN, HC[1]), (HC[0], HC[1] - R_IN))
         .close()
         .extrude(W / 2.0, both=True))

body = bottom.union(top).union(hinge)

# ---- gripping jaws: 3 mm teeth on the bottom jaw, relief grooves in the top jaw ----
TOOTH_H = 3.0
for (x0, x1) in [(68.0, 71.0), (74.0, 77.0), (80.0, 83.0)]:
    ridge = (cq.Workplane("XZ")
             .moveTo(x0, ZB1)
             .lineTo(x1, ZB1)
             .lineTo((x0 + x1) / 2.0, ZB1 + TOOTH_H)
             .close()
             .extrude(W / 2.0, both=True))
    body = body.union(ridge)
    groove = (cq.Workplane("XY").box(x1 - x0 + 0.4, W, 1.3, centered=(False, True, False))
              .translate((x0 - 0.2, 0, ZT0 - 0.1)))
    body = body.cut(groove)

# ---- catch rebate in the bottom arm's front-top corner ------------------------
rebate = (cq.Workplane("XY").box(X_BOT_F - 85.2, 7.4, 2.1, centered=(False, True, False))
          .translate((85.2, 0, 2.0)))
body = body.cut(rebate)

# ---- snap-lock tab: J-hook hanging from the top arm's front end ---------------
tab = (cq.Workplane("XY").box(1.0, 7.0, 5.0, centered=(False, True, False))
       .translate((89.0, 0, 1.0)))
barb = (cq.Workplane("XY").box(89.0 - 85.4, 7.0, 1.2, centered=(False, True, False))
        .translate((85.4, 0, 2.2)))
body = body.union(tab).union(barb)

result = body.clean()