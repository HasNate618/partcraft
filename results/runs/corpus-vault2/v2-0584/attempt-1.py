import cadquery as cq

# ---------------- parameters (mm)
L, W, H = 240.0, 150.0, 130.0   # tub outer length (X), width (Y), height (Z)
t = 3.0                          # side wall thickness
floor_t = 3.5                    # floor thickness
r_out = 14.0                     # outer vertical corner radius
r_bot = 4.0                      # bottom perimeter fillet
r_rim = 1.0                      # softened rim

div_t = 4.0                      # central carrying wall thickness
div_rise = 78.0                  # handle rise above the rim
grip_w = 104.0                   # grip opening overall width
grip_h = 42.0                    # grip opening height
grip_z = 165.0                   # grip opening centre height

sub_t = 3.0                      # sub-divider thickness
sub_h = 100.0                    # sub-divider height
sub_x = 78.0                     # sub-divider position

drain_d = 8.0                    # drain hole diameter

# ---------------- tub shell
body = cq.Workplane("XY").rect(L, W).extrude(H)
body = body.edges("|Z").fillet(r_out)
body = body.faces("<Z").edges().fillet(r_bot)

cavity = (
    cq.Workplane("XY")
    .workplane(offset=floor_t)
    .rect(L - 2 * t, W - 2 * t)
    .extrude(H)
    .edges("|Z")
    .fillet(r_out - t)
)
body = body.cut(cavity)
body = body.faces(">Z").edges().fillet(r_rim)

# ---------------- central carrying wall
handle = (
    cq.Workplane("XY")
    .workplane(offset=floor_t)
    .rect(div_t, W)
    .extrude(H - floor_t + div_rise)
)

# hand grip: stadium-shaped through slot
half_straight = (grip_w - grip_h) / 2.0
grip = (
    cq.Workplane("YZ")
    .center(0, grip_z)
    .rect(grip_w - grip_h, grip_h)
    .extrude(div_t + 10.0, both=True)
)
for s in (-1, 1):
    grip = grip.union(
        cq.Workplane("YZ")
        .center(s * half_straight, grip_z)
        .circle(grip_h / 2.0)
        .extrude(div_t + 10.0, both=True)
    )
handle = handle.cut(grip)

result = body.union(handle)

# ---------------- sub dividers (sponge / cloth slots at both ends)
for sx in (-1, 1):
    result = result.union(
        cq.Workplane("XY")
        .workplane(offset=floor_t)
        .center(sx * sub_x, 0)
        .rect(sub_t, W)
        .extrude(sub_h)
    )

# ---------------- drain holes in the floor
drain_pts = [
    (sx * x, y) for sx in (-1, 1) for x in (105.0, 45.0) for y in (-45.0, 0.0, 45.0)
]
result = result.cut(
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints(drain_pts)
    .circle(drain_d / 2.0)
    .extrude(floor_t + 2.0)
)

# ---------------- round over the grip top edge
result = result.edges(">Z").fillet(1.8)