import cadquery as cq

# ---- main dimensions (mm) ----
L = 240.0        # outer length (X)  - shoes lie along this axis
W = 180.0        # outer width  (Y)
H = 26.0         # overall height
WALL = 6.0       # side wall thickness
FLOOR = 6.0      # solid floor thickness
R_OUT = 26.0     # outer vertical corner radius
R_IN = 20.0      # inner vertical corner radius
RIM = 2.5        # top rim fillet
RIB_H = 5.0      # grate rib height (shoes rest here)
RIB_W = 4.0      # rib width
RIB_PITCH = 16.0

# ---- outer shell ----
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# ---- inner cavity (open top, solid floor) ----
inner = (
    cq.Workplane("XY")
    .box(L - 2 * WALL, W - 2 * WALL, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_IN)
    .translate((0, 0, FLOOR))
)

tray = outer.cut(inner)

# ---- soften the top rim ----
tray = tray.faces(">Z").edges().fillet(RIM)

# ---- drainage grate ribs on the floor ----
rib_len = W - 2 * WALL + 2.0   # slight overlap into the walls so no gaps
xs = [x for x in (-96.0 + i * RIB_PITCH for i in range(13))]
ribs = None
for x in xs:
    r = (
        cq.Workplane("XY")
        .box(RIB_W, rib_len, RIB_H, centered=(True, True, False))
        .translate((x, 0, FLOOR))
    )
    ribs = r if ribs is None else ribs.union(r)

tray = tray.union(ribs)

# ---- bottom edge chamfer for clean first layer ----
tray = tray.faces("<Z").edges().chamfer(1.5)

result = tray