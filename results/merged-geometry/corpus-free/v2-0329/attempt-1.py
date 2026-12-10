import cadquery as cq

L, W, H = 200.0, 140.0, 22.0
wall = 3.0
floor = 3.0
grate_bot = 15.0
grate_top = 18.0
rib_w = 2.0
R_out = 12.0
R_in = R_out - wall

# --- outer shell -------------------------------------------------------
body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(R_out)
)

cav = (
    cq.Workplane("XY")
    .workplane(offset=floor)
    .box(L - 2 * wall, W - 2 * wall, H + 2, centered=(True, True, False))
    .edges("|Z").fillet(R_in)
)
body = body.cut(cav)

# --- raised grate plate ------------------------------------------------
plate = (
    cq.Workplane("XY")
    .workplane(offset=grate_bot)
    .box(L - 2 * wall, W - 2 * wall, grate_top - grate_bot, centered=(True, True, False))
    .edges("|Z").fillet(R_in)
)
body = body.union(plate)

# --- support ribs under the grate (printable vertical walls) -----------
rib_xs = [-66.7, -40.0, -13.3, 13.3, 40.0, 66.7]
for x in rib_xs:
    rib = (
        cq.Workplane("XY")
        .workplane(offset=floor)
        .center(x, 0)
        .box(rib_w, W - 2 * wall, grate_bot - floor + 0.2, centered=(True, True, False))
    )
    body = body.union(rib)

# --- drain holes through the grate ------------------------------------
xs = [-80.0, -53.3, -26.7, 0.0, 26.7, 53.3, 80.0]
ys = [-45.0, -15.0, 15.0, 45.0]
pts = [(x, y) for x in xs for y in ys]
holes = (
    cq.Workplane("XY")
    .workplane(offset=grate_bot - 1.0)
    .pushPoints(pts)
    .circle(4.0)
    .extrude(grate_top - grate_bot + 2.0)
)
body = body.cut(holes)

# --- soften the rim ----------------------------------------------------
body = body.edges(">Z").fillet(1.0)

result = body