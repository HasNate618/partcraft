import cadquery as cq

L, W, H = 200.0, 80.0, 100.0
WALL = 3.0
BASE = 5.0
RC = 5.0
RIM_W = 10.0
RIM_H = 10.0
HOLE_D = 6.0
r_in = RC - WALL          # 2 mm inner corner radius

# ---- outer shell -------------------------------------------------
body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(RC)
)

# ---- inner cavity (open top, floor 5 mm) -------------------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=BASE)
    .box(L - 2 * WALL, W - 2 * WALL, H, centered=(True, True, False))
    .edges("|Z").fillet(r_in)
)

# ---- inward rim / lip (ring, 10 mm wide) -------------------------
lip = (
    cq.Workplane("XY")
    .workplane(offset=H - RIM_H)
    .box(L - 2 * WALL, W - 2 * WALL, RIM_H, centered=(True, True, False))
    .edges("|Z").fillet(r_in)
)
lip = lip.cut(
    cq.Workplane("XY")
    .workplane(offset=H - RIM_H - 1)
    .box(L - 2 * WALL - 2 * RIM_W, W - 2 * WALL - 2 * RIM_W, RIM_H + 2,
         centered=(True, True, False))
)

# 45 deg self-supporting chamfer on the underside of the lip
z_bot = H - RIM_H
lip = lip.edges(
    cq.selectors.BoxSelector(
        (-(L / 2 - WALL - RIM_W) - 1, -(W / 2 - WALL - RIM_W) - 1, z_bot - 0.1),
        ((L / 2 - WALL - RIM_W) + 1, (W / 2 - WALL - RIM_W) + 1, z_bot + 0.1),
    )
).chamfer(7.0)

# ---- assembly ----------------------------------------------------
result = body.cut(cavity).union(lip)

# ---- four 6 mm drain holes in the base ---------------------------
holes = (
    cq.Workplane("XY")
    .workplane(offset=-1)
    .pushPoints([(70, 20), (-70, 20), (70, -20), (-70, -20)])
    .circle(HOLE_D / 2)
    .extrude(BASE + 2)
)
result = result.cut(holes)