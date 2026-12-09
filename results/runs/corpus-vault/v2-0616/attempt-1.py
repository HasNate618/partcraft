import cadquery as cq

# ---------------- parameters (mm) ----------------
WALL = 3.0                                  # wall / divider thickness
FLOOR_T = 3.0                               # base thickness
POCKET_X, POCKET_Y, POCKET_H = 95.0, 45.0, 27.0   # compartment (fits 90 mm crayon lying flat)
COLS, ROWS = 2, 3
OUTER_X = COLS * POCKET_X + (COLS + 1) * WALL
OUTER_Y = ROWS * POCKET_Y + (ROWS + 1) * WALL
OUTER_Z = FLOOR_T + POCKET_H
R_OUT, R_POCKET, R_FLOOR = 6.0, 4.0, 2.0
DRAIN_D = 6.0

def pocket_center(i, j):
    x = -OUTER_X / 2 + WALL + POCKET_X / 2 + i * (POCKET_X + WALL)
    y = -OUTER_Y / 2 + WALL + POCKET_Y / 2 + j * (POCKET_Y + WALL)
    return x, y

# ---------------- outer shell ----------------
tray = (cq.Workplane("XY")
        .box(OUTER_X, OUTER_Y, OUTER_Z, centered=(True, True, False))
        .edges("|Z").fillet(R_OUT)          # rounded outer corners
        .faces("<Z").edges().chamfer(1.0))  # small chamfer on the bed side

# ---------------- compartments ----------------
for i in range(COLS):
    for j in range(ROWS):
        cx, cy = pocket_center(i, j)
        cutter = (cq.Workplane("XY")
                  .workplane(offset=FLOOR_T)
                  .box(POCKET_X, POCKET_Y, POCKET_H, centered=(True, True, False))
                  .edges("|Z").fillet(R_POCKET)
                  .faces("<Z").edges().fillet(R_FLOOR)
                  .translate((cx, cy, 0)))
        tray = tray.cut(cutter)

# ---------------- drain / crumb holes in each pocket floor ----------------
for i in range(COLS):
    for j in range(ROWS):
        cx, cy = pocket_center(i, j)
        hole = (cq.Workplane("XY").workplane(offset=-1.0)
                .center(cx, cy)
                .circle(DRAIN_D / 2)
                .extrude(FLOOR_T + 2.0))
        tray = tray.cut(hole)

result = tray