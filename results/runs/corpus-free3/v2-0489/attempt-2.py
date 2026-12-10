import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W = 120.0          # width of the stand (Y)
D = 78.0           # depth  (X) : front face at x=0, back face at x=D
H = 92.0           # overall height (Z)
theta = math.radians(65.0)   # back-rest angle measured from the bed
tt = math.tan(theta)

Sx, Sz = 28.0, 24.0          # bottom of the angled rest surface / back of the shelf
xr = Sx + (H - Sz) / tt      # where the rest surface meets the top
Fx = 8.0                     # front lip inner face (shelf depth = Sx - Fx)
Lz = 42.0                    # top of the front lip
wall = 4.0                   # shell wall thickness

# ---------------- outer body profile in XZ ----------------
outer = [(0, 0), (D, 0), (D, H), (xr, H), (Sx, Sz), (Fx, Sz), (Fx, Lz), (0, Lz)]

body = (
    cq.Workplane("XZ")
    .polyline(outer)
    .close()
    .extrude(W / 2.0, both=True)
)

# ---------------- hollow core (open at the bottom) ----------------
nx, nz = -math.sin(theta), math.cos(theta)     # outward normal of rest surface
cx0 = Sx - wall * nx                            # ceiling line passes through here
cz0 = Sz - wall * nz
xback = D - wall
xtop = cx0 + (H - wall - cz0) / tt
zb = -2.0
xbot = cx0 + (zb - cz0) / tt

cav = [(xbot, zb), (xback, zb), (xback, H - wall), (xtop, H - wall)]

cavity = (
    cq.Workplane("XZ")
    .polyline(cav)
    .close()
    .extrude(W / 2.0 - wall, both=True)
)

# ---------------- charging-cable notch through the lip ----------------
notch = (
    cq.Workplane("XY")
    .box(17, 12, 26, centered=(True, True, True))
    .translate((7.0, 0.0, 36.0))
)

part = body.cut(cavity).cut(notch)

# soften the back-top edge and the two front vertical corners
part = part.edges(cq.selectors.BoxSelector((D - 1, -W / 2, H - 1), (D + 1, W / 2, H + 1))).fillet(8.0)
part = part.edges(cq.selectors.BoxSelector((-1, -W / 2 - 1, -1), (1, -W / 2 + 1, Lz + 1))).fillet(6.0)
part = part.edges(cq.selectors.BoxSelector((-1, W / 2 - 1, -1), (1, W / 2 + 1, Lz + 1))).fillet(6.0)

result = part