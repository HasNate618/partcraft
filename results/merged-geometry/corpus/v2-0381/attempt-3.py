import cadquery as cq

# ---------------------------------------------------------------------------
# Cutlery tray: 350 x 70 x 45 mm envelope, 2 mm walls / floor / dividers,
# open top, plan ends rounded R30, four transverse dividers at 80 mm pitch
# giving five slots. Prints flat on its 350 x 70 base (no overhangs).
# ---------------------------------------------------------------------------
L, W, H = 350.0, 70.0, 45.0      # overall envelope (X, Y, Z)
T = 2.0                          # wall, floor and divider thickness
R = 30.0                         # plan corner / end radius
PITCH = 80.0                     # divider centre-to-centre spacing

# --- outer shell: box with the four vertical edges rounded R30 --------------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R)
)

# --- cavity: same plan offset inwards by T, cut through the top rim ---------
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * T, W - 2 * T, H + T, centered=(True, True, False))
    .edges("|Z")
    .fillet(R - T)
    .translate((0, 0, T))        # leaves a T-thick floor
)

result = outer.cut(cavity)

# --- four full-depth transverse dividers on an 80 mm pitch ------------------
xs = [-1.5 * PITCH, -0.5 * PITCH, 0.5 * PITCH, 1.5 * PITCH]   # +/-40, +/-120
for x in xs:
    divider = (
        cq.Workplane("XY")
        .center(x, 0.0)
        # slightly oversized in Y and dropped 1 mm so it fuses into walls/floor
        .box(T, W - 2 * T + 1.5, H - T + 1, centered=(True, True, False))
        .translate((0, 0, T - 1))
    )
    result = result.union(divider)

result = result.clean()