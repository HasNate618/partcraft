import cadquery as cq

# ---------------- dimensions (mm) ----------------
W, D, H = 250.0, 210.0, 112.0      # overall width / depth / height  (fits 250x210x210 bed)
SIDE_T  = 8.0                      # side wall thickness
BACK_T  = 7.0                      # back panel thickness
TOP_T   = 11.0                     # top plate thickness

# ---------------- outer shell ----------------
body = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))
body = body.edges("|Z").fillet(6.0)          # soften the four upright corners

# ---------------- storage tunnel, open to front + bottom ----------------
cav_w = W - 2 * SIDE_T                        # 234 clear width
cav_d = D - BACK_T                            # 203 clear depth
cav_h = H - TOP_T                             # 101 clear height
cavity = (
    cq.Workplane("XY")
    .box(cav_w, cav_d, cav_h, centered=(True, True, False))
    .translate((0, -BACK_T / 2.0, 0))         # flush with the front face
    .edges("|Z")
    .fillet(2.5)
)
stand = body.cut(cavity)

# ---------------- soften the top plate rim ----------------
stand = stand.edges(">Z").fillet(3.0)

# ---------------- cable pass-through in the back panel ----------------
cable_slot = (
    cq.Workplane("XZ", origin=(0, D / 2.0, 0))
    .center(0, 72.0)
    .slot2D(70.0, 24.0)
    .extrude(25.0)
)
stand = stand.cut(cable_slot)

result = stand