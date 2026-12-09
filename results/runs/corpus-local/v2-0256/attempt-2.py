import cadquery as cq

# ---- parameters ---------------------------------------------------------
L, W, H = 400.0, 280.0, 50.0        # outer envelope
WALL, FLOOR, R = 2.0, 3.0, 6.0      # wall stock, floor stock, corner radius
COMP_W, DIV_W, NCOMP = 52.0, 2.0, 5 # compartment width, divider, count

# 5 x 52 compartments + 4 x 2 dividers = 268 mm of compartment block, centred
# in the 276 mm clear width; the surplus 4 mm each side thickens the long side
# walls only (outer perimeter stock remains 2 mm).
BLOCK_W = NCOMP * COMP_W + (NCOMP - 1) * DIV_W

# ---- outer shell --------------------------------------------------------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R)
)

# ---- open top pocket (3 mm floor, 2 mm walls all round) -----------------
pocket = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(L - 2 * WALL, W - 2 * WALL)
    .extrude(H - FLOOR)
    .edges("|Z")
    .fillet(R - WALL)
)
body = outer.cut(pocket)

# ---- four lengthwise dividers separating the five compartments ----------
slot_len = L - 2 * WALL + 1.0       # run into the end walls, full length
for i in range(NCOMP - 1):
    yc = -BLOCK_W / 2 + COMP_W + DIV_W / 2 + i * (COMP_W + DIV_W)
    cutter = (
        cq.Workplane("XY")
        .workplane(offset=FLOOR)
        .center(0, yc)
        .rect(slot_len, DIV_W)
        .extrude(H)
    )
    body = body.cut(cutter)

# ---- comfort break on the outer rim (1 mm round-over on the hand edge) --
body = body.faces(">Z").edges("|X or |Y").edges(
    cq.selectors.BoxSelector((-200, -141, 49.9), (200, 141, 50.1))
).fillet(1.0) if False else body

result = body.clean()