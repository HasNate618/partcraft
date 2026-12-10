import cadquery as cq

# ---- parameters (mm) ----
L, W, H = 180.0, 120.0, 35.0      # tray envelope
FLOOR = 4.0                        # floor thickness under the recesses
WALL = 3.0                         # nominal wall thickness
POCK_D = 42.0                      # spice jar recess diameter
PITCH = 55.0                       # centre-to-centre grid spacing
POCK_DEPTH = H - FLOOR             # 31 mm deep blind recesses
NOTCH_W = 20.0                     # finger notch width
NOTCH_D = 8.0                      # finger notch depth from front edge

# ---- base slab ----
tray = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))

# soften the four outer vertical corners
tray = tray.edges("|Z").fillet(6.0)

# ---- 6 circular recesses, 3 (along 180) x 2 (along 120), 55 mm pitch ----
xs = [-PITCH, 0.0, PITCH]          # 3 columns along the length
ys = [-PITCH / 2.0, PITCH / 2.0]   # 2 rows across the width
pts = [(x, y) for x in xs for y in ys]

tray = (
    tray.faces(">Z").workplane()
    .pushPoints(pts)
    .circle(POCK_D / 2.0)
    .cutBlind(-POCK_DEPTH)
)

# ---- 20 mm finger notch in the front edge (cut down to the floor level) ----
notch = (
    cq.Workplane("XY").workplane(offset=FLOOR)
    .center(0, -W / 2.0)
    .rect(NOTCH_W, NOTCH_D, centered=(True, False))
    .extrude(H + 2.0)
)
tray = tray.cut(notch)

result = tray