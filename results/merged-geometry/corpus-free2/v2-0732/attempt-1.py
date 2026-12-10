import cadquery as cq

# ---------- parameters (mm) ----------
L, W, H = 300.0, 200.0, 40.0   # overall tray
WALL = 2.0                     # side walls
BASE = 3.0                     # flat floor thickness
DIV = 2.0                      # divider thickness
R_OUT = 10.0                   # outer vertical corner radius
R_IN = R_OUT - WALL            # inner (cavity) corner radius
COLS, ROWS = 3, 2              # 2 rows x 3 columns
SPOUT_W = 6.0                  # pour spout notch width
SPOUT_D = 10.0                 # pour spout notch depth from rim
R_FLOOR = 2.0                  # compartment floor fillet

# ---------- outer body ----------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# ---------- inner cavity (void) with rounded vertical corners ----------
inner = (
    cq.Workplane("XY")
    .box(L - 2 * WALL, W - 2 * WALL, H - BASE + 2.0, centered=(True, True, False))
    .translate((0, 0, BASE))
    .edges("|Z")
    .fillet(R_IN)
)

tray = outer.cut(inner)

# ---------- compartments ----------
ix0, ix1 = -(L / 2 - WALL), (L / 2 - WALL)
iy0, iy1 = -(W / 2 - WALL), (W / 2 - WALL)
cw = (ix1 - ix0 - DIV * (COLS - 1)) / COLS
ch = (iy1 - iy0 - DIV * (ROWS - 1)) / ROWS

pockets = []
for i in range(COLS):
    cx = ix0 + cw / 2 + i * (cw + DIV)
    for j in range(ROWS):
        cy = iy0 + ch / 2 + j * (ch + DIV)
        b = (
            cq.Workplane("XY")
            .box(cw, ch, H - BASE + 2.0, centered=(True, True, False))
            .translate((cx, cy, BASE))
        )
        b = b.faces("<Z").edges().fillet(R_FLOOR)
        # clip the pocket to the rounded inner cavity so corner walls stay intact
        pockets.append(b.intersect(inner))

pockets_union = pockets[0]
for p in pockets[1:]:
    pockets_union = pockets_union.union(p)

tray = tray.cut(pockets_union)

# ---------- 6 mm pour spout notch in one corner (+X/+Y) ----------
notch = (
    cq.Workplane("XY")
    .box(SPOUT_W + 6.0, SPOUT_W + 6.0, SPOUT_D + 2.0, centered=(False, False, False))
    .translate((L / 2 - SPOUT_W, W / 2 - SPOUT_W, H - SPOUT_D))
)
tray = tray.cut(notch)

result = tray