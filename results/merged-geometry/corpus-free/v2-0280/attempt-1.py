import cadquery as cq

# ---- Parameters ----
outer = 100.0      # outer footprint (square)
h = 90.0           # overall height
wall = 2.5         # side wall thickness
floor = 3.0        # floor thickness
div_t = 20.0       # central column / divider thickness (20 mm square core)
r_out = 6.0        # outer vertical corner radius
r_in = r_out - wall  # inner corner radius (2.5 mm wall kept uniform)

# ---- Outer shell ----
body = (
    cq.Workplane("XY")
    .box(outer, outer, h, centered=(True, True, False))
    .edges("|Z")
    .fillet(r_out)
)

# ---- Hollow the cavity (open top, 3 mm floor, 2.5 mm walls) ----
cavity = (
    cq.Workplane("XY")
    .box(outer - 2 * wall, outer - 2 * wall, h - floor + 2, centered=(True, True, False))
    .translate((0, 0, floor))
    .edges("|Z")
    .fillet(r_in)
)
body = body.cut(cavity)

# ---- Central 20 mm square column + four arms = 4 compartments ----
# Arms pushed 2 mm into the walls and 1 mm into the floor so the union is robust.
arm_len = (outer - 2 * wall) + 4.0
arm_h = h - floor + 1.0
arm_z = floor - 1.0

cross = (
    cq.Workplane("XY")
    .box(arm_len, div_t, arm_h, centered=(True, True, False))
    .union(cq.Workplane("XY").box(div_t, arm_len, arm_h, centered=(True, True, False)))
    .translate((0, 0, arm_z))
)
body = body.union(cross)

result = body