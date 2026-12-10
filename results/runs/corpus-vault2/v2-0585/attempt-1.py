import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 170.0, 84.0, 18.0      # desk caddy footprint / height
CORNER_R = 14.0                  # rounded outer corners
CHAN_R = 9.0                     # pen channel radius (holds pens up to ~18 mm dia)
CHAN_Y = (-26.0, 0.0, 26.0)      # three parallel channels across the width
END_WALL = 10.0                  # solid material left at each end of the channels
TOP_FILLET = 2.5                 # edge softening on every top edge

# ---------------- outer body ----------------
body = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z")
    .fillet(CORNER_R)
)

# ---------------- three pen channels ----------------
# Half-round grooves cut with the cylinder axis exactly on the top face,
# so every groove surface faces upward: no supports, no overhangs.
chan_len = L - 2.0 * END_WALL
for y in CHAN_Y:
    cutter = (
        cq.Workplane("YZ")
        .workplane(offset=-chan_len / 2.0)
        .center(y, H)
        .circle(CHAN_R)
        .extrude(chan_len)
    )
    body = body.cut(cutter)

# ---------------- soften all top edges (rim, ridges, groove mouths, end walls) ----
body = body.edges(">Z").fillet(TOP_FILLET)

result = body