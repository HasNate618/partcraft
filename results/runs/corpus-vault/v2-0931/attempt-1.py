import cadquery as cq

T = 6.0     # plate / wall thickness
L = 60.0    # leg length (triangle legs 60 x 60)
W = 20.0    # leg flange width
C = 2.0     # chamfer on outer edges
D = 5.0     # bolt hole diameter
HLEG = 30.0 # hole centre along the leg (mid length)
HWID = 13.0 # hole centre across the flange width (middle of free strip)

# --- triangular web: right angle at origin, legs along +X and +Z, 6 mm thick in Y
web = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (L, 0), (0, L)])
    .close()
    .extrude(T)
    .translate((0, T, 0))   # occupies y = 0..6
)

# --- bottom leg flange: 60 x 20 x 6
flange_bottom = cq.Workplane("XY").box(L, W, T, centered=False)

# --- upright leg flange: 6 x 20 x 60
flange_back = cq.Workplane("XY").box(T, W, L, centered=False)

part = web.union(flange_bottom).union(flange_back)

# --- 5 mm holes, one through each flange
h1 = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .center(HLEG, HWID)
    .circle(D / 2.0)
    .extrude(T + 2.0)
)
h2 = (
    cq.Workplane("YZ")
    .workplane(offset=-1.0)
    .center(HWID, HLEG)
    .circle(D / 2.0)
    .extrude(T + 2.0)
)
part = part.cut(h1).cut(h2)

# --- 2 mm chamfer on all straight (outer) edges; hole bores left crisp
straight = part.edges().filter(lambda e: e.geomType() == "LINE")
part = straight.chamfer(C)

result = part