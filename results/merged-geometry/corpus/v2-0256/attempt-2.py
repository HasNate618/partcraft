import cadquery as cq

# ---- Overall envelope -------------------------------------------------
L = 240.0        # length  (X)
W = 168.0        # width   (Y)
H = 50.0         # height  (Z)
T_WALL = 2.0     # side / end wall thickness
T_FLOOR = 3.0    # floor thickness
T_DIV = 2.0      # divider thickness
R_OUT = 6.0      # outer corner radius (vertical edges)
N_COMP = 5       # number of lengthwise compartments

inner_W = W - 2 * T_WALL                     # 276
comp_W = (inner_W - (N_COMP - 1) * T_DIV) / N_COMP   # compartments fill the 280 width exactly

# ---- Outer shell with 6 mm vertical corner radii ----------------------
outer = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
outer = outer.edges("|Z").fillet(R_OUT)

# ---- Inner cavity: 2 mm walls, 3 mm floor, R4 inner corners -----------
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * T_WALL, inner_W, H - T_FLOOR, centered=(True, True, False))
    .translate((0, 0, T_FLOOR))
)
cavity = cavity.edges("|Z").fillet(R_OUT - T_WALL)

tray = outer.cut(cavity)

# ---- Four lengthwise dividers, full depth, flush with the rim ---------
div_len = L - 2 * T_WALL + 2.0     # 1 mm buried in each end wall for a robust fuse
for i in range(1, N_COMP):
    y_c = -inner_W / 2 + i * comp_W + (i - 0.5) * T_DIV
    div = (
        cq.Workplane("XY")
        .box(div_len, T_DIV, H - T_FLOOR, centered=(True, True, False))
        .translate((0, y_c, T_FLOOR))
    )
    tray = tray.union(div)

result = tray