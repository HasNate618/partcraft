import cadquery as cq

# ---------------- nominal envelope ----------------
L       = 100.0    # back (x=0) -> nose (x=100)
W_BACK  = 45.0     # base width at the back
W_NOSE  = 8.0      # width at the nose
H_BACK  = 30.0     # height at the back
H_NOSE  = 4.0      # height at the nose (thin leading lip)

# ---------------- wedge body ----------------
# side profile (x, z) extruded across the width ...
side = (
    cq.Workplane("XY")
      .polyline([(0.0, 0.0), (L, 0.0), (L, H_NOSE), (0.0, H_BACK)])
      .close()
      .extrude(W_BACK / 2.0, both=True)      # slab across Y
      .rotate((0, 0, 0), (1, 0, 0), 90)      # stand it up: profile height -> +Z
)

# ... intersected with the tapered plan outline
plan = (
    cq.Workplane("XY")
      .polyline([(0.0, -W_BACK / 2.0),
                 (0.0,  W_BACK / 2.0),
                 (L,    W_NOSE / 2.0),
                 (L,   -W_NOSE / 2.0)])
      .close()
      .extrude(H_BACK)
)

body = side.intersect(plan)

# ---------------- rubber grip recess underneath ----------------
# 20 mm wide pocket, 2 mm deep, 45 mm long overall, rounded ends
recess = (
    cq.Workplane("XY", origin=(27.5, 0.0, -0.5))
      .slot2D(45.0, 20.0)          # overall length 45, width 20
      .extrude(2.5)                # cuts 2.0 mm deep from the underside
)
body = body.cut(recess)

# ---------------- 6 mm lanyard hole through the width ----------------
hole = (
    cq.Workplane("XY")
      .circle(3.0)
      .extrude(40.0, both=True)
      .rotate((0, 0, 0), (1, 0, 0), 90)      # axis now along Y
      .translate((12.0, 0.0, 18.0))
)
body = body.cut(hole)

# ---------------- lead-in chamfer on the nose lip ----------------
body = body.faces(">X").edges("<Z").chamfer(1.5)

result = body