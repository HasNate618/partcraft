import cadquery as cq

# ---------------- dimensions (mm) ----------------
W, D, H = 570.0, 250.0, 105.0      # overall width / depth / height
LEG_T   = 12.0                     # side panel thickness
BACK_T  = 8.0                      # back panel thickness
TOP_T   = 12.0                     # top plate thickness

# ---------------- outer shell ----------------
body = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))
body = body.edges("|Z").fillet(8.0)          # soften the four upright corners

# ---------------- storage cavity (open to front and bottom) ----------------
cav_w = W - 2 * LEG_T                        # 546 clear width  (fits a full-size keyboard)
cav_d = D - BACK_T                           # 242 clear depth
cav_h = H - TOP_T                            # 93  clear height
cavity = (
    cq.Workplane("XY")
    .box(cav_w, cav_d, cav_h, centered=(True, True, False))
    .translate((0, -BACK_T / 2.0, 0))        # flush with the front face
    .edges("|Z")
    .fillet(5.0)
)
stand = body.cut(cavity)

# ---------------- soften the top plate rim ----------------
stand = stand.edges(">Z").fillet(3.0)

# ---------------- cable pass-through in the back panel ----------------
cable_slot = (
    cq.Workplane("XZ", origin=(0, D / 2.0, 0))
    .center(0, 70.0)
    .slot2D(90.0, 28.0)
    .extrude(30.0)
)
stand = stand.cut(cable_slot)

result = stand