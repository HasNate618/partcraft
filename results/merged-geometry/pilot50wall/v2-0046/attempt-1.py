import cadquery as cq

# ---------------------------------------------------------------- parameters
L, W, H = 140.0, 80.0, 50.0     # overall envelope (mm)
WALL = 4.0                      # wall thickness everywhere
TRAY_DEPTH = 20.0               # drip-tray recess in the underside
CORNER_R = 10.0                 # plan corner radius
VALLEY_Z = 24.0                 # height of the V valley above the base
VALLEY_FILLET = 4.0             # rounded bottom of the V
TOP_EDGE_R = 3.0
BOT_EDGE_R = 2.0
SHOULDER_R = 2.0

# ------------------------------------------------- 1. outer block, soft corners
body = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z").fillet(CORNER_R)
    .faces(">Z").edges().fillet(TOP_EDGE_R)
    .faces("<Z").edges().fillet(BOT_EDGE_R)
)

# ------------------------------------- 2. drip tray recess: 20 deep, 4 mm walls
tray = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .rect(L - 2 * WALL, W - 2 * WALL)
    .extrude(TRAY_DEPTH + 1.0)
    .edges("|Z").fillet(CORNER_R - WALL)
)
body = body.cut(tray)

# ------------------------- 3. V-shaped cradle (90 deg, 45 deg faces), full length
half_open = H - VALLEY_Z                       # 26 mm -> 45 deg flanks
vprofile = [
    (-half_open, H),
    (0.0, VALLEY_Z),
    (half_open, H),
    (half_open, H + 12.0),
    (-half_open, H + 12.0),
]
vcutter = (
    cq.Workplane("YZ", origin=(-L / 2 - 1.0, 0.0, 0.0))
    .polyline(vprofile)
    .close()
    .extrude(L + 2.0)
)
body = body.cut(vcutter)

# --------------------------------------------- 4. soften the valley and shoulders
valley_sel = cq.selectors.BoxSelector(
    (-L, -1.0, VALLEY_Z - 1.0), (L, 1.0, VALLEY_Z + 1.0)
)
body = body.edges(valley_sel).fillet(VALLEY_FILLET)

shoulder_sel = cq.selectors.BoxSelector(
    (-L, -half_open - 1.0, H - 1.0), (L, half_open + 1.0, H + 1.0)
)
body = body.edges(shoulder_sel).fillet(SHOULDER_R)

result = body