import cadquery as cq
import math

# ---------------------------------------------------------------
# Snap-on rod clamp with quick-release lever tab
#   - grips a Ø20 mm rod (bore axis = Z)
#   - C-ring body, mouth opens toward +X
#   - screw-mount flange on the left
#   - radial release lever / tab on the upper jaw
# ---------------------------------------------------------------

T     = 12.0     # plate thickness (Z) - print flat on the bed
R_IN  = 10.0     # bore radius  -> Ø20 rod
R_OUT = 14.5     # ring outer radius (4.5 mm wall)
HALF  = 67.0     # mouth half angle (deg); throat = 2*R_IN*sin(HALF)


def sector(r_in, r_out, a0, a1, h=T):
    """Solid prism of an annular sector, angles in degrees, CCW a0 -> a1."""
    a0r, a1r = math.radians(a0), math.radians(a1)
    n = max(16, int(abs(a1 - a0) / 2.0))
    pts = []
    for i in range(n + 1):                      # outer arc a0 -> a1
        a = a0r + (a1r - a0r) * i / n
        pts.append((r_out * math.cos(a), r_out * math.sin(a)))
    for i in range(n + 1):                      # inner arc a1 -> a0
        a = a1r + (a0r - a1r) * i / n
        pts.append((r_in * math.cos(a), r_in * math.sin(a)))
    return cq.Workplane("XY").polyline(pts).close().extrude(h)


# spring ring (226 deg arc, mouth 134 deg wide facing +X)
ring = sector(R_IN, R_OUT, HALF, 360.0 - HALF)

# quick-release lever tab: radial fin fused into the upper jaw
tab = sector(13.0, 28.0, 62.0, 84.0)

# mounting flange (left), overlaps the back of the ring
flange = cq.Workplane("XY").box(32, 30, T).translate((-30.0, 0.0, T / 2.0))

body = ring.union(tab).union(flange)

# rounded lead-in on the two inner jaw tips (eases snapping the rod in)
body = (body.edges("|Z")
        .edges(cq.selectors.BoxSelector((2.0, 7.0, -1.0), (6.5, 11.5, 13.0)))
        .fillet(1.5))
body = (body.edges("|Z")
        .edges(cq.selectors.BoxSelector((2.0, -11.5, -1.0), (6.5, -7.0, 13.0)))
        .fillet(1.5))

# two Ø4.5 screw holes through the flange
for y in (8.0, -8.0):
    hole = (cq.Workplane("XY").center(-38.0, y)
            .circle(2.25).extrude(20.0).translate((0, 0, -4.0)))
    body = body.cut(hole)

result = body