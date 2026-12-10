import cadquery as cq

# ---- Paintbrush rest: grooved cradle tray --------------------------------
# Brushes lie along X in shallow half-cylinder grooves, so they cannot roll.
L = 165.0      # along X (brush length direction)
W = 80.0       # along Y (width)
H = 18.0       # total height

# (y position, groove radius) - graded to suit common round brush handles
GROOVES = [(-26.0, 5.2), (-13.0, 4.6), (0.0, 4.0), (13.0, 3.5), (26.0, 3.0)]

body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(12.0)          # soft plan corners
    .faces("<Z").edges().fillet(4.0)   # bottom break so it sits clean on the table
    .faces(">Z").edges().fillet(2.5)   # rounded top rim
)

# groove cutters: half-cylinders, axis along X, centred on the top plane
part = body
for y, r in GROOVES:
    cutter = (
        cq.Workplane("YZ")             # local x = global Y, local y = global Z, normal +X
        .center(y, H)
        .circle(r)
        .extrude(L, both=True)
    )
    part = part.cut(cutter)

result = part