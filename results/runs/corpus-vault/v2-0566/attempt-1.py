import cadquery as cq

# ---------------------------------------------------------------
# Laptop riser with keyboard stowage gap
# 400 W x 250 D x 110 H, 15 top, 6 walls, 70 front opening,
# 80 wide rear cable gap.  Prints top-down (no supports needed).
# ---------------------------------------------------------------
W, D, H = 400.0, 250.0, 110.0
T_TOP = 15.0
T_WALL = 6.0
FRONT_OPEN_H = 70.0
CABLE_GAP_W = 80.0
R_OUT = 8.0                 # outer vertical corner radius
R_IN = R_OUT - T_WALL       # inner corner radius -> uniform 6 mm wall

# --- outer shell: box with rounded vertical corners -------------
body = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))
body = body.edges("|Z").fillet(R_OUT)

# --- hollow it out: 6 mm side/rear walls, 15 mm top -------------
cavity = (
    cq.Workplane("XY")
    .box(W - 2 * T_WALL, D - 2 * T_WALL, H - T_TOP, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_IN)
)
body = body.cut(cavity)

# --- front opening: 70 mm tall, full width, leaves 25 mm lip ----
# cut from outside the front face back to the cavity corner-arc centre
front_cut = (
    cq.Workplane("XY")
    .box(W + 4, 9.0, FRONT_OPEN_H, centered=(True, True, False))
    .translate((0, -121.5, 0))          # y = -126 .. -117
)
body = body.cut(front_cut)

# --- rear cable gap: 80 mm wide, full height of rear wall -------
gap_cut = (
    cq.Workplane("XY")
    .box(CABLE_GAP_W, 7.0, H - T_TOP, centered=(True, True, False))
    .translate((0, 122.5, 0))           # y = 119 .. 126
)
body = body.cut(gap_cut)

result = body