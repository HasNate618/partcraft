import cadquery as cq

# ---- parameters -------------------------------------------------------------
L       = 240.0    # length along the wall (X)
W       = 80.0     # width, how far it stands off the wall (Y)
H       = 90.0     # overall depth / height (Z)
T       = 3.0      # side & front wall thickness
BASE_T  = 4.0      # base thickness
BACK_T  = 8.0      # back wall (= flange) thickness, must swallow the counterbore
FLANGE_H= 20.0     # height of the flat back flange above the rim
RIM_Z   = H - FLANGE_H        # 70 mm : soil rim, flange sits above it
F_BOT   = 60.0     # front face Y at the base
F_TOP   = W        # front face Y at the rim -> front leans outward 20 mm

# ---- outer body (profile in YZ, extruded along X) ---------------------------
outer = (cq.Workplane("YZ")
         .polyline([(0, 0), (F_BOT, 0), (F_TOP, RIM_Z),
                    (BACK_T, RIM_Z), (BACK_T, H), (0, H)])
         .close()
         .extrude(L))

# ---- inner cavity: 3 mm walls (horizontal offset), 4 mm base, open top ------
cavity = (cq.Workplane("YZ")
          .polyline([(BACK_T, BASE_T), (F_BOT - T, BASE_T),
                     (F_TOP - T, RIM_Z), (BACK_T, RIM_Z)])
          .close()
          .extrude(L - 2 * T)
          .translate((T, 0, 0)))

body = outer.cut(cavity)

# ---- soften all vertical corners (exterior + interior), r = 4 ---------------
body = body.edges("|Z").fillet(3.0)

# ---- two counterbored wall-mounting holes, 180 mm apart ---------------------
for x in (L / 2 - 90, L / 2 + 90):
    # counterbore: 10 dia x 5 deep, cut forward from the flange front face
    body = body.cut(cq.Workplane("XZ", origin=(x, BACK_T, H - FLANGE_H / 2))
                    .circle(5.0).extrude(5.0))
    # through hole: 5 mm dia
    body = body.cut(cq.Workplane("XZ", origin=(x, BACK_T, H - FLANGE_H / 2))
                    .circle(2.5).extrude(BACK_T + 2.0))

# ---- drainage holes in the base --------------------------------------------
for x in (60.0, 120.0, 180.0):
    body = body.cut(cq.Workplane("XY", origin=(x, 35.0, -1.0))
                    .circle(3.0).extrude(BASE_T + 2.0))

result = body