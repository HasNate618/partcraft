import cadquery as cq

# ---------------------------------------------------------------- parameters
BASE_X, BASE_Y, BASE_Z = 130.0, 90.0, 26.0
CORNER_R = 12.0
BOT_FILLET, TOP_FILLET = 3.0, 2.0
FOOT_INSET, FOOT_DEPTH = 6.0, 2.0

HOLE_DEPTH = 20.0
FUNNEL_H = 3.0
FUNNEL_W = 3.0

BRUSH_HOLES = [
    (-44.0, 28.0, 12.0),
    (-16.0, 28.0, 14.0),
    ( 12.0, 28.0, 10.0),
    ( 40.0, 28.0, 12.0),
    (-44.0,  0.0,  9.0),
    (-16.0,  0.0,  9.0),
    ( 10.0,  2.0, 10.0),
]

SPONGE_D, SPONGE_DEPTH = 38.0, 20.0
SPONGE_X, SPONGE_Y = 38.0, -17.0

TRAY_W, TRAY_H, TRAY_DEPTH, TRAY_R = 46.0, 26.0, 6.0, 6.0
TRAY_X, TRAY_Y = -31.0, -25.0
DRAIN_D = 4.0

# ---------------------------------------------------------------- base block
base = cq.Workplane("XY").rect(BASE_X, BASE_Y).extrude(BASE_Z)
base = base.edges("|Z").fillet(CORNER_R)
base = base.faces("<Z").edges().fillet(BOT_FILLET)
base = base.faces(">Z").edges().fillet(TOP_FILLET)

# relief underneath -> raised foot rim for stability
foot = (
    cq.Workplane("XY").workplane(offset=-1.0)
    .rect(BASE_X - 2 * FOOT_INSET, BASE_Y - 2 * FOOT_INSET)
    .extrude(FOOT_DEPTH + 1.0)
)
foot = foot.edges("|Z").fillet(8.0)
base = base.cut(foot)

# ---------------------------------------------------------------- cutters
cutters = []

# brush handle holes: straight bore + conical lead-in at the rim
for (x, y, d) in BRUSH_HOLES:
    r = d / 2.0
    cutters.append(cq.Solid.makeCylinder(
        r, HOLE_DEPTH + 1.0,
        cq.Vector(x, y, BASE_Z - HOLE_DEPTH), cq.Vector(0, 0, 1)))
    cutters.append(cq.Solid.makeCone(
        r, r + FUNNEL_W, FUNNEL_H + 1.0,
        cq.Vector(x, y, BASE_Z - FUNNEL_H), cq.Vector(0, 0, 1)))

# sponge / powder well
sr = SPONGE_D / 2.0
cutters.append(cq.Solid.makeCylinder(
    sr, SPONGE_DEPTH + 1.0,
    cq.Vector(SPONGE_X, SPONGE_Y, BASE_Z - SPONGE_DEPTH), cq.Vector(0, 0, 1)))
cutters.append(cq.Solid.makeCone(
    sr, sr + 2.5, FUNNEL_H + 1.0,
    cq.Vector(SPONGE_X, SPONGE_Y, BASE_Z - FUNNEL_H), cq.Vector(0, 0, 1)))

# drain hole through the catch-all tray floor
cutters.append(cq.Solid.makeCylinder(
    DRAIN_D / 2.0, BASE_Z + 2.0,
    cq.Vector(TRAY_X, TRAY_Y, -1.0), cq.Vector(0, 0, 1)))

for s in cutters:
    base = base.cut(cq.Workplane("XY", obj=s))

# ---------------------------------------------------------------- shallow tray
tray = (
    cq.Workplane("XY").workplane(offset=BASE_Z - TRAY_DEPTH)
    .center(TRAY_X, TRAY_Y)
    .rect(TRAY_W, TRAY_H)
    .extrude(TRAY_DEPTH + 1.0)
)
tray = tray.edges("|Z").fillet(TRAY_R)
base = base.cut(tray)

result = base