import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, BASE_T = 150.0, 58.0, 8.0     # base plate
WALL_T = 8.0                        # back wall thickness
H = 100.0                           # overall height
SHELF_T, SHELF_D = 10.0, 18.0       # perforated top plate
SHELF_BOT = H - SHELF_T             # 90
SHELF_Y0 = WALL_T                   # 8
POST = 8.0                          # front support column cross section
HOLE_D = 11.0                       # brush handle hole
POCKET_D, POCKET_DEPTH = 13.0, 3.0  # tip seat in the base
SPACING, N = 22.0, 6
HOLE_Y = SHELF_Y0 + SHELF_D / 2.0   # 17

xs = [(i - (N - 1) / 2.0) * SPACING for i in range(N)]
pts = [(x, HOLE_Y) for x in xs]

# ---------------- base ----------------
base = (cq.Workplane("XY")
        .box(W, D, BASE_T, centered=(True, False, False))
        .edges("|Z").fillet(10.0))

# ---------------- back wall ----------------
wall = cq.Workplane("XY").box(W, WALL_T, H, centered=(True, False, False))

# ---------------- top plate (shelf) ----------------
shelf = (cq.Workplane("XY")
         .box(W, SHELF_D, SHELF_T, centered=(True, False, False))
         .translate((0, SHELF_Y0, SHELF_BOT)))

# ---------------- front posts ----------------
posts = []
for sx in (-1, 1):
    px = sx * (W / 2.0 - POST / 2.0)
    posts.append(cq.Workplane("XY")
                 .box(POST, POST, SHELF_BOT, centered=(True, False, False))
                 .translate((px, SHELF_Y0 + SHELF_D - POST, 0)))

stand = base.union(wall)
for p in posts:
    stand = stand.union(p)
stand = stand.union(shelf)

# ---------------- handle holes through the top plate ----------------
hole_cutters = (cq.Workplane("XY")
                .workplane(offset=SHELF_BOT - 1.0)
                .pushPoints(pts)
                .circle(HOLE_D / 2.0)
                .extrude(SHELF_T + 2.0))
stand = stand.cut(hole_cutters)

# countersunk lead-in on top of every hole
for (x, y) in pts:
    cone = cq.Solid.makeCone(HOLE_D / 2.0 + 1.0, HOLE_D / 2.0, 2.0,
                             cq.Vector(x, y, H - 2.0))
    stand = stand.cut(cq.Workplane(obj=cone))

# ---------------- tip seats in the base ----------------
pocket_cutters = (cq.Workplane("XY")
                  .workplane(offset=BASE_T - POCKET_DEPTH)
                  .pushPoints(pts)
                  .circle(POCKET_D / 2.0)
                  .extrude(POCKET_DEPTH + 1.0))
stand = stand.cut(pocket_cutters)

result = stand