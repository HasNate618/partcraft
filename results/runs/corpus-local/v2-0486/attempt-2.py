import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_L   = 160.0   # base depth, goes under the books (X)
BASE_W   = 110.0   # base / wall width (Y)
BASE_T   = 7.0     # base thickness (Z)
WALL_T   = 8.0     # back wall thickness (X)
WALL_H   = 150.0   # wall height above base top
TEN_R    = 10.0    # fillet wall <-> base
EDGE_R   = 3.0     # front top edge round
TOP_R    = 2.0     # wall top rounds

# anti-slip element: press-fit channel for a 3 mm O-ring / rubber band
CH_W     = 4.0     # channel width
CH_D     = 1.6     # channel depth  (3 mm cord protrudes ~1.5 mm -> rubber feet)
CH_INSET = 8.0     # channel centreline inset from base edge

# ---------------- L-shaped body ----------------
# profile in the XZ plane: +X towards the books, +Z up
profile = [
    (0.0, 0.0),
    (BASE_L, 0.0),
    (BASE_L, BASE_T),
    (WALL_T, BASE_T),
    (WALL_T, BASE_T + WALL_H),
    (0.0, BASE_T + WALL_H),
]

body = (
    cq.Workplane("XZ", origin=(0, BASE_W / 2.0, 0))
    .polyline(profile)
    .close()
    .extrude(BASE_W)
)

# inner fillet where the wall front face meets the base top face
body = body.edges(
    cq.selectors.BoxSelector(
        (WALL_T - 0.5, -BASE_W, BASE_T - 0.5),
        (WALL_T + 0.5, BASE_W, BASE_T + 0.5),
    )
).fillet(TEN_R)

# round the front top edge of the base
body = body.edges(
    cq.selectors.BoxSelector(
        (BASE_L - 0.5, -BASE_W, BASE_T - 0.5),
        (BASE_L + 0.5, BASE_W, BASE_T + 0.5),
    )
).fillet(EDGE_R)

# round the wall top
body = body.faces(">Z").edges().fillet(TOP_R)

# ---------------- O-ring / rubber-band grip channel ----------------
outer = cq.Workplane("XY").box(
    BASE_L - 2 * (CH_INSET - CH_W / 2),
    BASE_W - 2 * (CH_INSET - CH_W / 2),
    2.0, centered=(True, True, False))
inner = cq.Workplane("XY").box(
    BASE_L - 2 * (CH_INSET + CH_W / 2),
    BASE_W - 2 * (CH_INSET + CH_W / 2),
    4.0, centered=(True, True, False)).translate((0, 0, -1.0))

channel = outer.cut(inner).translate((BASE_L / 2.0, 0, CH_D - 2.0))
body = body.cut(channel)

result = body