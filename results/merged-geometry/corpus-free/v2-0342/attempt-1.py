import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 200.0, 150.0, 52.0   # overall size
T   = 3.5                      # outer wall thickness
DIV = 3.0                      # divider wall thickness
B   = 4.0                      # base thickness
CR  = 10.0                     # outer corner radius (vertical)
PR  = 6.0                      # pocket corner radius (vertical)
DRAIN_D = 4.5                  # drain hole diameter

# ---------------- outer shell ----------------
shell = cq.Workplane("XY").rect(L, W).extrude(H)
shell = shell.edges("|Z").fillet(CR)

# ---------------- compartment pockets ----------------
# (x0, x1, y0, y1) centred coordinates, 3 mm walls between pockets
pockets = [
    (-96.5, -12.0, -71.5,  -1.5),   # big left, lower  - hand fork / gloves
    (-96.5, -12.0,   1.5,  71.5),   # big left, upper  - trowel / dibber
    ( -9.0,  40.0, -71.5,  10.0),   # long middle      - secateurs
    ( -9.0,  40.0,  13.0,  71.5),   # middle upper     - twine ball
    ( 43.0,  96.5, -71.5, -10.0),   # right lower      - plant labels
    ( 43.0,  96.5,  -7.0,  71.5),   # right upper      - seed packets
]

cut = None
for (x0, x1, y0, y1) in pockets:
    p = (cq.Workplane("XY")
         .workplane(offset=B)
         .rect(x1 - x0, y1 - y0)
         .extrude(H - B + 6.0)
         .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, 0)))
    p = p.edges("|Z").fillet(PR)
    cut = p if cut is None else cut.union(p)

tray = shell.cut(cut)

# ---------------- soft rim (breaks all sharp top edges) ----------------
tray = tray.faces(">Z").edges().fillet(1.2)

# ---------------- drainage holes in the base ----------------
drains = None
for (x0, x1, y0, y1) in pockets:
    nx = max(1, int((x1 - x0 - 16.0) // 24.0) + 1)
    ny = max(1, int((y1 - y0 - 16.0) // 24.0) + 1)
    for i in range(nx):
        for j in range(ny):
            x = x0 + (x1 - x0) * (i + 0.5) / nx
            y = y0 + (y1 - y0) * (j + 0.5) / ny
            h = (cq.Workplane("XY")
                 .center(x, y)
                 .circle(DRAIN_D / 2.0)
                 .extrude(B + 4.0)
                 .translate((0, 0, -2.0)))
            drains = h if drains is None else drains.union(h)

tray = tray.cut(drains)

# ---------------- small 45 deg foot chamfer for clean first layer -------
tray = tray.faces("<Z").edges().chamfer(0.8)

result = tray