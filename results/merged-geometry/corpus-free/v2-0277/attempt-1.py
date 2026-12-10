import cadquery as cq

# ---- parameters -------------------------------------------------------------
L, W, H = 140.0, 90.0, 25.0     # envelope
WALL    = 2.5                   # side wall thickness
BASE    = 4.0                   # material under the well floors
R_OUT   = 8.0                   # outer corner radius
R_IN    = R_OUT - WALL          # inner corner radius (5.5)
WELL_D  = 8.0                   # well depth
DECK    = BASE + WELL_D         # 12.0 -> level of the land between/around wells
D1, D2  = 40.0, 55.0            # well diameters
RIDGE   = 6.0                   # land width between the two wells

# ---- body -------------------------------------------------------------------
body = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z").fillet(R_OUT)
)

# ---- open the dish from the top (deck at z = DECK) --------------------------
cavity = (
    cq.Workplane("XY").workplane(offset=DECK)
    .rect(L - 2 * WALL, W - 2 * WALL)
    .extrude(H - DECK + 1.0)
    .edges("|Z").fillet(R_IN)
)
result = body.cut(cavity)

# ---- two wells, 8 mm deep, floors at z = BASE (4 mm base under them) --------
inner_span = (L - 2 * WALL)                     # 135
block = D1 + RIDGE + D2                         # 101
x0 = WALL + (inner_span - block) / 2.0          # 19.5
c1 = (x0 + D1 / 2.0, W / 2.0)                   # small well centre
c2 = (x0 + D1 + RIDGE + D2 / 2.0, W / 2.0)      # large well centre

wells = (
    cq.Workplane("XY").workplane(offset=BASE)
    .pushPoints([c1, c2])
    .circle(D1 / 2.0).extrude(DECK - BASE + 1.0)
    .faces(">Z").workplane().pushPoints([(c1[0] - c1[0], 0)])  # keep face ref simple
)
# rebuild the two different diameters separately for clarity
w_small = (
    cq.Workplane("XY").workplane(offset=BASE)
    .center(c1[0], c1[1]).circle(D1 / 2.0).extrude(DECK - BASE + 1.0)
)
w_large = (
    cq.Workplane("XY").workplane(offset=BASE)
    .center(c2[0], c2[1]).circle(D2 / 2.0).extrude(DECK - BASE + 1.0)
)

result = result.cut(w_small).cut(w_large)

# soften well floors for printability / feel
result = result.edges(
    cq.selectors.NearestToPointSelector((c1[0], c1[1], BASE))
).fillet(1.5)
result = result.edges(
    cq.selectors.NearestToPointSelector((c2[0], c2[1], BASE))
).fillet(1.5)