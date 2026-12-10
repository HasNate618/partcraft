import cadquery as cq

# Overall tray: rounded rectangular dish
L = 180.0      # length (X)
W = 110.0      # width (Y)
H = 22.0       # overall height
wall = 3.0
floor_t = 3.0
fillet_r = 18.0

# Base outer profile
outer = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z")
    .fillet(fillet_r)
)

# Hollow inside with draft-free straight walls, then fillet bottom inside
cavity = (
    cq.Workplane("XY")
    .workplane(offset=floor_t)
    .rect(L - 2 * wall, W - 2 * wall)
    .extrude(H)
    .edges("|Z")
    .fillet(fillet_r - wall)
)
tray = outer.cut(cavity)

# Round the inner floor edge where wall meets floor
tray = tray.edges(
    cq.selectors.BoxSelector(
        cq.Vector(-L / 2 + wall + 0.5, -W / 2 + wall + 0.5, floor_t - 0.6),
        cq.Vector(L / 2 - wall - 0.5, W / 2 - wall - 0.5, floor_t + 0.6),
    )
).fillet(2.0)

# Round the top rim edges (outer and inner) for a soft rim
tray = tray.edges(
    cq.selectors.BoxSelector(
        cq.Vector(-L, -W, H - 0.6),
        cq.Vector(L, W, H + 0.6),
    )
).fillet(1.5)

# Divider: separates a coin well (left third) from the key area (right)
div_x = -L / 2 + wall + 55.0
div = (
    cq.Workplane("XY")
    .workplane(offset=floor_t)
    .center(div_x, 0)
    .rect(4.0, W - 2 * wall)
    .extrude(H - floor_t - 4.0)
)
tray = tray.union(div)

# Divider top roundover
tray = tray.edges(
    cq.selectors.BoxSelector(
        cq.Vector(div_x - 3, -W, H - 4.6),
        cq.Vector(div_x + 3, W, H - 3.4),
    )
).fillet(1.5)

# Coin well: shape it as a recessed pocket with slightly deeper floor
# by cutting a shallow depression in the left compartment
coin_cx = -L / 2 + wall + 27.5
coin = (
    cq.Workplane("XY")
    .workplane(offset=floor_t + 1.0)
    .center(coin_cx, 0)
    .rect(50.0, W - 2 * wall - 8)
    .extrude(6.0)
    .edges("|Z")
    .fillet(8.0)
    .edges(">Z")
    .fillet(1.5)
)
tray = tray.cut(coin)

# Key area: add a couple of drainage/relief slots? No - instead a small
# recessed channel so keys don't slide off; cut a shallow rectangular recess
key_cx = (div_x + 2.0 + L / 2 - wall) / 2.0
key_w = (L / 2 - wall) - (div_x + 2.0) - 12.0
key_recess = (
    cq.Workplane("XY")
    .workplane(offset=floor_t + 0.8)
    .center(key_cx, 0)
    .rect(key_w, W - 2 * wall - 10)
    .extrude(4.0)
    .edges("|Z")
    .fillet(10.0)
    .edges(">Z")
    .fillet(1.5)
)
tray = tray.cut(key_recess)

# Small phone/stand notch? Keep it simple and functional.
result = tray