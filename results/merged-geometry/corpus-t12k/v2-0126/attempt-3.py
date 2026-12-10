import cadquery as cq

# ---------- dimensions (mm)
FLANGE_D    = 92.0      # outer diameter of both flanges
FLANGE_T    = 4.0       # flange thickness
CORE_D      = 50.0      # winding core diameter
CORE_H      = 30.0      # free winding length between flanges (fits 25 mm webbing)
BORE_D      = 18.0      # centre bore (finger / peg)
CH          = 1.0       # rim chamfer

Z_MID   = FLANGE_T              # 4
Z_TOP   = FLANGE_T + CORE_H     # 32
H_TOTAL = Z_TOP + FLANGE_T      # 36

# ---------- spool body: revolved profile with built-in rim chamfers
prof = (
    cq.Workplane("XZ")
    .moveTo(BORE_D / 2, 0)
    .lineTo(FLANGE_D / 2 - CH, 0)
    .lineTo(FLANGE_D / 2, CH)
    .lineTo(FLANGE_D / 2, FLANGE_T - CH)
    .lineTo(FLANGE_D / 2 - CH, FLANGE_T)
    .lineTo(CORE_D / 2, FLANGE_T)
    .lineTo(CORE_D / 2, Z_TOP)
    .lineTo(FLANGE_D / 2 - CH, Z_TOP)
    .lineTo(FLANGE_D / 2, Z_TOP + CH)
    .lineTo(FLANGE_D / 2, H_TOTAL - CH)
    .lineTo(FLANGE_D / 2 - CH, H_TOTAL)
    .lineTo(BORE_D / 2, H_TOTAL)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)
body = prof

# ---------- tuck slot: open radial notch in the top flange (+X side)
#  a folded strap end / the snap clip is jammed in here to stop the coil unrolling
tuck = (
    cq.Workplane("XY")
    .box(28, 10, FLANGE_T + 2, centered=(True, True, True))
    .translate((34, 0, Z_TOP + FLANGE_T / 2))
)
body = body.cut(tuck)

# ---------- enclosed window through both flanges (-X side) = belt / carabiner loop
WIN_R   = 34.0          # radial centre of the window
WIN_W   = 8.0           # radial width
WIN_L   = 26.0          # tangential length
cap_r   = WIN_W / 2
half    = (WIN_L - WIN_W) / 2

win = (
    cq.Workplane("XY").workplane(offset=-1)
    .center(-WIN_R, half).circle(cap_r).extrude(H_TOTAL + 2)
    .union(cq.Workplane("XY").workplane(offset=-1)
           .center(-WIN_R, -half).circle(cap_r).extrude(H_TOTAL + 2))
    .union(cq.Workplane("XY").workplane(offset=-1)
           .center(-WIN_R, 0)
           .box(WIN_W, WIN_L - WIN_W, H_TOTAL + 2, centered=(True, True, False)))
)
body = body.cut(win)

result = body