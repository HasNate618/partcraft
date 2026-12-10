import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 242.0, 176.0, 45.0     # overall tray size (fits 250 x 210 bed)
T = 2.4                          # wall / divider thickness
FLOOR = 2.4                      # floor thickness
R_OUT = 9.0                      # outer vertical corner radius
R_IN = 6.0                       # inner compartment corner radius

# ---------------- outer shell ----------------
body = (
    cq.Workplane("XY")
    .box(W, D, H, centered=(False, False, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# ---------------- compartment layout ----------------
# four columns; first three are full-depth cutlery slots, the last is split in two
col_w = (W - 5.0 * T) / 4.0
cols = [T + i * (col_w + T) for i in range(4)]

def pocket(x0, y0, cw, cd):
    """Rounded-corner cutter reaching from the floor to above the rim."""
    return (
        cq.Workplane("XY")
        .box(cw, cd, H, centered=(False, False, False))
        .translate((x0, y0, FLOOR))
        .edges("|Z")
        .fillet(R_IN)
    )

cuts = []
for i in range(3):                       # knife / fork / spoon slots
    cuts.append(pocket(cols[i], T, col_w, D - 2.0 * T))

cell_h = (D - 3.0 * T) / 2.0             # small-items bin, split in two
cuts.append(pocket(cols[3], T, col_w, cell_h))
cuts.append(pocket(cols[3], T + cell_h + T, col_w, cell_h))

result = body
for c in cuts:
    result = result.cut(c)

# soften the rim
result = result.faces(">Z").edges().chamfer(0.6)