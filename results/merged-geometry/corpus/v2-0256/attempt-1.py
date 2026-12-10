import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 400.0, 280.0, 50.0      # overall length (X), width (Y), height (Z)
WALL   = 2.0                      # nominal wall / divider / end-wall thickness
FLOOR  = 3.0                      # floor thickness
SIDE   = 6.0                      # long side-wall thickness (absorbs the 8 mm surplus)
R_OUT  = 6.0                      # outer corner radius (vertical edges)
COMP   = 52.0                     # compartment clear width
DIV    = 2.0                      # divider thickness
R_FLOOR = 2.0                     # floor-to-wall fillet inside pockets

# ---------------- outer shell ----------------
body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
body = body.edges("|Z").fillet(R_OUT)

# ---------------- compartment pockets ----------------
inner_len = L - 2.0 * WALL                 # 396 mm, runs lengthwise (X)
depth     = H - FLOOR                      # 47 mm deep compartments
pitch     = COMP + DIV                     # 54 mm
y_first   = -W / 2.0 + SIDE + COMP / 2.0   # centre of first compartment = -108

for i in range(5):
    cy = y_first + i * pitch
    pocket = (
        cq.Workplane("XY")
        .box(inner_len, COMP, depth + 20.0, centered=(True, True, False))
        .translate((0.0, cy, FLOOR))
    )
    # round the pocket bottom edges -> cleanable floor-to-wall transition
    pocket = pocket.faces("<Z").edges().fillet(R_FLOOR)
    body = body.cut(pocket)

result = body