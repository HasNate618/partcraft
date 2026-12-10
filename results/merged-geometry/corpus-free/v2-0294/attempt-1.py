import cadquery as cq

# ---------- parameters -------------------------------------------------
L, W, H = 210.0, 130.0, 60.0      # overall envelope (mm)
WALL, FLOOR = 2.0, 2.0            # wall / floor thickness
PART = 2.0                        # partition thickness
R_OUT = 5.0                       # outer corner radius
DRAIN_D = 4.0                     # one drain hole per cell
COLS, ROWS = 3, 2                 # six cells

inner_L = L - 2 * WALL            # 206
inner_W = W - 2 * WALL            # 126
cell_x = (inner_L - (COLS - 1) * PART) / COLS   # ~67.3
cell_y = (inner_W - (ROWS - 1) * PART) / ROWS   # 62.0

# ---------- cup shell --------------------------------------------------
shell = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
shell = shell.edges("|Z").fillet(R_OUT)

cavity = (cq.Workplane("XY")
          .box(inner_L, inner_W, H, centered=(True, True, False))
          .translate((0, 0, FLOOR)))
cavity = cavity.edges("|Z").fillet(R_OUT - WALL)
tray = shell.cut(cavity)

# ---------- partition grid (fused, slightly embedded into the walls) ---
part_h = H - FLOOR
x0, y0 = -inner_L / 2, -inner_W / 2

for i in range(COLS - 1):                      # partitions running along Y
    xc = x0 + (i + 1) * cell_x + i * PART + PART / 2
    bar = (cq.Workplane("XY")
           .box(PART, inner_W + 2, part_h, centered=(True, True, False))
           .translate((xc, 0, FLOOR)))
    tray = tray.union(bar)

for j in range(ROWS - 1):                      # partitions running along X
    yc = y0 + (j + 1) * cell_y + j * PART + PART / 2
    bar = (cq.Workplane("XY")
           .box(inner_L + 2, PART, part_h, centered=(True, True, False))
           .translate((0, yc, FLOOR)))
    tray = tray.union(bar)

# ---------- one 4 mm drain hole per cell ------------------------------
pts = []
for i in range(COLS):
    for j in range(ROWS):
        pts.append((x0 + i * (cell_x + PART) + cell_x / 2,
                    y0 + j * (cell_y + PART) + cell_y / 2))

drains = (cq.Workplane("XY", origin=(0, 0, -1.0))
          .pushPoints(pts)
          .circle(DRAIN_D / 2)
          .extrude(FLOOR + 2.0))
tray = tray.cut(drains)

result = tray