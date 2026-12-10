import cadquery as cq

# Pet toy storage bin
# Open-top, rounded rectangular tote with two integrated hand slots.

L = 200.0          # overall length, mm
W = 150.0          # overall width, mm
H = 120.0          # overall height, mm
wall = 3.0         # side wall thickness, mm
floor_t = 4.0      # bottom thickness, mm
corner_r = 22.0    # outer vertical corner radius, mm

# Outer shell
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(corner_r)
)

# Inner cavity, cut from the top, leaving walls and floor
inner = (
    cq.Workplane("XY")
    .box(L - 2 * wall, W - 2 * wall, H - floor_t + 2.0, centered=(True, True, False))
    .translate((0, 0, floor_t))
    .edges("|Z")
    .fillet(corner_r - wall)
)

bin_body = outer.cut(inner)

# Soften the top rim
bin_body = bin_body.faces(">Z").edges().fillet(1.0)

# Integrated hand slots through both narrow end walls
handle_z = H - 35.0
handle_cutter = (
    cq.Workplane("YZ")
    .center(0, handle_z)
    .slot2D(58.0, 22.0)
    .extrude(L, both=True)
)
bin_body = bin_body.cut(handle_cutter)

# Break the bottom outside edge slightly for a cleaner first layer
bin_body = bin_body.faces("<Z").edges().chamfer(1.0)

result = bin_body