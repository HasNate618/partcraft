import cadquery as cq

# ---------------- parameters (mm) ----------------
S        = 0.6      # cone slope dr/dz  -> ~31 deg half angle (self supporting)
R_IN_BOT = 8.5      # spout bore radius (17 mm ID)
R_OUT    = 11.0     # spout outer radius (22 mm OD) -> 2.5 mm wall at spout
Z_JOIN   = 28.0     # spout length / cone start
Z_TOP    = 105.0    # overall height
Z_FLANGE = 100.0    # where the 45 deg rim flange starts

R_OUT_FLANGE_START = R_OUT + S * (Z_FLANGE - Z_JOIN)
R_OUT_TOP          = R_OUT_FLANGE_START + (Z_TOP - Z_FLANGE)   # 45 deg taper
R_IN_TOP           = R_IN_BOT + S * (Z_TOP - Z_JOIN)

# ---------------- body: revolved shell ----------------
profile = [
    (R_OUT - 1.0, 0.0),          # spout tip, 2 mm insertion chamfer
    (R_OUT, 2.0),
    (R_OUT, Z_JOIN),             # spout outer wall
    (R_OUT_FLANGE_START, Z_FLANGE),
    (R_OUT_TOP, Z_TOP),          # rim flange, 45 deg underside
    (R_IN_TOP, Z_TOP),           # top rim face
    (R_IN_BOT, Z_JOIN),          # inner cone
    (R_IN_BOT, 0.0),             # spout bore
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---------------- debris grid just above the spout ----------------
bar_z = Z_JOIN + 2.1
bar1 = cq.Workplane("XY").box(22.0, 1.8, 2.2).translate((0, 0, bar_z))
bar2 = bar1.rotate((0, 0, 0), (0, 0, 1), 90)

result = body.union(bar1).union(bar2)