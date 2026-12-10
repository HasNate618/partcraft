import cadquery as cq

# ---------------- dimensions (mm) ----------------
DIA_OUT     = 100.0            # outer dish diameter
R_OUT       = DIA_OUT / 2.0
DEPTH       = 20.0             # dish depth
WALL        = 2.0              # side wall thickness
FLOOR       = 2.0              # floor thickness
POST_DIA    = 8.0              # central post diameter
POST_H      = 25.0             # post height above the floor
POCKET_W    = 15.0             # pocket width (around the rim)
POCKET_DEEP = 12.0             # pocket depth down from the rim

R_IN = R_OUT - WALL            # inner radius = 48

# ---------------- dish shell ----------------
outer = cq.Workplane("XY").circle(R_OUT).extrude(DEPTH)
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .circle(R_IN)
    .extrude(DEPTH)
)
result = outer.cut(cavity)

# ---------------- central post ----------------
post = (
    cq.Workplane("XY")
    .circle(POST_DIA / 2.0)
    .extrude(FLOOR + POST_H)     # starts at the base, blends into the floor
)
post = post.edges(">Z").chamfer(0.6)
result = result.union(post)

# ---------------- three rim pockets (through-wall notches) ----------------
# box: 15 wide tangentially, opens through the 2 mm wall, 12 deep from the rim
notch = (
    cq.Workplane("XY")
    .box(POCKET_W, 20.0, POCKET_DEEP, centered=(True, True, True))
    .translate((0, R_IN - 2.0 + 10.0, DEPTH - POCKET_DEEP / 2.0))
)

for ang in (0.0, 120.0, 240.0):
    n = notch.rotate((0, 0, 0), (0, 0, 1), ang)
    result = result.cut(n)

result = result.clean()

cq.exporters.export(result, "ring_dish.step")