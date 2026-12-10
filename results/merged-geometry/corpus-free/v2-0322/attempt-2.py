import cadquery as cq

# ---------------- overall dimensions (mm) ----------------
W, D, H = 180.0, 120.0, 25.0     # footprint and height
wall = 2.4                        # outer wall thickness
floor_t = 2.4                     # base thickness
div = 2.0                         # divider thickness
corner_r = 7.0                    # outer corner radius

# ---- compartment rows, listed BACK -> FRONT as (row depth, number of columns) ----
rows = [(26.0, 1),   # full-width slot for long screws / nails
        (30.0, 2),
        (26.0, 3),
        (27.2, 4)]   # small front pockets

ix0, ix1 = wall, W - wall
iy0, iy1 = wall, D - wall

# ---- generate pocket rectangles ----
pockets = []
y = iy1
for h, n in rows:
    y1 = y
    y0 = y - h
    cw = (ix1 - ix0 - (n - 1) * div) / n
    x = ix0
    for i in range(n):
        pockets.append((x, y0, x + cw, y1))
        x = x + cw + div
    y = y0 - div

# ---- body: block, rounded vertical corners, softened top edge ----
body = (
    cq.Workplane("XY")
    .box(W, D, H, centered=(False, False, False))
    .edges("|Z").fillet(corner_r)
    .faces(">Z").edges().chamfer(0.8)
    .faces("<Z").edges().chamfer(0.5)
)

# ---- cutter: all pockets open to the top, common floor ----
sk = cq.Workplane("XY").workplane(offset=floor_t)
for (x0, y0, x1, y1) in pockets:
    sk = sk.moveTo((x0 + x1) / 2.0, (y0 + y1) / 2.0).rect(x1 - x0, y1 - y0)
cutter = sk.extrude(H - floor_t + 10.0)

result = body.cut(cutter)