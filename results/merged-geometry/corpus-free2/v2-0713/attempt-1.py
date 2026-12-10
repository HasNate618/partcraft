import cadquery as cq

# ---- parameters (mm)
base_l, base_w, base_t = 130.0, 66.0, 6.0
base_corner_r = 8.0

cradle_t   = 20.0      # thickness along X
cradle_cx  = 42.0      # X centre of each cradle
cradle_h   = 32.0      # total height of cradle from table

groove_ys      = [-24.0, -12.0, 0.0, 12.0, 24.0]
groove_top_w   = 10.0  # width at the top of each V
groove_depth   = 6.0   # V apex depth below cradle top
seat_r         = 1.2   # radius of rounded seat at the V bottom
groove_cut_half = 56.0 # cutter reach in X (stops before the end stops)

stop_t, stop_w, stop_h = 6.0, 44.0, 30.0

# ---- base plate
result = (
    cq.Workplane("XY")
    .box(base_l, base_w, base_t, centered=(True, True, False))
    .edges("|Z").fillet(base_corner_r)
)

# ---- the two cradle ribs
for cx in (cradle_cx, -cradle_cx):
    blk = (
        cq.Workplane("XY")
        .box(cradle_t, base_w, cradle_h, centered=(True, True, False))
        .translate((cx, 0.0, 0.0))
    )
    blk = blk.faces(">Z").edges().chamfer(1.0)
    result = result.union(blk)

# ---- end stops (anti-slide walls at both ends of the base)
for cx in (base_l / 2 - stop_t / 2, -(base_l / 2 - stop_t / 2)):
    st = (
        cq.Workplane("XY")
        .box(stop_t, stop_w, stop_h, centered=(True, True, False))
        .translate((cx, 0.0, 0.0))
    )
    st = st.faces(">Z").edges().chamfer(1.0)
    result = result.union(st)

# ---- shallow notions pocket between the cradles
pocket = (
    cq.Workplane("XY")
    .workplane(offset=base_t - 2.0)
    .rect(50.0, 44.0)
    .extrude(10.0)
    .edges("|Z").fillet(6.0)
)
result = result.cut(pocket)

# ---- V grooves with rounded seats for the needles
grooves = None
for y in groove_ys:
    vee = (
        cq.Workplane("YZ")
        .polyline([
            (y - groove_top_w / 2, cradle_h + 1.0),
            (y + groove_top_w / 2, cradle_h + 1.0),
            (y, cradle_h - groove_depth),
        ])
        .close()
        .extrude(groove_cut_half, both=True)
    )
    seat = (
        cq.Workplane("YZ")
        .center(y, cradle_h - groove_depth)
        .circle(seat_r)
        .extrude(groove_cut_half, both=True)
    )
    cutter = vee.union(seat)
    grooves = cutter if grooves is None else grooves.union(cutter)

result = result.cut(grooves)