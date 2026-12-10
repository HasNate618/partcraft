import cadquery as cq

# --- parameters (mm) ---
W = 240.0        # width across the ramp
L = 130.0        # slope run
H = 16.0         # height at the rug end
T = 1.0          # thin leading lip thickness
G_W = 2.6        # grip groove width along the slope
G_D = 1.2        # grip groove depth
R_CORNER = 12.0  # rear upright corner radius


def top_z(y):
    return T + (H - T) * y / L


groove_ys = [24.0, 40.0, 56.0, 72.0, 88.0, 104.0]

# --- wedge profile in the YZ plane, grooves cut into the top edge ---
pts = [(0.0, 0.0), (L, 0.0), (L, H)]
for y in sorted(groove_ys, reverse=True):
    y1 = y + G_W / 2.0
    y2 = y - G_W / 2.0
    pts.append((y1, top_z(y1)))
    pts.append((y1, top_z(y1) - G_D))
    pts.append((y2, top_z(y2) - G_D))
    pts.append((y2, top_z(y2)))
pts.append((0.0, T))

body = cq.Workplane("YZ").polyline(pts).close().extrude(W)

# round the two rear upright corners only
sel_a = cq.selectors.BoxSelector((-1, L - 0.5, -1), (1, L + 0.5, H + 1))
sel_b = cq.selectors.BoxSelector((W - 1, L - 0.5, -1), (W + 1, L + 0.5, H + 1))
rear_edges = body.edges(sel_a).edges(sel_b)
body = body.fillet(R_CORNER, rear_edges)

result = body