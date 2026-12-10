import cadquery as cq

# ---------- parameters (mm) ----------
L, W, H = 300.0, 200.0, 40.0   # overall tray
WALL = 2.0                     # side walls / divider thickness
BASE = 3.0                     # flat floor thickness
DIV = 2.0                      # divider thickness
R_OUT = 10.0                   # outer vertical corner radius
R_IN = R_OUT - WALL            # inner (pocket) corner radius -> uniform 2 mm wall
COLS, ROWS = 3, 2              # 2 rows x 3 columns
SPOUT_W = 6.0                  # pour spout notch size at the corner
SPOUT_D = 10.0                 # pour spout notch depth from the rim
R_FLOOR = 2.0                  # compartment floor fillet

# ---------- outer body ----------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# ---------- compartment grid ----------
ix0, ix1 = -(L / 2 - WALL), (L / 2 - WALL)   # inner wall positions
iy0, iy1 = -(W / 2 - WALL), (W / 2 - WALL)
cw = (ix1 - ix0 - DIV * (COLS - 1)) / COLS   # compartment size X
ch = (iy1 - iy0 - DIV * (ROWS - 1)) / ROWS   # compartment size Y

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
        # corner pockets: round the vertical edge that faces the tray corner
        if i == 0 or i == 2:
            if j == 0 or j == 1:
                xs = "<X" if i == 0 else ">X"
                ys = "<Y" if j == 0 else ">Y"
                b = b.edges("|Z and {} and {}".format(xs, ys)).fillet(R_IN)
        # rounded floor-to-wall transition
        b = b.faces("<Z").edges().fillet(R_FLOOR)
        pockets.append(b)

# ---------- carve compartments (leaves 2 mm walls + 2 mm dividers) ----------
tray = outer
for p in pockets:
    tray = tray.cut(p)

# ---------- 6 mm pour spout notch, one corner (+X/+Y) ----------
notch = (
    cq.Workplane("XY")
    .box(SPOUT_W + 6.0, SPOUT_W + 6.0, SPOUT_D + 2.0, centered=(False, False, False))
    .translate((L / 2 - SPOUT_W, W / 2 - SPOUT_W, H - SPOUT_D))
)
tray = tray.cut(notch)

# ---------- light rim round-over (comfortable edge, keeps dividers 2 mm) ----------
try:
    tray = tray.faces(">Z").edges().fillet(0.8)
except Exception:
    tray = tray.cut(notch)

result = tray