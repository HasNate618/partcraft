import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_W, BASE_D, BASE_T, BASE_R = 90.0, 68.0, 7.0, 10.0    # footprint slab
BLK_W, BLK_D, BLK_H, BLK_R = 62.0, 36.0, 36.0, 5.0         # pencil block
BLK_YC = 12.0                                              # block centre Y (back of base)
HOLE_D, HOLE_DEPTH = 8.0, 32.0                             # pencil sockets
COLS = (-22.0, -11.0, 0.0, 11.0, 22.0)
ROWS = (1.0, 12.0, 23.0)
TRAY_W, TRAY_D, TRAY_DEPTH, TRAY_R, TRAY_YC = 78.0, 18.0, 3.0, 5.0, -20.0
TOP_Z = BASE_T + BLK_H                                     # 43

# ---------------- base slab with front tray pocket ----------------
base = (cq.Workplane("XY")
        .rect(BASE_W, BASE_D)
        .extrude(BASE_T)
        .edges("|Z").fillet(BASE_R))

tray_cut = (cq.Workplane("XY")
            .workplane(offset=BASE_T - TRAY_DEPTH)
            .center(0, TRAY_YC)
            .rect(TRAY_W, TRAY_D)
            .extrude(TRAY_DEPTH + 3.0)
            .edges("|Z").fillet(TRAY_R))

# ---------------- pencil block ----------------
block = (cq.Workplane("XY")
         .workplane(offset=BASE_T)
         .center(0, BLK_YC)
         .rect(BLK_W, BLK_D)
         .extrude(BLK_H)
         .edges("|Z").fillet(BLK_R))

body = base.cut(tray_cut).union(block)

# blend the block into the base slab
joint = cq.selectors.BoxSelector(
    (-BLK_W / 2 - 0.5, BLK_YC - BLK_D / 2 - 0.5, BASE_T - 0.5),
    (BLK_W / 2 + 0.5, BLK_YC + BLK_D / 2 + 0.5, BASE_T + 0.5))
body = body.edges(joint).fillet(2.0)

# soften the top rim of the block
body = body.faces(">Z").edges().chamfer(0.8)

# ---------------- pencil sockets (5 x 3) ----------------
pts = [(x, y) for y in ROWS for x in COLS]
holes = (cq.Workplane("XY")
         .workplane(offset=TOP_Z - HOLE_DEPTH)
         .pushPoints(pts)
         .circle(HOLE_D / 2.0)
         .extrude(HOLE_DEPTH + 3.0))

body = body.cut(holes)

# countsink the socket mouths so pencils find their home easily
body = body.faces(">Z").edges().chamfer(0.6)

result = body