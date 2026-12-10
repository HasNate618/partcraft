import cadquery as cq

W, D, H = 120.0, 90.0, 50.0
FLOOR, WALL = 2.0, 2.0

# ---- outer body: 120 x 90 x 50, rounded vertical corners -------------------
outer = (
    cq.Workplane("XY")
    .box(W, D, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(6.0)
)

# ---- inner cavity: 2 mm floor, 2 mm walls, open top ------------------------
# inner corner radius 4 shares its centre with the outer r6 -> constant 2 mm
# wall thickness all the way around the corners.
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .box(W - 2 * WALL, D - 2 * WALL, H - FLOOR + 1.0, centered=(True, True, False))
    .edges("|Z")
    .fillet(4.0)
)

body = outer.cut(cavity)

# ---- finger scoop: 20 mm wide x 10 mm deep notch in the front (-Y) wall ----
scoop = (
    cq.Workplane("XY")
    .box(20.0, 24.0, 10.0, centered=(True, True, False))
    .edges("|Y and <Z")
    .fillet(3.0)
    .translate((0.0, -(D / 2.0) - 2.0 + 12.0, H - 10.0))
)

body = body.cut(scoop)

# ---- drainage: 4 mm holes on a 5 mm grid through the 2 mm floor ------------
pitch, hole_r = 5.0, 2.0
xs = [i * pitch for i in range(-10, 11)]   # -50 .. 50
ys = [j * pitch for j in range(-7, 8)]     # -35 .. 35
pts = [(x, y) for x in xs for y in ys]

holes = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints(pts)
    .circle(hole_r)
    .extrude(FLOOR + 2.0)
)

result = body.cut(holes)