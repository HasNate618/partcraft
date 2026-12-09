import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 300.0, 70.0, 70.0      # outer length (X), width (Y), trough depth (Z)
T = 3.0                          # side/front wall + floor thickness
BP_T = 6.0                       # back (hanging) plate thickness - reinforced
BP_EXT = 30.0                    # back plate height above the rim
NOTCH_W, NOTCH_D = 21.0, 12.0    # hook notch: fits over a 20 mm rail
DRAIN_D = 5.0                    # drain hole diameter

# ---------------- outer shell ----------------
body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, False, False))                 # trough (back face at Y=0)
    .union(
        cq.Workplane("XY").box(L, BP_T, H + BP_EXT,
                               centered=(True, False, False))    # back / hanging plate
    )
)

# ---------------- inner cavity (open top) ----------------
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * T, W - BP_T - T, H, centered=(True, False, False))
    .translate((0, BP_T, T))
)
body = body.cut(cavity)

# ---------------- hook notch in the top of the back plate ----------------
notch = (
    cq.Workplane("XY")
    .box(NOTCH_W, BP_T + 4.0, NOTCH_D + 2.0, centered=(True, False, False))
    .translate((0, -2.0, H + BP_EXT - NOTCH_D))
)
body = body.cut(notch)

# ---------------- three 5 mm drain holes in the floor ----------------
floor_y = BP_T + (W - BP_T - T) / 2.0
for x in (-100.0, 0.0, 100.0):
    hole = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(x, floor_y)
        .circle(DRAIN_D / 2.0)
        .extrude(T + 2.0)
    )
    body = body.cut(hole)

result = body