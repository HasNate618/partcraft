import cadquery as cq

L, W, H = 220.0, 80.0, 45.0          # overall envelope
t_wall = 2.5                          # side / end wall
t_floor = 3.0                         # floor
r_out = 6.0                           # outer corner radius
r_in = r_out - t_wall                 # inner corner radius

# ---- shell with rounded vertical corners -------------------------------
outer = cq.Workplane("XY").box(L, W, H, centered=False)
outer = outer.edges("|Z").fillet(r_out)

# ---- trough cavity (inset profile, running out of the open short end) ---
cav = (
    cq.Workplane("XY")
    .workplane(offset=t_floor)
    .center(L / 2.0, W / 2.0)
    .rect(L - 2 * t_wall, W - 2 * t_wall)
    .extrude(H + 5.0)
)
cav = cav.edges("|Z").fillet(r_in)

# open the +X short end: extend the cavity straight out through the end wall
open_ext = (
    cq.Workplane("XY")
    .workplane(offset=t_floor)  # straight run-out through the short end
    .center(214.0 + 20.0, W / 2.0)
    .rect(40.0, W - 2 * t_wall)
    .extrude(H + 5.0)
)
cav = cav.union(open_ext)

body = outer.cut(cav)

# ---- two 2 mm lengthwise dividers --------------------------------------
# 3 x 68 troughs : 6 | 68 | 2 | 68 | 2 | 68 | (6 -> removed at open end)
div_h = H - t_floor
for x0 in (74.0, 144.0):
    divider = (
        cq.Workplane("XY")
        .box(2.0, W - 2 * t_wall, div_h, centered=False)
        .translate((x0, t_wall, t_floor))
    )
    body = body.union(divider)

result = body