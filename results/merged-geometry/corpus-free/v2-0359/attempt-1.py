import cadquery as cq

L, W, H = 100.0, 100.0, 30.0
t = 2.0
r = 3.0
n = 3

# Outer shell: 100 x 100 x 30 box with 3 mm vertical corner radii
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(r)
)

# Interior cavity (walls 2 mm, floor 2 mm), corner radius 3-2 = 1 mm
inner = (
    cq.Workplane("XY")
    .box(L - 2 * t, W - 2 * t, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(r - t)
    .translate((0, 0, t))
)

body = outer.cut(inner)

# Interior span and compartment size
iw = L - 2 * t                      # 96
cw = (iw - (n - 1) * t) / n         # ~30.67 mm compartments
rib_h = H - t                       # ribs run from z=2 to top z=30

ribs = cq.Workplane("XY")
for i in range(n - 1):
    p = -iw / 2 + cw + t / 2 + i * (cw + t)
    ribs = ribs.union(
        cq.Workplane("XY").box(t, iw + 1, rib_h, centered=(True, True, False)).translate((p, 0, t))
    )
    ribs = ribs.union(
        cq.Workplane("XY").box(iw + 1, t, rib_h, centered=(True, True, False)).translate((0, p, t))
    )

result = body.union(ribs)