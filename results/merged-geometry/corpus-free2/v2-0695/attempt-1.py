import cadquery as cq

# ---- dimensions (mm) ----
L, W, H = 115.0, 75.0, 16.0   # outside of the tray
corner_r = 16.0               # plan-view corner radius
wall = 4.0                    # side wall thickness
floor_t = 6.0                 # floor thickness
floor_fil = 3.0               # inner floor-to-wall fillet

# ---- outer shell ----
body = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z").fillet(corner_r)
    .edges("<Z").fillet(1.0)
)

# ---- cavity (the material that gets removed) ----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=floor_t)
    .rect(L - 2 * wall, W - 2 * wall)
    .extrude(H - floor_t + 1.0)
    .edges("|Z").fillet(corner_r - wall)
    .edges("<Z").fillet(floor_fil)
)

tray = body.cut(cavity)

# soften the rim
tray = tray.edges(">Z").fillet(1.5)

# ---- shallow pad recess for the watch ----
recess = (
    cq.Workplane("XY")
    .workplane(offset=floor_t - 2.5)
    .center(-14.0, 0)
    .rect(64.0, 52.0)
    .extrude(6.0)
    .edges("|Z").fillet(12.0)
    .edges("<Z").fillet(2.0)
)
tray = tray.cut(recess)

# ---- tapered ring post ----
post_h = 16.0
post = (
    cq.Workplane(obj=cq.Solid.makeCone(8.0, 5.5, post_h))
    .translate((34.0, 0.0, floor_t))
    .edges(">Z").fillet(1.8)
)
tray = tray.union(post)

result = tray