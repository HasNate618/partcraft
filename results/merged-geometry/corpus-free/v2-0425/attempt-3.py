import cadquery as cq

# iPad / tablet video-call stand.
# X = depth (front is low X), Y = width (centred), Z = height.
WIDTH = 170.0
BASE_H = 8.0
BASE_BACK_X = 135.0
LIP_X = 30.0
LIP_INNER_X = 44.0
LIP_TOP_Z = 35.0
BRACE_FACE_BOTTOM_X = 57.0
BRACE_FACE_TOP_X = 108.0
BRACE_BACK_BOTTOM_X = 67.0
BRACE_BACK_TOP_X = 118.0
TOP_Z = 165.0

# Side profile in the XZ plane, extruded across the width.
profile = [
    (LIP_X, 0.0),
    (BASE_BACK_X, 0.0),
    (BASE_BACK_X, BASE_H),
    (BRACE_BACK_BOTTOM_X, BASE_H),
    (BRACE_BACK_TOP_X, TOP_Z),
    (BRACE_FACE_TOP_X, TOP_Z),
    (BRACE_FACE_BOTTOM_X, BASE_H),
    (LIP_INNER_X, BASE_H),
    (LIP_INNER_X, LIP_TOP_Z),
    (LIP_X, LIP_TOP_Z),
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .extrude(WIDTH)
    .translate((0, WIDTH / 2.0, 0))
)

# Central charging-cable relief cut through the lip and base.
cable = cq.Workplane("XY").box(30, 24, 50).translate((44, 0, 12))
body = body.cut(cable)

# Slightly soften the two top edges of the rear support.
body = body.faces(">Z").edges("|Y").chamfer(1.5)

result = body.clean()