import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 130.0, 90.0, 20.0      # outer footprint, overall height
wall = 3.5                       # wall thickness
cr = 8.0                         # outer vertical corner radius
floor_f, floor_b = 4.0, 10.0     # inner floor height at front (-Y) / back (+Y)
rib_top = 13.0                   # top of the soap support ribs
rib_w = 7.0                      # rib width
rib_len_y = 79.0                 # rib length (leaves 2 mm gap to front/back walls)
n_rib = 8
notch_w = 5.5                    # front drain notch width
notch_z0, notch_z1 = 3.6, 9.0    # drain notch vertical extent

inner_L, inner_W = L - 2 * wall, W - 2 * wall


def zf(y):
    """inner floor height at station y (front is -Y, lowest)."""
    return floor_f + (floor_b - floor_f) * (y + W / 2.0) / W


# ---------------- outer body ----------------
body = cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(cr)

# ---------------- inner cavity walls ----------------
inner = (
    cq.Workplane("XY")
    .rect(inner_L, inner_W)
    .extrude(H + 10)
    .edges("|Z")
    .fillet(cr - wall)
    .translate((0, 0, -5))
)

# ---------------- sloped floor (drains to the front) ----------------
y1, y2 = -W / 2.0 - 6, W / 2.0 + 6
slope = (
    cq.Workplane("YZ")
    .polyline([(y1, zf(y1)), (y2, zf(y2)), (y2, H + 10), (y1, H + 10)])
    .close()
    .extrude(L + 40)
    .translate((-(L + 40) / 2.0, 0, 0))
)

part = body.cut(inner.intersect(slope))

# ---------------- soap support ribs (tops level, water runs between) ----------------
g = (inner_L - n_rib * rib_w) / (n_rib - 1)     # clear gap between ribs

for i in range(n_rib):
    xc = -inner_L / 2.0 + i * (rib_w + g) + rib_w / 2.0
    r = (
        cq.Workplane("XY")
        .box(rib_w, rib_len_y, rib_top, centered=(True, True, False))
        .translate((xc, 0, 0))
    )
    part = part.union(r)

# ---------------- front drain notches, centred on each channel ----------------
notch_len_y = 9.0
for k in range(n_rib - 1):
    xc = -inner_L / 2.0 + rib_w + k * (rib_w + g) + g / 2.0
    n = (
        cq.Workplane("XY")
        .box(notch_w, notch_len_y, notch_z1 - notch_z0, centered=(True, True, False))
        .translate((xc, -(W / 2.0) - 5.0 + notch_len_y / 2.0, notch_z0))
    )
    part = part.cut(n)

# ---------------- soften the rim ----------------
part = part.edges(cq.selectors.BoxSelector((-200, -200, 19.98), (200, 200, 20.02))).fillet(1.5)

result = part