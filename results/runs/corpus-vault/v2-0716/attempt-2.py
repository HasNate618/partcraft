import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 210.0, 200.0, 26.0     # tray envelope (fits a 220x220 bed)
WALL = 4.5                       # outer wall thickness / pocket margin
FLOOR = 3.0                      # floor thickness
R_CORNER = 6.0                   # outer vertical corner radius
CHAM = 1.2                       # top rim chamfer

SLOT_W = [20.0, 24.0, 27.5, 31.0, 36.0]   # 8,10,12,14,17 mm combination wrenches
DIV = 4.0                                  # divider between wrench slots
BIN_DIV = 3.0                              # divider between bin compartments

POCKET_L = L - 2 * WALL
POCKET_D = H - FLOOR

# ---------------- outer shell ----------------
tray = (cq.Workplane("XY")
        .box(L, W, H, centered=False)
        .edges("|Z").fillet(R_CORNER)
        .faces(">Z").edges().chamfer(CHAM))

# ---------------- pocket cutters ----------------
cutters = []

# wrench slots: run along X, stacked along Y (widest slot at the back)
y = WALL
for w in SLOT_W:
    cutters.append(
        cq.Workplane("XY")
        .box(POCKET_L, w, POCKET_D, centered=False)
        .translate((WALL, y, FLOOR))
    )
    y += w + DIV

# parts bin: two compartments behind the wrench slots
by0, by1 = y, W - WALL
bx0, bx1 = WALL, L - WALL
mid = 0.5 * (bx0 + bx1)
for x0, x1 in ((bx0, mid - BIN_DIV / 2), (mid + BIN_DIV / 2, bx1)):
    cutters.append(
        cq.Workplane("XY")
        .box(x1 - x0, by1 - by0, POCKET_D, centered=False)
        .translate((x0, by0, FLOOR))
    )

for c in cutters:
    tray = tray.cut(c)

result = tray