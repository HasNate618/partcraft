import cadquery as cq

# ---------------- parameters ----------------
L, W, H = 190.0, 115.0, 22.0      # overall tray
WALL, FLOOR = 4.0, 4.0
R_CORNER = 8.0

# ---------------- body ----------------
base = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z").fillet(R_CORNER)
)
# soft rim on the top outer perimeter
base = base.faces(">Z").edges().fillet(2.0)

result = base

# ---------------- helper: rectangular pocket with rounded corners ----------------
def rect_pocket(cx, cy, w, d, depth, r):
    return (
        cq.Workplane("XY")
        .workplane(offset=H)
        .center(cx, cy)
        .rect(w, d)
        .extrude(-depth)
        .edges("|Z").fillet(r)
    )

def round_pocket(cx, cy, r, depth):
    return (
        cq.Workplane("XY")
        .workplane(offset=H)
        .center(cx, cy)
        .circle(r)
        .extrude(-depth)
    )

# ---------------- 1. solder spool well + centre peg ----------------
result = result.cut(round_pocket(-56.0, 4.0, 30.0, 13.0))
peg = (
    cq.Workplane("XY")
    .workplane(offset=H - 13.0)
    .center(-56.0, 4.0)
    .circle(4.5)
    .extrude(10.0)
)
result = result.union(peg)

# ---------------- 2. tip rack : 5 blind holes ----------------
for x in (-80.0, -68.0, -56.0, -44.0, -32.0):
    result = result.cut(round_pocket(x, 45.0, 3.75, 16.0))

# ---------------- 3. sponge well ----------------
result = result.cut(rect_pocket(4.0, 28.0, 52.0, 40.0, 6.0, 6.0))

# ---------------- 4. brass wool / deep bin ----------------
result = result.cut(rect_pocket(4.0, -24.0, 52.0, 44.0, 14.0, 6.0))

# ---------------- 5. long tool bin (right) ----------------
result = result.cut(rect_pocket(62.5, 0.0, 49.0, 99.0, 14.0, 5.0))

# ---------------- 6. narrow bin for solder wick / tweezers ----------------
result = result.cut(rect_pocket(-58.0, -40.0, 56.0, 16.0, 10.0, 4.0))

result = result.clean()