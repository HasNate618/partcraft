import cadquery as cq

# ---------------- parameters (mm) ----------------
L      = 200.0   # X size (drawer width direction)
W      = 160.0   # Y size (drawer depth direction)
H      = 45.0    # overall height
T      = 2.0     # divider / outer wall thickness
FLOOR  = 1.6     # bottom thickness (keeps the tray self-contained)
R_OUT  = 8.0     # outer vertical corner radius
R_IN   = 5.0     # pocket corner radius
CH     = 0.5     # top rim chamfer

# inner usable region
ix0, ix1 = -L/2 + T, L/2 - T
iy0, iy1 = -W/2 + T, W/2 - T

# divider centre lines
xd1, xd2 = -30.0, 34.0
yd       =  0.0

# compartment rectangles (x0, y0, x1, y1) - T gap between neighbours
pockets = [
    (ix0,        iy0,       xd1 - T/2, iy1),        # large bin, 67 x 156
    (xd1 + T/2,  iy0,       xd2 - T/2, yd - T/2),   # small bins 62 x 77
    (xd1 + T/2,  yd + T/2,  xd2 - T/2, iy1),
    (xd2 + T/2,  iy0,       ix1,       yd - T/2),
    (xd2 + T/2,  yd + T/2,  ix1,       iy1),
]

# ---------------- outer body ----------------
body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# ---------------- compartments ----------------
for (x0, y0, x1, y1) in pockets:
    w, d = x1 - x0, y1 - y0
    pocket = (
        cq.Workplane("XY")
        .workplane(offset=FLOOR)
        .center((x0 + x1) / 2.0, (y0 + y1) / 2.0)
        .rect(w, d)
        .extrude(H)
    )
    pocket = pocket.edges("|Z").fillet(min(R_IN, w/2.0 - 0.1, d/2.0 - 0.1))
    body = body.cut(pocket)

# ---------------- soft top rim ----------------
result = body.faces(">Z").edges().chamfer(CH)

cq.exporters.export(result, "drawer_divider.step")