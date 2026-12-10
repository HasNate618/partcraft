import cadquery as cq

# ---- parameters (mm) -------------------------------------------------
L      = 200.0   # overall length  (X)
D      = 100.0   # overall depth   (Y)
H      = 85.0    # outer wall height
LIP    = 28.0    # front retaining lip height
WALL   = 3.0     # side / back wall thickness
FLOOR  = 5.0     # floor thickness
DIV    = 3.0     # divider thickness
NSLOT  = 11      # number of packet slots
DIVH   = 80.0    # divider height (slightly under wall height)
R      = 8.0     # outer vertical corner radius

def bbox(x0, y0, z0, dx, dy, dz):
    """Axis aligned box with min corner at (x0,y0,z0)."""
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))

# ---- outer shell -----------------------------------------------------
organizer = bbox(0, 0, 0, L, D, H).edges("|Z").fillet(R)

# drop the front wall down to the retaining lip
organizer = organizer.cut(bbox(-1, -1, LIP, L + 2, WALL + 1, H + 1 - LIP))

# hollow out the interior (above the floor, inside the walls)
organizer = organizer.cut(
    bbox(WALL, WALL, FLOOR, L - 2 * WALL, D - 2 * WALL, H + 1 - FLOOR)
)

# ---- soften top edges (before dividers are fused in) ----------------
organizer = organizer.edges(">Z").fillet(1.5)

# ---- internal dividers ----------------------------------------------
inner = L - 2 * WALL
slot = (inner - (NSLOT - 1) * DIV) / NSLOT

for i in range(NSLOT - 1):
    x = WALL + (i + 1) * slot + i * DIV
    organizer = organizer.union(
        bbox(x, WALL - 1.0, FLOOR - 1.0,
             DIV, D - 2 * WALL + 2.0, DIVH - FLOOR + 1.0)
    )

# ---- soften exposed top edges ---------------------------------------
organizer = organizer.edges(">Z").fillet(1.5)

# ---- finger relief notch in the front lip (centre) -------------------
organizer = organizer.cut(
    bbox(L / 2 - 15, -1, LIP - 12, 30, WALL + 2, 14)
)

result = organizer