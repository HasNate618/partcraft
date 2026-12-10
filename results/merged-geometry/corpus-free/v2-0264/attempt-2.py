import cadquery as cq

# ---------------- parameters (mm) ----------------
L = 300.0        # overall length (X)
W = 70.0         # overall depth  (Y)
H = 70.0         # overall height of the planter box (Z)
t = 3.0          # side / front wall thickness
floor_t = 3.0    # floor thickness
back_t = 6.0     # back wall / back plate thickness
plate_h = 30.0   # back plate height above the rim
notch_d = 12.0   # hook notch depth (vertical)
notch_w = 18.0   # hook notch width (along X)
rail_d = 20.0    # rail diameter the hook is sized for
drain_d = 5.0    # drain hole diameter
drain_pitch = 100.0

# ---------------- planter box ----------------
body = cq.Workplane("XY").box(L, W, H).translate((0, W / 2, H / 2))

cavity_h = H - floor_t
cavity_d = W - t - back_t
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * t, cavity_d, cavity_h)
    .translate((0, back_t + cavity_d / 2, floor_t + cavity_h / 2))
)
body = body.cut(cavity)

# ---------------- back plate (30 mm above the rim) ----------------
plate = (
    cq.Workplane("XY")
    .box(L, back_t, H + plate_h)
    .translate((0, back_t / 2, (H + plate_h) / 2))
)
body = body.union(plate)

# ---------------- hook notch in the top edge of the back plate ----------------
# slot cut straight through the plate thickness, open at the top edge,
# 12 mm deep -> deeper than the rail radius (10 mm) so the rail is captured
notch = (
    cq.Workplane("XY")
    .box(notch_w, back_t + 20.0, notch_d + 10.0)
    .translate((0, back_t / 2, H + plate_h - notch_d + (notch_d + 10.0) / 2))
)
body = body.cut(notch)

# ---------------- three 5 mm drain holes in the floor ----------------
drain_y = back_t + cavity_d / 2
drains = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints([(-drain_pitch, drain_y), (0, drain_y), (drain_pitch, drain_y)])
    .circle(drain_d / 2)
    .extrude(floor_t + 2.0)
)
body = body.cut(drains)

# ---------------- soften the rim + plate top edges ----------------
body = body.edges(
    cq.selectors.BoxSelector((-L / 2, 0, H + plate_h), (L / 2, W, H + plate_h + 1))
).chamfer(0.6)

result = body