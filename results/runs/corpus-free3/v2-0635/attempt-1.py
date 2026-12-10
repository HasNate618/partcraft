import cadquery as cq

# ---- parameters (mm) -------------------------------------------------
L, W, H = 240.0, 90.0, 30.0     # outer length, width, height
BASE    = 3.0                   # base thickness
WALL    = 2.5                   # perimeter wall / divider thickness
LIP_H   = 12.0                  # front lip height
SLOT_W  = 22.0                  # slot width (along the length)
SLOT_D  = 15.0                  # slot depth
N       = 6                     # number of slots
DIV_H   = BASE + SLOT_D         # 18.0 divider top height

# ---- outer block -----------------------------------------------------
body = cq.Workplane("XY").box(L, W, H, centered=False)

# ---- hollow it, leaving a 3 mm base --------------------------------- 
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * WALL, W - 2 * WALL, H - BASE, centered=False)
    .translate((WALL, WALL, BASE))
)
tray = body.cut(cavity)

# ---- lower the front wall to a 12 mm lip -----------------------------
lip_cut = (
    cq.Workplane("XY")
    .box(L + 2.0, WALL + 0.5, H - LIP_H + 1.0, centered=False)
    .translate((-1.0, -0.5, LIP_H))
)
tray = tray.cut(lip_cut)

# ---- six pen slots + a partition in front of the ruler bay -----------
for i in range(N):
    x = WALL + (i + 1) * SLOT_W + i * WALL
    divider = (
        cq.Workplane("XY")
        .box(WALL, W - 2 * WALL, DIV_H - BASE, centered=False)
        .translate((x, WALL, BASE))
    )
    tray = tray.union(divider)

result = tray.clean()