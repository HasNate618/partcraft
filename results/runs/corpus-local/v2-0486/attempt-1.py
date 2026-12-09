import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_L   = 160.0   # base depth, goes under the books (X)
BASE_W   = 110.0   # base / wall width (Y)
BASE_T   = 7.0     # base thickness (Z)
WALL_T   = 8.0     # back wall thickness (X)
WALL_H   = 150.0   # wall height above base top
TEN_R    = 10.0    # fillet radius wall<->base
EDGE_R   = 3.0     # front top edge round
TOP_R    = 2.0     # wall top rounds

# anti-slip element: press-fit channel for a 3 mm O-ring / rubber band
CH_W     = 4.0     # channel width
CH_D     = 1.6     # channel depth (3 mm cord protrudes ~1.5 mm -> rubber feet)
CH_INSET = 8.0     # channel centreline inset from base edge

# ---------------- L-shaped body ----------------
# profile drawn in the XZ plane: +X = towards the books, +Z = up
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

# inner corner fillet (wall front face meets base top face)
inner_edge = (
    body.edges("|Y")
    .edges(cq.selectors.NearestToPointSelector((WALL_T, 0, BASE_T)))
)
body = body.edges("|Y").newObject([inner_edge.val()]) if False else body

# select the junction edge and fillet it
junction = body.edges("|Y").edges(
    cq.selectors.BoxSelector(
        (WALL_T - 0.5, -BASE_W, BASE_T - 0.5),
        (WALL_T + 0.5, BASE_W, BASE_T + 0.5),
    )
)
body = body.fillet(TEN_R, junction)

# round the front top edge of the base
front_edge = body.edges("|Y").edges(
    cq.selectors.BoxSelector(
        (BASE_L - 0.5, -BASE_W, BASE_T - 0.5),
        (BASE_L + 0.5, BASE_W, BASE_T + 0.5),
    )
)
body = body.fillet(EDGE_R, front_edge)

# round the whole top face of the wall
top_edges = body.faces(">Z").edges()
body = body.fillet(TOP_R, top_edges)

# ---------------- rubber-band / O-ring channel ----------------
z_top = BASE_T + WALL_H
ring_outer = cq.Workplane("XY").box(
    BASE_L - 2 * (CH_INSET - CH_W / 2), BASE_W - 2 * (CH_INSET - CH_W / 2),
    2 * CH_D, centered=(True, True, False)
)
ring_inner = cq.Workplane("XY").box(
    BASE_L - 2 * (CH_INSET + CH_W / 2), BASE_W - 2 * (CH_INSET + CH_W / 2),
    2 * CH_D + 2, centered=(True, True, False)
).translate((0, 0, -1))

channel = ring_outer.cut(ring_inner).translate(
    (BASE_L / 2.0, 0, -CH_D / 2.0)
)
body = body.cut(channel)

result = body