import cadquery as cq

# Overall envelope
L, W, H = 160.0, 70.0, 90.0
wall = 3.0
H_front = 50.0          # front compartment rim height
t_div = 3.0             # divider wall thickness
x_step = 62.0           # x where the step (top of front section) ends
x_div1 = x_step         # divider start
x_div2 = x_step + t_div # divider end

# Outer stepped shell: full block minus the front-top notch
outer = cq.Workplane("XY").box(L, W, H, centered=False)
notch = (
    cq.Workplane("XY")
    .box(x_step, W, H - H_front, centered=False)
    .translate((0, 0, H_front))
)
outer = outer.cut(notch)

# Front compartment cavity (floor 3 mm thick, walls 3 mm)
front_cav = (
    cq.Workplane("XY")
    .box(x_step - wall, W - 2 * wall, H_front, centered=False)
    .translate((wall, wall, wall))
)

# Back compartment cavity (full height, floor 3 mm thick, walls 3 mm)
back_cav = (
    cq.Workplane("XY")
    .box(L - wall - x_div2, W - 2 * wall, H, centered=False)
    .translate((x_div2, wall, wall))
)

result = outer.cut(front_cav).cut(back_cav)

# soften outer vertical corners
try:
    result = result.edges("|Z").edges(cq.selectors.BoxSelector(
        (-1, -1, -1), (L + 1, W + 1, H + 1), inclusive=True)).fillet(6.0)
except Exception:
    pass