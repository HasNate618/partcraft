import cadquery as cq

# --- Wedge doorstop with carpet-gripping underside ---
# Dimensions (mm):
L, W_thick, W_thin = 100.0, 52.0, 46.0   # length, width at thick end, width at thin end
H, h = 40.0, 3.0                          # height at thick end, tip height at thin end
groove_pitch, groove_depth, groove_half = 5.0, 1.2, 1.6  # bottom grip grooves
hole_d, hole_x, hole_z = 8.0, 88.0, 24.0  # rope/hang hole near thick end

# Wedge body: loft between thin-end and thick-end rectangles (slightly tapered sides)
result = (
    cq.Workplane("YZ")
    .center(0, h / 2).rect(W_thin, h)
    .workplane(offset=L).center(0, H / 2).rect(W_thick, H)
    .loft(ruled=True)
)

# Round the tall thick-end top edge (safe, easy to grab)
result = result.edges(cq.selectors.NearestToPointSelector((L, 0, H))).fillet(4.0)

# Soften the thin tip so it slides under the door easily
result = result.edges(cq.selectors.NearestToPointSelector((0, 0, h))).fillet(0.8)

# Transverse V-grooves cut into the underside: teeth bite into carpet fibres
# so the stop cannot creep out when the door pushes along the length.
cut = None
x = 8.0
while x <= 92.0:
    g = (
        cq.Workplane("XZ")
        .moveTo(x - groove_half, -0.6)
        .lineTo(x + groove_half, -0.6)
        .lineTo(x, groove_depth)
        .close()
        .extrude(60, both=True)
    )
    cut = g if cut is None else cut.union(g)
    x += groove_pitch
result = result.cut(cut)

# Hanging / finger hole through the thick end
hole = (
    cq.Workplane("XZ")
    .moveTo(hole_x, hole_z).circle(hole_d / 2)
    .extrude(60, both=True)
)
result = result.cut(hole)

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)