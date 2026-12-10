import cadquery as cq

# ---- parameters (mm) ----
L  = 60.0    # horizontal leg length (X)
H  = 45.0    # vertical leg height (Z)
W  = 30.0    # bracket width (Y)
T  = 6.0     # flange thickness
D  = 5.5     # clearance hole dia (M5)
GD = 18.0    # gusset leg length along each flange
GT = 6.0     # gusset thickness

# ---- flanges ----
horiz = cq.Workplane("XY").box(L, W, T, centered=(False, False, False))
vert  = cq.Workplane("XY").box(T, W, H, centered=(False, False, False))
body  = horiz.union(vert)

# ---- central gusset (right triangle in the XZ plane, centered in Y) ----
gusset = (
    cq.Workplane("XZ")
    .polyline([(T, T), (T + GD, T), (T, T + GD)])
    .close()
    .extrude(GT)
    .translate((0, W / 2 + GT / 2, 0))
)
body = body.union(gusset)

# ---- two holes through the horizontal leg (vertical axis) ----
for x in (38.0, 50.0):
    pin = cq.Workplane("XY", origin=(x, W / 2, -1.0)).circle(D / 2).extrude(T + 2)
    body = body.cut(pin)

# ---- two holes through the vertical leg (horizontal axis) ----
for z in (27.0, 37.0):
    pin = cq.Workplane("YZ", origin=(-1.0, W / 2, z)).circle(D / 2).extrude(T + 2)
    body = body.cut(pin)

# ---- soften the outer corner edges of the upright leg ----
for corner in ((-0.6, -0.6), (-0.6, W - 0.6)):
    box = (corner[0], corner[1], -0.6), (corner[0] + 1.2, corner[1] + 1.2, H + 0.6)
    body = body.edges(cq.selectors.BoxSelector(box[0], box[1])).fillet(3.0)

# ---- same treatment on the free end of the horizontal leg ----
for corner in ((L - 0.6, -0.6), (L - 0.6, W - 0.6)):
    box = (corner[0], corner[1], -0.6), (corner[0] + 1.2, corner[1] + 1.2, T + 0.6)
    body = body.edges(cq.selectors.BoxSelector(box[0], box[1])).fillet(2.5)

result = body.solids().val() if len(body.solids().vals()) == 1 else body
result = body