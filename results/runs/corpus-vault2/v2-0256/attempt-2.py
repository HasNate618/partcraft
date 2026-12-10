import cadquery as cq

# ---- parameters -------------------------------------------------
L, W, H = 400.0, 280.0, 50.0     # outer length (X), width (Y), height (Z)
WALL   = 2.0                     # side wall thickness
FLOOR  = 3.0                     # floor thickness
R_OUT  = 6.0                     # outer corner radius (vertical edges)
DIV_T  = 2.0                     # divider thickness
N      = 5                       # number of lengthwise compartments

IN_L   = L - 2 * WALL            # 396  interior length
IN_W   = W - 2 * WALL            # 276  interior width
R_IN   = R_OUT - WALL            # 4    inner radius -> uniform 2 mm wall at corners
COMP_W = (IN_W - (N - 1) * DIV_T) / N   # 53.6 so five bays + four dividers fill 276

# ---- outer body: rounded-corner block ---------------------------
body = (cq.Workplane("XY")
        .box(L, W, H, centered=(True, True, False))
        .edges("|Z").fillet(R_OUT))

# ---- open-top pocket (3 mm floor, 2 mm walls, open top) ---------
pocket = (cq.Workplane("XY")
          .box(IN_L, IN_W, H + 10, centered=(True, True, False))
          .translate((0, 0, FLOOR))
          .edges("|Z").fillet(R_IN))

tray = body.cut(pocket)

# ---- four lengthwise dividers, flush with the rim ---------------
DIV_L = IN_L + 3.0                      # overlap 1.5 mm into each end wall
y0 = -IN_W / 2.0
for i in range(1, N):
    yc = y0 + i * COMP_W + (i - 0.5) * DIV_T
    divider = (cq.Workplane("XY")
               .box(DIV_L, DIV_T, H - FLOOR, centered=(True, True, False))
               .translate((0, yc, FLOOR)))
    tray = tray.union(divider)

result = tray