import cadquery as cq

# ---- overall envelope -------------------------------------------------
L, W, H = 180.0, 120.0, 26.0     # outer length, width, height
BASE = 3.0                        # floor thickness
WALL = 3.5                        # side wall thickness
RO = 18.0                         # outer corner radius (plan)
RI = RO - WALL                    # inner corner radius (plan)

# ---- outer shell ------------------------------------------------------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(RO)
)

# ---- cavity (cut down from above, floor left at BASE) -----------------
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * WALL, W - 2 * WALL, H + 20, centered=(True, True, False))
    .translate((0, 0, BASE))
    .edges("|Z")
    .fillet(RI)
    .faces("<Z")
    .edges()
    .fillet(2.5)                  # concave fillet where floor meets walls
)

tray = outer.cut(cavity)

# soften both loops of the top rim
tray = tray.faces(">Z").edges().fillet(1.2)

# ---- divider between wallet bay and keys bay -------------------------
inner_w = W - 2 * WALL            # 112
div_x = 20.0                      # divider centre (wallet bay to the left)
div_t = 3.0
div_h = BASE + 20.0               # 24 -> sits 2 mm below the rim

divider = (
    cq.Workplane("XY")
    .box(div_t, inner_w + 4.0, div_h, centered=(True, True, False))  # ends bite 2mm into walls
    .translate((div_x, 0, 0))
    .edges("|Z")
    .fillet(0.8)
    .faces(">Z")
    .edges()
    .fillet(0.8)
)
tray = tray.union(divider)

# ---- two key pegs in the right-hand bay ------------------------------
for py in (-28.0, 28.0):
    peg = (
        cq.Workplane("XY")
        .center(54.0, py)
        .circle(5.0)
        .extrude(BASE + 16.0)     # 20 mm tall overall
    )
    peg = peg.faces(">Z").edges().fillet(2.0)
    tray = tray.union(peg)

result = tray