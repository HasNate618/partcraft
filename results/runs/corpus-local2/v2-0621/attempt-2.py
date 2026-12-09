import cadquery as cq

# ---- overall envelope (mm) ----
L, W, H = 220.0, 120.0, 28.0   # length, width, height
t  = 3.0                       # wall thickness
b  = 3.5                       # floor thickness
Ro = 14.0                      # outer vertical corner radius
Ri = Ro - t                    # inner vertical corner radius
Rf = 3.0                       # inner floor fillet
Rr = 1.2                       # rim rounding

# ---- shell: outer body minus cavity ----
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(Ro)
)

cavity = (
    cq.Workplane("XY")
    .box(L - 2 * t, W - 2 * t, H, centered=(True, True, False))
    .translate((0, 0, b))
    .edges("|Z")
    .fillet(Ri)
    .edges("<Z")
    .fillet(Rf)
)

tray = outer.cut(cavity)

# round the rim (outer + inner top edges of the shell)
tray = tray.edges(">Z").fillet(Rr)

# ---- divider geometry ----
inner_hw = W / 2 - t          # 57.0  inner half width
div_w    = 3.0                # divider thickness
div_h    = H - b              # divider height (full depth)
main_y   = 12.0               # centreline of the full-length divider

# 1) full-length divider along X (runs slightly into both end walls)
main_div = (
    cq.Workplane("XY")
    .box(L - 2 * t + 2.0, div_w, div_h, centered=(True, True, False))
    .translate((0, main_y, b))
    .edges(">Z")
    .fillet(1.0)
)

# 2) cross dividers in the wide (lower) channel, spanning wall -> main divider
y_lo = -inner_hw - 1.0                    # 1 mm into the side wall
y_hi = main_y + div_w / 2 + 1.0           # 1 mm into the main divider
cy   = (y_lo + y_hi) / 2
cl   = y_hi - y_lo

cross_divs = []
for x in (-40.0, 60.0):
    cross_divs.append(
        cq.Workplane("XY")
        .box(div_w, cl, div_h, centered=(True, True, False))
        .translate((x, cy, b))
        .edges(">Z")
        .fillet(1.0)
    )

# ---- fuse everything ----
tray = tray.union(main_div)
for d in cross_divs:
    tray = tray.union(d)

# small chamfer on the floor perimeter to tame the first layer
tray = tray.faces("<Z").chamfer(0.5)

result = tray