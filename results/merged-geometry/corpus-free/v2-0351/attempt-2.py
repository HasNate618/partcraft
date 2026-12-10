import cadquery as cq

# Six-compartment drawer-divider insert, open topped, printed flat (floor on the bed).
# NOTE: the bed of this printer is 250 x 210 x 210 mm, so the envelope is held to
# 248 x 200 x 40 mm (largest printable single-piece version of the requested tray);
# the 3 x 2 grid keeps all six compartments identical.

L, W, H = 248.0, 200.0, 40.0   # length (X), width (Y), height (Z)
t = 2.0                        # outer wall and divider thickness
floor = 2.0                    # floor thickness
nx, ny = 3, 2                  # 3 x 2 = 6 equal compartments

cell_L = (L - 2 * t - (nx - 1) * t) / nx   # 80.0 mm
cell_W = (W - 2 * t - (ny - 1) * t) / ny   # 97.0 mm

# Open tray body with rounded outer vertical corners
body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(3.0)
)

# Six open-top pockets, 2 mm floor left in place
for i in range(nx):
    for j in range(ny):
        x0 = -L / 2 + t + i * (cell_L + t) + cell_L / 2
        y0 = -W / 2 + t + j * (cell_W + t) + cell_W / 2
        pocket = (
            cq.Workplane("XY")
            .box(cell_L, cell_W, H - floor + 1.0, centered=(True, True, False))
            .translate((x0, y0, floor))
        )
        body = body.cut(pocket)

result = body