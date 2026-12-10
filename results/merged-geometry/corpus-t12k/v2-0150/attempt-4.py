import cadquery as cq

# ---------------------------------------------------------------------------
# Wind-proof wheelie-bin lid clip (single piece, spring C-clamp)
#
# Coordinate frame used for the 2D profile:
#   +X = rearward (into the bin), Y = up, profile extruded +Z by the clip width
#   Y = 0 is the underside of the top jaw  -> i.e. the lid's top surface
#   X = -14 is the inner face of the front spine -> the lid's front edge
# ---------------------------------------------------------------------------
W = 45.0   # clip width (front edge direction)
T = 4.0    # wall thickness

pts = [
    (30, 4),        # top jaw, rear top corner
    (30, 16),       # rear lift tab, tip
    (26, 16),       # lift tab, tip front
    (20, 4),        # 45 deg gusset back down to the top jaw
    (-18, 4),       # top jaw, front top corner
    (-18, -17),     # outer front spine face, down (rim front hook)
    (-16, -20),     # chamfer into the lower jaw
    (6, -20),       # lower jaw underside (hooks under the bin rim)
    (6, -16),       # lower jaw rear face
    (-15, -16),     # lower jaw top face (presses up on the rim underside)
    (-15, 0),       # inner front spine face, up (against the lid front skirt)
    (30, 0),        # top jaw underside (rests on the lid top)
]

part = (
    cq.Workplane("XY")
    .polyline(pts)
    .close()
    .extrude(W)
)

# edge breaks on the vertical (as-printed) corners: lead-in for the bin rim,
# and soften the finger-tab and the jaw edges
def _break(wp, pt, d):
    return (
        wp.edges("|Z")
        .edges(cq.NearestToPointSelector((pt[0], pt[1], W / 2.0)))
        .chamfer(d)
    )

part = _break(part, (6, -16), 1.5)    # mouth lead-in
part = _break(part, (-15, -20), 1.0)  # lower jaw nose
part = _break(part, (30, 0), 0.8)     # top jaw rear edge onto the lid
part = _break(part, (30, 16), 1.0)    # tab tip
part = _break(part, (26, 16), 1.0)    # tab tip
part = _break(part, (20, 4), 0.8)     # gusset root
part = _break(part, (30, 4), 0.8)     # rear top corner
part = _break(part, (-18, 4), 1.0)    # front top corner

result = part