import cadquery as cq

# ---- overall envelope (mm) ----
L, W, H = 220.0, 120.0, 28.0   # length, width, height
t  = 3.0                        # wall thickness
b  = 3.5                        # floor thickness
Ro = 14.0                       # outer vertical corner radius
Ri = Ro - t                     # inner vertical corner radius
Rf = 3.0                        # inner floor fillet
Rr = 1.2                        # rim rounding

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

# round the rim (outer + inner top edges of the shell only)
tray = tray.edges(">Z").fillet(Rr)

# ---- dividers (built separately, rounded tops, then fused) ----
inner_hw = W / 2 - t            # 57   -> inner half width
inner_hl = L / 2 - t            # 107  -> inner half length

# divider heights: full depth so long tools stay put
dh = H - b
dz = b

# 1) full-length divider along X at y = +12
main_div = (
    cq.Workplane("XY")
    .box(L - 2 * t + 2, 3.0, dh, centered=(True, True, False))
    .translate((0, 12.0, dz))
    .edges(">Z")
    .fillet(1.0)
)

# 2) two cross dividers in the wide (lower) channel
cross_divs = []
for x in (-40.0, 60.0):
    cross_divs.append(
        cq.Workplane("XY")
        .box(3.0, (10.5 + inner_hw + 1.0), dh, centered=(True, True, False))
        .translate((x, (10.5 - inner_hw - 1.0) / 2 + inner_hw - (10.5 - inner_hw - 1.0) / 2 - 0.0, dz))
        .edges(">Z")
        .fillet(1.0)
    )