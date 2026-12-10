import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W = 396.0, 296.0      # fits a 400 x 300 drawer interior (2 mm clearance per side)
H = 50.0                 # wall height
T = 2.4                  # wall thickness (6 x 0.4 mm perimeters)
NCOL, NROW = 4, 3        # compartments in X and Y
R = 11.0                 # finger notch radius

# ---------------- outer rim ----------------
rim = (cq.Workplane("XY")
       .box(L, W, H, centered=(True, True, False))
       .cut(cq.Workplane("XY")
            .box(L - 2 * T, W - 2 * T, H + 2, centered=(True, True, False))
            .translate((0, 0, -1))))

result = rim

# ---------------- internal walls (overlap rim for a robust fuse) ----------------
for i in range(1, NCOL):
    x = -L / 2 + i * L / NCOL
    result = result.union(cq.Workplane("XY")
                          .box(T, W, H, centered=(True, True, False))
                          .translate((x, 0, 0)))

for j in range(1, NROW):
    y = -W / 2 + j * W / NROW
    result = result.union(cq.Workplane("XY")
                          .box(L, T, H, centered=(True, True, False))
                          .translate((0, y, 0)))

# ---------------- finger notches in the internal walls ----------------
def notch_along_x(xc, yc):
    """Cylinder cutter, axis parallel to X, centred at (xc, yc, H)."""
    return (cq.Workplane("XY").circle(R).extrude(20)
            .rotate((0, 0, 0), (0, 1, 0), 90)
            .translate((xc - 10, yc, H)))

def notch_along_y(xc, yc):
    """Cylinder cutter, axis parallel to Y, centred at (xc, yc, H)."""
    return (cq.Workplane("XY").circle(R).extrude(20)
            .rotate((0, 0, 0), (1, 0, 0), 90)
            .translate((xc, yc + 10, H)))

# notches in the vertical dividers, one per cell
for i in range(1, NCOL):
    x = -L / 2 + i * L / NCOL
    for j in range(NROW):
        y = -W / 2 + (j + 0.5) * W / NROW
        result = result.cut(notch_along_x(x, y))

# notches in the horizontal dividers, one per cell
for j in range(1, NROW):
    y = -W / 2 + j * W / NROW
    for i in range(NCOL):
        x = -L / 2 + (i + 0.5) * L / NCOL
        result = result.cut(notch_along_y(x, y))

result = result.clean()