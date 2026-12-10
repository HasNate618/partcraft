import cadquery as cq

L = 180.0        # length  (X)
W = 110.0        # width   (Y)
H = 24.0         # overall height
WALL = 3.0       # side wall thickness
FLOOR = 3.0      # base thickness
R_OUT = 20.0     # outer corner radius

# ---- outer shell ------------------------------------------------------
outer = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z")
    .fillet(R_OUT)
)

# ---- inner cavity tool (filleted before cutting) ----------------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(L - 2 * WALL, W - 2 * WALL)
    .extrude(H - FLOOR)
    .edges("|Z")
    .fillet(R_OUT - WALL)
    .edges("%CIRCLE or |Z")  # no-op guard
)

# fillet the bottom loop of the cavity tool -> rounded inner floor
cavity = cavity.edges(
    cq.selectors.BoxSelector(
        cq.Vector(-L / 2 - 1, -W / 2 - 1, FLOOR - 0.5),
        cq.Vector(L / 2 + 1, W / 2 + 1, FLOOR + 0.5),
    )
).fillet(3.0)

tray = outer.cut(cavity)

# ---- soften the rim ---------------------------------------------------
tray = tray.edges(
    cq.selectors.BoxSelector(
        cq.Vector(-L, -W, H - 0.5),
        cq.Vector(L, W, H + 0.5),
    )
).fillet(1.2)

# ---- divider wall (divides coin well from key bay) --------------------
DIV_X = -27.0
DIV_T = 3.0
DIV_TOP = H - 3.0
divider = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .center(DIV_X, 0)
    .rect(DIV_T, W - 2 * WALL)
    .extrude(DIV_TOP - FLOOR)
)
tray = tray.union(divider)

# ---- raised key platform on the right --------------------------------
PLAT_TOP = 12.0
x0 = DIV_X + DIV_T / 2
plat_len = (L / 2 - WALL) - x0
plat = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .center(x0 + plat_len / 2, 0)
    .rect(plat_len, W - 2 * WALL)
    .extrude(PLAT_TOP - FLOOR)
)
tray = tray.union(plat)

# round tops of divider + platform using face-based selection
def round_top_of(shape, x_lo, x_hi, z_top, r):
    return shape.edges(
        cq.selectors.BoxSelector(
            cq.Vector(x_lo, -W, z_top - 0.6),
            cq.Vector(x_hi, W, z_top + 0.6),
        )
    ).fillet(r)

tray = round_top_of(tray, DIV_X - 2, DIV_X + 2, DIV_TOP, 1.2)
tray = round_top_of(tray, x0, L / 2, PLAT_TOP, 3.0)

# ---- coin well detail: finger scoop notch at front edge ---------------
scoop = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR + 4.0)
    .center(-58.0, -W / 2 + WALL - 1.5)
    .rect(46.0, 20.0)
    .extrude(4.0)
    .edges("|Z")
    .fillet(9.0)
    .edges(">Z")
    .fillet(1.5)
)
tray = tray.cut(scoop)

result = tray