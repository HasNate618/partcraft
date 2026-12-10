import cadquery as cq

L, W, H = 130.0, 90.0, 25.0
wall = 5.0
floor_t = 2.0
r_out = 6.0
r_in = 1.5

# outer shell with rounded vertical corners
outer = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
outer = outer.edges("|Z").fillet(r_out)

# inner cavity: 5 mm walls, 2 mm floor, open at the top
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * wall, W - 2 * wall, H + 4.0, centered=(True, True, False))
    .translate((0, 0, floor_t))
    .edges("|Z")
    .fillet(r_in)
)
dish = outer.cut(cavity)

# four drainage slots through the floor, 10 mm long (lengthwise) x 3 mm wide
slot_len, slot_w = 10.0, 3.0
slot_ys = [-31.5, -10.5, 10.5, 31.5]
for y in slot_ys:
    slot = (
        cq.Workplane("XY")
        .box(slot_len, slot_w, floor_t + 4.0, centered=(True, True, False))
        .translate((0, y, -2.0))
    )
    dish = dish.cut(slot)

# soften the rim edges
dish = dish.edges(">Z").fillet(1.0)

result = dish