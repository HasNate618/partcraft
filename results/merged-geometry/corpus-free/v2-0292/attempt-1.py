import cadquery as cq

L, W, H = 120.0, 80.0, 60.0
TW, TF = 2.0, 2.5
RO, RI = 6.0, 4.0
BEAD = 4.0
HB = H - BEAD  # 56.0

# --- open box body: 2 mm walls, 2.5 mm floor, open top -------------
outer = (
    cq.Workplane("XY")
    .box(L, W, HB, centered=(True, True, False))
    .edges("|Z")
    .fillet(RO)
)

cavity = (
    cq.Workplane("XY")
    .box(L - 2 * TW, W - 2 * TW, HB + 2.0, centered=(True, True, False))
    .edges("|Z")
    .fillet(RI)
    .translate((0, 0, TF))
)

body = outer.cut(cavity)

# --- 4 mm rim bead around the top (z 56..60) -----------------------
ring = (
    cq.Workplane("XY")
    .box(L, W, BEAD, centered=(True, True, False))
    .edges("|Z")
    .fillet(RO)
    .translate((0, 0, HB))
)

inner = (
    cq.Workplane("XY")
    .box(L - 2 * BEAD, W - 2 * BEAD, BEAD + 2.0, centered=(True, True, False))
    .edges("|Z")
    .fillet(RO - BEAD)
    .translate((0, 0, HB))
)

bead = ring.cut(inner)
bead = bead.edges(">Z").fillet(BEAD / 2 - 0.01)

result = body.union(bead)