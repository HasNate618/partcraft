import cadquery as cq
from math import tan, radians

PITCH = 0.75
D_MAJOR, D_MINOR = 22.0, 21.2
R_MAJOR, R_BORE = 11.0, 10.6
R_OUT = 13.0
HEIGHT, TOP_T = 10.0, 2.0

FLANK = tan(radians(30.0))
R_PITCH = (D_MAJOR - 0.6495 * PITCH) / 2.0
W_PITCH = PITCH / 2.0
W_BORE = W_PITCH + 2.0 * FLANK * (R_PITCH - R_BORE)
W_TIP = W_PITCH - 2.0 * FLANK * (R_MAJOR - R_PITCH)

body = cq.Workplane("XY").circle(R_OUT).extrude(HEIGHT)
bore = cq.Workplane("XY").workplane(offset=TOP_T).circle(R_BORE).extrude(HEIGHT - TOP_T + 1.0)
body = body.cut(bore)

Z_START = 2.5
helix = cq.Wire.makeHelix(PITCH, 8.0, R_BORE, center=(0, 0, Z_START))
prof = (
    cq.Workplane("XZ")
    .polyline([
        (R_BORE, Z_START - W_BORE / 2.0),
        (R_BORE, Z_START + W_BORE / 2.0),
        (R_MAJOR, Z_START + W_TIP / 2.0),
        (R_MAJOR, Z_START - W_TIP / 2.0),
    ])
    .close()
)
thread = prof.sweep(helix, isFrenet=True)
body = body.cut(thread)

print("after thread: valid=", body.val().isValid(), "solids=", len(body.solids().vals()))
result = body