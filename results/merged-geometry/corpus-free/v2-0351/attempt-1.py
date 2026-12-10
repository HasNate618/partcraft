import cadquery as cq

# Overall envelope
L, W, H = 300.0, 200.0, 40.0   # length (X), width (Y), height (Z)
t = 2.0                        # wall / divider thickness
base = 2.0                     # floor thickness
nx, ny = 3, 2                  # 3 x 2 = 6 equal compartments

# Interior cell sizes (2 mm walls everywhere, 2 mm dividers between cells)
cell_L = (L - 2 * t - (nx - 1) * t) / nx
cell_W = (W - 2 * t - (ny - 1) * t) / ny

# Main body with rounded outer vertical corners
body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(3.0)
)

# Cut the six open-top pockets, leaving a 2 mm floor
for i in range(nx):
    for j in range(ny):
        x0 = -L / 2 + t + i * (cell_L + t) + cell_L / 2
        y0 = -W / 2 + t + j * (cell_W + t) + cell_W / 2
        pocket = (
            cq.Workplane("XY")
            .box(cell_L, cell_W, H - base + 1.0, centered=(True, True, False))
            .translate((x0, y0, base))
        )
        body = body.cut(pocket)

result = body