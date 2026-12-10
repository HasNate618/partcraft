import cadquery as cq

# ---- parameters -------------------------------------------------------
L, W, H = 400.0, 280.0, 50.0      # overall envelope
WALL   = 2.0                      # side / end wall thickness
FLOOR  = 3.0                      # floor thickness
R_OUT  = 6.0                      # outer vertical corner radius
DIV    = 2.0                      # divider thickness
N      = 5                        # number of lengthwise compartments

INNER_L = L - 2 * WALL            # 396  compartment length
INNER_W = W - 2 * WALL            # 276  across the width
R_IN    = R_OUT - WALL            # 4    inner corner radius
COMP_W  = (INNER_W - (N - 1) * DIV) / N   # 53.6 equal compartments
POCKET_H = H - FLOOR              # 47   pocket depth

# ---- outer body -------------------------------------------------------
body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# ---- inner cavity shell (rounded like the outside, 2 mm wall all round)-
cavity = (
    cq.Workplane("XY")
    .box(INNER_L, INNER_W, POCKET_H, centered=(True, True, False))
    .translate((0, 0, FLOOR))
    .edges("|Z")
    .fillet(R_IN)
)

# ---- the four full-length dividers -----------------------------------
dividers = None
y = -INNER_W / 2.0
for i in range(N - 1):
    y += COMP_W
    d = (
        cq.Workplane("XY")
        .box(INNER_L, DIV, POCKET_H, centered=(True, True, False))
        .translate((0, y + DIV / 2.0, FLOOR))
    )
    dividers = d if dividers is None else dividers.union(d)
    y += DIV

# ---- pockets = cavity minus dividers, subtracted from the body --------
pockets = cavity.cut(dividers)

result = body.cut(pockets).clean().val()