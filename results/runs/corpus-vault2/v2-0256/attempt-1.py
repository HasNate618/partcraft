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
R_IN   = R_OUT - WALL            # 4    inner corner radius (uniform 2 mm wall)
COMP_W = (IN_W - (N - 1) * DIV_T) / N   # 53.6 each so the bays fill the 276 exactly

# ---- outer body: rounded rectangle extruded to full height ------
body = (cq.Workplane("XY")
        .rect(L, W)
        .vertices().fillet(R_OUT)
        .extrude(H))

# ---- open-top pocket: 2 mm walls, 3 mm floor, open top -----------
pocket = (cq.Workplane("XY")
          .workplane(offset=FLOOR)
          .rect(IN_L, IN_W)
          .vertices().fillet(R_IN)
          .extrude(H - FLOOR + 5))     # run past the rim for a clean cut

tray = body.cut(pocket)

# ---- four lengthwise dividers (flush with the rim) ---------------
DIV_L = IN_L + 3.0                      # overlap 1.5 mm into each end wall
y0 = -IN_W / 2.0
for i in range(1, N):
    yc = y0 + i * COMP_W + (i - 0.5) * DIV_T
    divider = (cq.Workplane("XY")
               .workplane(offset=FLOOR)
               .center(0, yc)
               .rect(DIV_L, DIV_T)
               .extrude(H - FLOOR))
    tray = tray.union(divider)

result = tray