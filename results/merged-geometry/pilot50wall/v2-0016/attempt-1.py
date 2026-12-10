import cadquery as cq

# Anti-skid doorstop: wedge body on a wide, thin TPU grip sole.
# All dimensions in millimetres.

sole_l = 118.0
sole_w = 60.0
sole_t = 1.8
bevel_l = 6.0

body_front_x = 5.0
body_back_x = 112.0
body_front_w = 42.0
body_back_w = 50.0
body_bottom = 1.4
body_front_top = 3.0
body_back_top = 26.5

# ---------------- sole ----------------
sole_prof = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (bevel_l, sole_t), (sole_l, sole_t), (sole_l, 0)])
    .close()
    .extrude(sole_w, both=True)
)

sole_plan = (
    cq.Workplane("XY")
    .center(sole_l / 2.0, 0)
    .rect(sole_l, sole_w)
    .extrude(20)
)
sole_plan = sole_plan.edges("|Z").fillet(8)
sole = sole_prof.intersect(sole_plan)

# ---------------- wedge body ----------------
body_prof = (
    cq.Workplane("XZ")
    .polyline(
        [
            (body_front_x, body_bottom),
            (body_front_x, body_front_top),
            (body_back_x, body_back_top),
            (body_back_x, body_bottom),
        ]
    )
    .close()
    .extrude(60, both=True)
)

body_plan = (
    cq.Workplane("XY")
    .polyline(
        [
            (body_front_x, -body_front_w / 2.0),
            (body_back_x, -body_back_w / 2.0),
            (body_back_x, body_back_w / 2.0),
            (body_front_x, body_front_w / 2.0),
        ]
    )
    .close()
    .extrude(40)
)
body = body_prof.intersect(body_plan)

# soften the wedge, but keep enough flat sole contact
body = body.edges().fillet(1.0)

# ---------------- assemble ----------------
result = sole.union(body)

# ---------------- top door-grip grooves ----------------
ramp_slope = (body_back_top - body_front_top) / (body_back_x - body_front_x)
top_grooves = None
for i in range(11):
    x = 18.0 + i * 8.0
    z = body_front_top + ramp_slope * (x - body_front_x) + 0.3
    cutter = (
        cq.Workplane("XZ")
        .center(x, z)
        .circle(1.7)
        .extrude(36, both=True)
    )
    top_grooves = cutter if top_grooves is None else top_grooves.union(cutter)
result = result.cut(top_grooves)

# ---------------- underside non-skid tread ----------------
tread = None
for i in range(13):
    x = 10.0 + i * 8.5
    cutter = (
        cq.Workplane("XZ")
        .polyline([(x - 1.7, -1.0), (x + 1.7, -1.0), (x, 0.75)])
        .close()
        .extrude(50, both=True)
    )
    tread = cutter if tread is None else tread.union(cutter)
result = result.cut(tread)

# keep the sharpest sole edge slightly broken for durability
result = result.edges("|Z").chamfer(0.4)

result = result.clean()