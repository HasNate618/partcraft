import cadquery as cq

# ---------------- BBQ tool caddy for the patio table ----------------
W, D, R = 138.0, 92.0, 20.0     # outer footprint / corner radius
BASE = 7.0                      # base slab thickness
H_WALL = 138.0                  # wall height above base
H = BASE + H_WALL               # so land up good and tall
WALL = 3.5
RI = R - WALL                   # cavity corner radius (uniform wall)

# ---- outer shell
outer = (
    cq.Workplane("XY")
    .rect(W, D)
    .extrude(H)
    .edges("|Z").fillet(R)
)

# ---- one big cavity, then solid partitions inside it
cav = (
    cq.Workplane("XY").workplane(offset=BASE)
    .rect(W - 2 * WALL, D - 2 * WALL)
    .extrude(H_WALL + 5)
    .edges("|Z").fillet(RI)
)

body = outer.cut(cav)

# ---- partitions: vertical wall at x=-20, horizontal wall at y=6.5 (right side)
p1 = (
    cq.Workplane("XY").workplane(offset=BASE)
    .center(-20.0, 0.0)
    .rect(3.5, 2 * (D / 2 - WALL) + 4)
    .extrude(H_WALL)
)
p2 = (
    cq.Workplane("XY").workplane(offset=BASE)
    .center(22.5, 6.5)
    .rect(89.0, 3.5)
    .extrude(H_WALL)
)

body = body.union(p1).union(p2)

# ---- drain holes in each compartment floor
drains = [
    (-43.6, -26.0), (-43.6, 0.0), (-43.6, 26.0),      # left bay (tongs/spatula)
    (8.0, 25.4), (40.0, 25.4),                        # back-right bay
    (-5.0, -20.0), (20.0, -20.0), (45.0, -20.0),      # front-right bay
]
for (x, y) in drains:
    body = body.cut(
        cq.Workplane("XY").center(x, y).circle(2.2).extrude(BASE + 2)
    )

# ---- finish: bottom chamfer (bed contact), softened top rim
body = body.faces("<Z").edges().chamfer(1.2)
body = body.faces(">Z").edges().chamfer(0.7)

result = body