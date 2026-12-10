import cadquery as cq

# ---------- parameters (mm) ----------
L, W, H = 170.0, 120.0, 24.0      # outer length / width / height
WALL = 3.0                         # wall thickness
FLOOR_T = 3.0                      # floor thickness
R_OUT = 14.0                       # outer vertical corner radius
R_IN = R_OUT - WALL                # inner corner radius
RIM_R = 1.2                        # rim rounding
BOT_R = 1.5                        # bottom edge rounding
HOLE_D = 6.5                       # drain hole diameter

# ---------- outer shell ----------
body = cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(R_OUT)
body = body.faces("<Z").edges().fillet(BOT_R)

# ---------- inner cavity ----------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR_T)
    .rect(L - 2 * WALL, W - 2 * WALL)
    .extrude(H)
    .edges("|Z")
    .fillet(R_IN)
)
tray = body.cut(cavity)

# ---------- rounded rim ----------
tray = tray.faces(">Z").edges().fillet(RIM_R)

# ---------- drain hole grid in the floor ----------
xs = [i * 14.0 for i in range(-5, 6)]      # -70 .. 70
ys = [i * 12.0 for i in range(-4, 5)]      # -48 .. 48
pts = [(x, y) for y in ys for x in xs]

holes = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints(pts)
    .circle(HOLE_D / 2.0)
    .extrude(FLOOR_T + 2.0)
)
tray = tray.cut(holes)

result = tray