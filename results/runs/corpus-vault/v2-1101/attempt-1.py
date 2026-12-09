import cadquery as cq
from math import cos, sin, pi

# ---------------- parameters (mm) ----------------
R_GRIP     = 19.0    # grip radius at the lobes -> 38 mm across
N_FLUTE    = 10      # finger flutes
R_FLUTE    = 3.2     # flute cutter radius
H          = 16.0    # overall height

BORE_D     = 6.6     # clearance bore, 1/4"-20 (6.35) / M6 shank
NUT_AF     = 11.3    # 1/4"-20 hex nut pocket, across flats (nut = 11.11)
NUT_DEPTH  = 6.0     # pocket depth (nut = 5.56 thick)
HEAD_D     = 13.5    # counterbore for the existing screw head
HEAD_DEPTH = 3.0     # counterbore depth

R_TOP      = 2.0     # top edge round-over
R_BOT      = 1.2     # bottom edge round-over


def cylinder(x, y, r, z0, h):
    """Vertical cylinder solid, used as a boolean cutter."""
    return cq.Workplane("XY").add(
        cq.Solid.makeCylinder(r, h, cq.Vector(x, y, z0), cq.Vector(0, 0, 1))
    )


# ---------------- grip body ----------------
body = cq.Workplane("XY").circle(R_GRIP).extrude(H)

# finger flutes around the rim
for i in range(N_FLUTE):
    a = 2 * pi * i / N_FLUTE
    body = body.cut(cylinder(R_GRIP * cos(a), R_GRIP * sin(a), R_FLUTE, -1.0, H + 2.0))

# central clearance bore, right through
body = body.cut(cylinder(0, 0, BORE_D / 2, -1.0, H + 2.0))

# hex pocket for a 1/4"-20 nut, open at the bottom
R_hex = (NUT_AF / 2) / cos(pi / 6)
pts = [
    (R_hex * cos(pi / 3 * i + pi / 6), R_hex * sin(pi / 3 * i + pi / 6))
    for i in range(6)
]
nut_pocket = (
    cq.Workplane("XY")
    .polyline(pts + [pts[0]])
    .extrude(NUT_DEPTH + 1.0)
    .translate((0, 0, -1.0))
)
body = body.cut(nut_pocket)

# counterbore for the head of the existing screw
body = body.cut(cylinder(0, 0, HEAD_D / 2, H - HEAD_DEPTH, HEAD_DEPTH + 1.0))

# ---------------- soften the edges ----------------
body = body.faces(">Z").edges().fillet(R_TOP)
body = body.faces("<Z").edges().fillet(R_BOT)

result = body