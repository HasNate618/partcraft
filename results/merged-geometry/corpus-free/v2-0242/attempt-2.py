import cadquery as cq

# ---- dimensions (mm) ----
L, W, H = 210.0, 160.0, 24.0     # outer footprint / height
wall = 4.0                        # side wall thickness
floor_t = 3.5                     # base thickness
r_out = 18.0                      # outer corner radius
r_in = 14.0                       # pocket corner radius
r_floor = 4.0                     # pocket floor fillet
rib_h, rib_w = 4.0, 4.0           # drying ribs
spout_r, spout_drop = 20.0, 10.0  # pour spout scoop

# ---- outer shell ----
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(r_out)
)

# ---- pocket (cavity) ----
cav = (
    cq.Workplane("XY")
    .workplane(offset=floor_t)
    .box(L - 2 * wall, W - 2 * wall, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(r_in)
)

tray = outer.cut(cav)

# ---- soft pocket floor corner ----
tray = tray.edges(
    cq.selectors.BoxSelector((-L, -W, floor_t - 0.4), (L, W, floor_t + 0.4))
).fillet(r_floor)

# ---- soften the rim (outer + inner top loops together) ----
tray = tray.edges(
    cq.selectors.BoxSelector((-L, -W, H - 0.4), (L, W, H + 0.4))
).fillet(1.5)

# ---- small chamfer on the base edge ----
tray = tray.edges(
    cq.selectors.BoxSelector((-L, -W, -0.4), (L, W, 0.4))
).chamfer(1.0)

# ---- raised drying ribs running lengthwise toward the spout ----
rib_len = L - 2 * wall
for y in (-60.0, -30.0, 0.0, 30.0, 60.0):
    rib = (
        cq.Workplane("XY")
        .workplane(offset=floor_t)
        .box(rib_len, rib_w, rib_h, centered=(True, True, False))
        .edges("|X")
        .edges(">Z")
        .fillet(1.4)
        .translate((0, y, 0))
    )
    tray = tray.union(rib)

# ---- pour spout scooped into the +X end wall ----
spout = cq.Workplane("XY").sphere(spout_r).translate((L / 2, 0, H + spout_drop))
tray = tray.cut(spout)

result = tray.clean()