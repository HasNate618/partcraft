import cadquery as cq

L, W, H, T = 70.0, 30.0, 20.0, 3.0

# --- side profile in the XZ plane, extruded symmetrically about Y = 0
body = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (L, 0), (L, T), (0, H)])
    .close()
    .extrude(W / 2, both=True)
)

# --- soften the thick-end corners (vertical edges at x = 0)
body = body.edges(cq.selectors.BoxSelector((-1, -16, -1), (1, 16, 21))).fillet(5.0)

# --- round the top back edge so a thumb/foot presses comfortably
body = body.edges(cq.selectors.NearestToPointSelector((0.0, 0.0, 20.0))).fillet(4.0)

# --- 10 mm thumb notch scooped across the top (R5 cylinder on the slope)
nx = 25.0
nz = H - (H - T) * nx / L
body = body.cut(
    cq.Workplane("XZ").center(nx, nz).circle(5.0).extrude(W / 2 + 2, both=True)
)

# --- 5 mm lanyard hole through the width at the thick end
body = body.cut(
    cq.Workplane("XZ").center(10.0, 12.0).circle(2.5).extrude(W / 2 + 2, both=True)
)

result = body