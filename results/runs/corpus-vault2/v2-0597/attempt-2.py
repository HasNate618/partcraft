import cadquery as cq

# ----------------------------------------------------------------------
# Drawer divider tray for pens, scissors and other stationery
# ----------------------------------------------------------------------
L, W, H = 200.0, 150.0, 42.0   # overall footprint (X, Y) and height (mm)
T = 2.4                        # wall / divider thickness
FT = 2.4                       # floor thickness
RC = 8.0                       # outer vertical corner radius

# --- shell: outer box minus the open pocket ---------------------------
tray = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
pocket = (
    cq.Workplane("XY")
    .workplane(offset=FT)
    .box(L - 2 * T, W - 2 * T, H, centered=(True, True, False))
)
tray = tray.cut(pocket)

# --- rounded outer corners -------------------------------------------
corner_edges = tray.edges("|Z").filter(
    lambda e: abs(abs(e.Center().x) - L / 2) < 0.6
    and abs(abs(e.Center().y) - W / 2) < 0.6
)
tray = tray.fillet(RC, corner_edges)

# --- compartment dividers --------------------------------------------
IX = L / 2 - T          # 97.6  inner half length
IY = W / 2 - T          # 72.6  inner half width
ZC = FT + (H - FT) / 2.0

def block(x0, x1, y0, y1):
    """Solid block spanning the full height of the pocket walls."""
    return (
        cq.Workplane("XY")
        .box(x1 - x0, y1 - y0, H - FT)
        .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, ZC))
    )

dividers = [
    # divider A: back wall of the long pen / scissors slot
    block(-IX - 1.0, IX + 1.0, 10.2, 12.6),
    # divider B: between the middle row and the front row
    block(-IX - 1.0, IX + 1.0, -25.0, -22.6),
    # middle row split into three bins
    block(-36.2, -33.8, -24.0, 11.5),
    block(33.8, 36.2, -24.0, 11.5),
    # front row split into two bins
    block(-1.2, 1.2, -IY - 1.0, -24.0),
]
for d in dividers:
    tray = tray.union(d)

# --- soften the whole top rim ----------------------------------------
tray = tray.faces(">Z").edges().fillet(0.8)

result = tray