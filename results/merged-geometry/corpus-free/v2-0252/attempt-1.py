import cadquery as cq

# ---- Parameters (mm) -------------------------------------------------
R_TOP       = 45.0      # 90 mm top opening (outer)
R_SPOUT     = 6.0       # 12 mm spout (outer)
Z_SPOUT_TOP = 25.0      # spout length
H_TOTAL     = 95.0      # 25 spout + 70 taper
WALL        = 2.0       # wall thickness
R_BORE      = R_SPOUT - WALL      # 4.0  -> 8 mm bore in spout
R_BORE_TOP  = R_TOP - WALL        # 43.0 -> 86 mm bore at rim
CHAM        = 1.0       # chamfer at spout outlet

# ---- Outer body: spout cylinder + conical funnel ----------------------
body = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_SPOUT - CHAM, 0)
    .lineTo(R_SPOUT, CHAM)
    .lineTo(R_SPOUT, Z_SPOUT_TOP)
    .lineTo(R_TOP, H_TOTAL)
    .lineTo(0, H_TOTAL)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---- 3 mm thick handle lug on the rim (vertical ear, rounded end) -----
ear = (
    cq.Workplane("XZ")
    .moveTo(30, 86)
    .lineTo(53.5, 86)
    .threePointArc((58, 90.5), (53.5, 95))
    .lineTo(30, 95)
    .close()
    .extrude(1.5, both=True)          # total thickness = 3.0 mm
)

body = body.union(ear)

# ---- Bore, open right through -----------------------------------------
bore = (
    cq.Workplane("XZ")
    .moveTo(0, -1)
    .lineTo(R_BORE, -1)
    .lineTo(R_BORE, Z_SPOUT_TOP)
    .lineTo(R_BORE_TOP, H_TOTAL)
    .lineTo(R_BORE_TOP + 2.0, H_TOTAL + 2.0)
    .lineTo(0, H_TOTAL + 2.0)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

body = body.cut(bore)

# ---- Hanging / handle hole through the lug ----------------------------
hole = (
    cq.Workplane("XZ")
    .moveTo(50, 90.5)
    .circle(2.0)                      # 4 mm dia
    .extrude(10, both=True)
)

result = body.cut(hole)