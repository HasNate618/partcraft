import cadquery as cq

L = 100.0   # overall length (thin tip -> thick handle)
W = 34.0    # width
H = 38.0    # thick-end height

# Staircase profile in the XZ plane: tall handle end at x=0, thin tip at x=L.
pts = [
    (0.0, 0.0),
    (L, 0.0),
    (L, 6.0),
    (78.0, 6.0),
    (78.0, 14.0),
    (58.0, 14.0),
    (58.0, 22.0),
    (38.0, 22.0),
    (38.0, 30.0),
    (18.0, 30.0),
    (18.0, H),
    (0.0, H),
]

body = cq.Workplane("XZ").polyline(pts).close().extrude(W / 2.0, both=True)

# soften the longitudinal edges so it doesn't chew up the frame / fingers
body = body.edges("|Y").fillet(1.5)

# lanyard / tie-off hole through the handle
body = body.cut(
    cq.Workplane("XZ").center(10.0, 27.0).circle(4.0).extrude(W, both=True)
)

result = body