import cadquery as cq

# ---------------------------------------------------------------
# Little desk easel for a phone (selfie / hands-free stand)
# Side profile is drawn in the XZ workplane (x = depth, z = height)
# and extruded across the width (Y).
# ---------------------------------------------------------------

W = 90.0            # overall width (fits any phone up to ~80 mm wide)

# Side profile, walking the outline:
#   base plate 6 mm thick, leaning back rest at 20 deg from vertical,
#   14 mm tall front lip, valley floor where the phone's bottom edge sits.
pts = [
    (-45.0,   0.0),   # base, back bottom
    ( 42.0,   0.0),   # base, front bottom
    ( 42.0,  20.0),   # front lip, top outer
    ( 30.0,  20.0),   # front lip, top inner
    ( 30.0,   6.0),   # front lip, inner foot
    ( 20.0,   6.0),   # valley floor / crease with the leaning rest
    (-14.2, 100.0),   # top of the leaning rest face
    (-24.84, 100.0),  # top face, back edge
    (  9.36,  6.0),   # back face meets the base
    (-45.0,   6.0),   # base, top back
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(W / 2.0, both=True)
)

# Charging-cable relief: open channel through the middle of the valley
# floor and through the front lip, so a plugged-in cable can run out
# the front without lifting the phone off its seat.
notch = (
    cq.Workplane("XY")
    .box(23.0, 24.0, 26.0)          # x 20..43, y -12..12, z -3..23
    .translate((31.5, 0.0, 10.0))
)

body = body.cut(notch)

# soften the top of the back rest
body = body.faces(">Z").edges().fillet(2.5)

# soften the top edges of the front lip (two segments after the notch)
lip_top = cq.selectors.BoxSelector((-46, -46, 19.0), (44, 46, 21.0))
body = body.edges(lip_top).fillet(2.0)

# round the outer back corners of the base for a nicer footprint
body = body.edges("|Z and <X").fillet(4.0)

result = body