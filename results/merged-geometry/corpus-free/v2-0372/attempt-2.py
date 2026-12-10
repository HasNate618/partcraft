import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 160.0, 70.0, 90.0      # overall: length (x), width (y), height (z)
wall = 3.0                       # wall & floor & divider thickness
H_front = 50.0                   # front compartment rim height
x_step = 62.0                    # front section outer length (step location)
t_div = 3.0                      # divider thickness
R = 8.0                          # outer corner radius

x0 = -L / 2.0                    # front face
x_div1 = x0 + x_step             # divider front face
x_div2 = x_div1 + t_div          # divider back face

# ---------------- outer stepped shell ----------------
outer = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z")
    .fillet(R)
)

# notch: remove everything above the front rim over the front section
notch = (
    cq.Workplane("XY")
    .box(x_step, W, H - H_front, centered=False)
    .translate((x0, -W / 2.0, H_front))
)
outer = outer.cut(notch)

# ---------------- front compartment cavity ----------------
front_cav = (
    cq.Workplane("XY")
    .box(x_step - wall, W - 2 * wall, H_front + 1.0, centered=False)
    .translate((x0 + wall, -W / 2.0 + wall, wall))
)

# ---------------- back compartment cavity ----------------
back_cav = (
    cq.Workplane("XY")
    .box(L - wall - (x_div2 - x0), W - 2 * wall, H + 1.0, centered=False)
    .translate((x_div2, -W / 2.0 + wall, wall))
)

result = outer.cut(front_cav).cut(back_cav)