import cadquery as cq

L, W, H = 180.0, 110.0, 24.0
WALL, FLOOR, R_OUT = 3.0, 3.0, 20.0
INNER_W = W - 2 * WALL

# ---- dish: block -> shell (open top) ---------------------------------
tray = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z")
    .fillet(R_OUT)
    .faces(">Z")
    .shell(-WALL)
)

# soft bottom edge
tray = tray.edges(
    cq.selectors.BoxSelector(
        cq.Vector(-L, -W, -0.5), cq.Vector(L, W, 0.5)
    )
).fillet(2.0)

# soft rim (1.0 < WALL/2 so the ring keeps a flat land)
tray = tray.faces(">Z").edges().fillet(1.0)

# ---- divider between coin well and key bay ---------------------------
DIV_X, DIV_T, DIV_TOP = -27.0, 3.5, H - 3.0
divider = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .center(DIV_X, 0)
    .rect(DIV_T, INNER_W + 2.0)
    .extrude(DIV_TOP - FLOOR)
    .edges(">Z")
    .fillet(1.5)
)
tray = tray.union(divider)

# keyring rest: half-round notch in the divider crest
notch = (
    cq.Workplane("XZ")
    .center(DIV_X, DIV_TOP)
    .circle(6.0)
    .extrude(W)
    .translate((0, -W / 2, 0))
)
tray = tray.cut(notch)

# ---- drainage / air holes in the coin well floor ---------------------
for x in (-70.0, -56.0, -42.0):
    tray = tray.cut(
        cq.Workplane("XY").center(x, 0.0).circle(2.0).extrude(FLOOR + 2)
    )

# ---- two small drain slots in the key bay ----------------------------
tray = tray.cut(
    cq.Workplane("XY").center(46.0, 0.0).slot2D(28.0, 3.0).extrude(FLOOR + 2)
)

# ---- finger scoop at the front of the coin well ----------------------
scoop = (
    cq.Workplane("XY")
    .workplane(offset=11.0)
    .center(-56.0, -W / 2 + WALL)
    .rect(44.0, 16.0)
    .extrude(H - 11.0 + 1.0)
    .edges("|Z")
    .fillet(7.0)
    .edges("<Z")
    .fillet(3.0)
)
tray = tray.cut(scoop)

result = tray