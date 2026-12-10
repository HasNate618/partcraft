import cadquery as cq

# ---------------- parameters (mm) ------------------------------------
L, D, H = 200.0, 100.0, 85.0     # overall length, depth, wall height
LIP     = 22.0                   # front retaining lip height
WALL    = 3.0                    # side / back wall thickness
FLOOR   = 5.0                    # floor thickness
DIV     = 3.0                    # divider thickness
NSLOT   = 11                     # number of packet slots
DIVH    = 78.0                   # divider height (a touch below walls)
R       = 8.0                    # outer vertical corner radius


def bbox(x0, y0, z0, dx, dy, dz):
    """Axis-aligned box whose min corner sits at (x0, y0, z0)."""
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))


# ---------------- outer shell ----------------------------------------
organizer = (
    bbox(0, 0, 0, L, D, H)
    .edges("|Z").fillet(R)        # rounded outer corners
    .edges(">Z").chamfer(1.2)     # softened top rim
)

# front wall reduced to a retaining lip
organizer = organizer.cut(bbox(-1, -1, LIP, L + 2, WALL + 1, H + 1 - LIP))

# hollow the interior, leaving floor, two sides, back wall and lip
organizer = organizer.cut(
    bbox(WALL, WALL, FLOOR, L - 2 * WALL, D - 2 * WALL, H + 1 - FLOOR)
)

# ---------------- slot dividers --------------------------------------
inner = L - 2 * WALL
slot = (inner - (NSLOT - 1) * DIV) / NSLOT       # clear width per slot

for i in range(NSLOT - 1):
    x = WALL + (i + 1) * slot + i * DIV
    organizer = organizer.union(
        bbox(x, WALL - 1.0, FLOOR - 1.0,
             DIV, D - 2 * WALL + 2.0, DIVH - FLOOR + 1.0)
    )

result = organizer