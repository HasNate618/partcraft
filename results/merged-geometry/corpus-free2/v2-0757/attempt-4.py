import cadquery as cq

# ---- Parameters (mm) -------------------------------------------------------
L, W, H = 249.5, 150.0, 35.0     # outer envelope: long, wide, tall
BASE = 4.0                        # solid floor thickness
WALL = 2.0                        # perimeter wall thickness
DIV = 2.0                         # divider thickness
NX, NY = 4, 2                     # compartments along X (length), Y (width)
R_OUT = 6.0                       # outer corner radius (vertical edges)
R_IN = 3.0                        # compartment corner radius

# ---- Derived ---------------------------------------------------------------
inner_x = L - 2 * WALL            # 246
inner_y = W - 2 * WALL            # 146
cell_x = (inner_x - (NX - 1) * DIV) / NX   # 60
cell_y = (inner_y - (NY - 1) * DIV) / NY   # 72

# ---- Body: outer shell with rounded vertical corners -----------------------
tray = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
tray = tray.edges("|Z").fillet(R_OUT)

# ---- Pocket cutters: rounded-rectangle prisms, open to the top -------------
# Rounded cutter corners give rounded (concave) compartment corners directly,
# avoiding fragile fillet operations on the finished part.
for i in range(NX):
    for j in range(NY):
        cx = -inner_x / 2 + cell_x / 2 + i * (cell_x + DIV)
        cy = -inner_y / 2 + cell_y / 2 + j * (cell_y + DIV)
        pocket = (
            cq.Workplane("XY")
            .box(cell_x, cell_y, H - BASE + 2.0, centered=(True, True, False))
            .edges("|Z")
            .fillet(R_IN)
            .translate((cx, cy, BASE))
        )
        tray = tray.cut(pocket)

# ---- Small radius on the top rim / pocket floors is left sharp for strength -
result = tray