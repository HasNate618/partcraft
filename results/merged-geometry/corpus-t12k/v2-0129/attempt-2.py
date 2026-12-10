import cadquery as cq

# ---- Brush rest: grooved cradle tray -------------------------------------
L = 165.0      # along X (brush length direction)
W = 80.0       # along Y (width of the tray)
H = 18.0       # total height

# (y position, groove radius) - graded to suit typical round brush handles
GROOVES = [(-26.0, 5.2), (-13.0, 4.6), (0.0, 4.0), (13.0, 3.5), (26.0, 3.0)]

body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(12.0)
    .faces("<Z").edges().fillet(4.0)
    .faces(">Z").edges().fillet(2.5)
)

# groove cutters: half-cylinders with axis along X, centred on the top plane
cutters = []
for y, r in GROOVES:
    c = (
        cq.Workplane("YZ")           # local x = global Y, local y = global Z, normal = +X
        .center(y, H)
        .circle(r)
        .extrude(L, both=True)
    )
    cutters.append(c)

part = body
for c in cutters:
    part = part.cut(c)

result = part