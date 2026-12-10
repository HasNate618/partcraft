import cadquery as cq

L, W, H = 200.0, 80.0, 60.0      # outer length, width, height
WALL = 2.0                        # wall thickness
BASE = 6.0                        # floor thickness
LIP = 10.0                        # front lip height
HOLE_D = 5.0                      # needle hole diameter

# ---- outer block with rounded vertical corners ----------------------------
# only the two rear vertical corners are rounded, so the low front lip keeps
# a constant 2 mm thickness right into its corners (no knife edge)
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .edges(">Y")
    .fillet(6.0)
)

# ---- inner cavity, open at the top ---------------------------------------
# inner radius 4 about the same centres as the outer 6 -> uniform 2 mm wall
cavity = (
    cq.Workplane("XY")
    .workplane(offset=BASE)
    .box(L - 2 * WALL, W - 2 * WALL, H - BASE, centered=(True, True, False))
    .edges("|Z")
    .fillet(4.0)
)

body = outer.cut(cavity)

# ---- cut front wall down to the 10 mm lip ---------------------------------
# removes everything in front of the inner face of the front wall (y = -38)
# above z = 10
front_cut = (
    cq.Workplane("XY")
    .workplane(offset=LIP)
    .box(L + 20.0, 7.0, H - LIP + 5.0, centered=(True, True, False))
    .translate((0.0, -(W / 2) - 1.5, 0.0))
)

body = body.cut(front_cut)

# ---- twelve 5 mm needle holes, two rows 15 mm apart ------------------------
pts = [
    (x, y)
    for y in (-7.5, 7.5)                       # rows 15 mm apart, centred
    for x in (-75.0, -45.0, -15.0, 15.0, 45.0, 75.0)   # 6 per row, 30 mm pitch
]

holes = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints(pts)
    .circle(HOLE_D / 2)
    .extrude(BASE + 2.0)
)

body = body.cut(holes)

result = body