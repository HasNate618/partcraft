import cadquery as cq

L = 220.0      # overall length (X)
W = 150.0      # overall width (Y)
H = 100.0      # tub height
T = 3.0        # wall / floor thickness
R = 14.0       # corner radius
DIV_T = 8.0    # divider / handle plate thickness
TOP = 155.0    # top of handle

# --- main tub: rounded box, open top with 3 mm wall and floor
body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(R)
    .faces(">Z").shell(-T)
)

# --- central divider that continues upward into the carrying handle
plate = (
    cq.Workplane("XY")
    .box(DIV_T, W - 2.0, TOP, centered=(True, True, False))
)

# grip hole: parallel sides closed by a self-supporting arch (no bridging)
grip = (
    cq.Workplane("YZ")
    .center(0, 109)
    .rect(64, 8)
    .center(0, 4)
    .circle(32)
    .extrude(20, both=True)
)
plate = plate.cut(grip)

caddy = body.union(plate)

# --- drainage holes in both bay floors
drain_pts = [(-90, 40), (-90, -40), (-20, 40), (-20, -40),
             (20, 40), (20, -40), (90, 40), (90, -40)]
drains = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints(drain_pts)
    .circle(3.0)
    .extrude(T + 2.0)
)
caddy = caddy.cut(drains)

result = caddy