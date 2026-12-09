import cadquery as cq
from math import cos, sin, pi, sqrt

# ---------------- parameters (mm) ----------------
R_GRIP     = 19.0    # grip radius at the lobes -> 38 mm across
N_FLUTE    = 10      # finger flutes
R_FLUTE    = 3.2     # flute cutter radius
H          = 16.0    # overall height

BORE_D     = 6.6     # clearance bore for a 1/4"-20 (6.35) / M6 shank
NUT_AF     = 11.3    # 1/4"-20 hex nut pocket, across flats (nut = 11.11)
NUT_DEPTH  = 6.0     # pocket depth (nut is 5.56 thick)
HEAD_D     = 13.5    # counterbore for the head of the existing screw
HEAD_DEPTH = 3.0     # counterbore depth

R_TOP      = 2.0     # top edge round-over
R_BOT      = 1.2     # bottom edge round-over


def cylinder(x, y, r, z0, h):
    """Vertical cylinder solid, used as a boolean cutter."""
    return cq.Workplane("XY").add(
        cq.Solid.makeCylinder(r, h, cq.Vector(x, y, z0), cq.Vector(0, 0, 1))
    )


def hex_prism(af, h, z0):
    """Regular hexagonal prism (across-flats `af`, height h, base at z0)."""
    R = (af / 2.0) / cos(pi / 6.0)                 # circumradius
    area = (sqrt(3.0) / 2.0) * af ** 2             # hexagon area
    P = [(R * cos(pi / 3 * i + pi / 6), R * sin(pi / 3 * i + pi / 6)) for i in range(6)]

    # primary: plain 2D sketch
    try:
        wp = cq.Workplane("XY", origin=(0, 0, z0)).moveTo(P[0][0], P[0][1])
        for p in P[1:]:
            wp = wp.lineTo(p[0], p[1])
        solid = wp.close().extrude(h)
        if abs(solid.val().Volume() - area * h) < 1.0:
            return solid
    except Exception:
        pass

    # fallback: hexagon = intersection of three 60 deg slabs
    slabs = []
    for ang in (0.0, 60.0, 120.0):
        b = cq.Solid.makeBox(2 * R, af, h, cq.Vector(-R, -af / 2.0, z0), cq.Vector(0, 0, 1))
        slabs.append(b.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang))
    return cq.Workplane("XY").add(slabs[0].intersect(slabs[1]).intersect(slabs[2]))


# ---------------- fluted grip body ----------------
body = cq.Workplane("XY").circle(R_GRIP).extrude(H)
for i in range(N_FLUTE):
    a = 2 * pi * i / N_FLUTE
    body = body.cut(cylinder(R_GRIP * cos(a), R_GRIP * sin(a), R_FLUTE, -1.0, H + 2.0))

# central clearance bore, right through
body = body.cut(cylinder(0, 0, BORE_D / 2.0, -1.0, H + 2.0))

# hex pocket for a 1/4"-20 nut, open at the bottom
body = body.cut(hex_prism(NUT_AF, NUT_DEPTH + 0.5, -0.5))

# counterbore for the head of the existing screw
body = body.cut(cylinder(0, 0, HEAD_D / 2.0, H - HEAD_DEPTH, HEAD_DEPTH + 1.0))

# ---------------- soften the edges ----------------
for r in (R_TOP, 1.2):
    try:
        body = body.faces(">Z").edges().fillet(r)
        break
    except Exception:
        continue
for r in (R_BOT, 0.8):
    try:
        body = body.faces("<Z").edges().fillet(r)
        break
    except Exception:
        continue

result = body