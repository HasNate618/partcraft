import cadquery as cq
from math import sqrt
from cadquery.selectors import NearestToPointSelector

# ---------------- parameters (mm) ----------------
OD = 25.0                 # outside diameter of the flanges
WIDTH = 12.0              # overall width
GROOVE_DEPTH = 2.0        # U-groove depth
BORE_D = 4.0              # shaft bore
FLANGE_W = 3.0            # axial width of each flange
GROOVE_R = 1.5            # U-groove bottom radius
RIM_R = 0.5               # outer rim round
CHAM = 0.5                # bore chamfer

R_OUT = OD / 2.0                        # 12.5
R_GROOVE = R_OUT - GROOVE_DEPTH         # 10.5
R_BORE = BORE_D / 2.0                   # 2.0
Z_G0 = FLANGE_W                         # 3.0
Z_G1 = WIDTH - FLANGE_W                 # 9.0

# ---------------- solid ----------------
# 1) full cylinder, axis = Z, z from 0 to 12
body = cq.Workplane("XY").circle(R_OUT).extrude(WIDTH)

# 2) U-groove: annular cut in the middle (leaves a 3 mm flange on each face)
body = body.cut(
    cq.Workplane("XY")
    .workplane(offset=Z_G0)
    .circle(R_GROOVE)
    .extrude(Z_G1 - Z_G0)
)

# 3) shaft bore
body = body.cut(cq.Workplane("XY").circle(R_BORE).extrude(WIDTH))


def near(x, y, z):
    return NearestToPointSelector((x, y, z))


# 4) round the two inside corners of the groove -> U profile
for z in (Z_G0, Z_G1):
    p = R_GROOVE / sqrt(2.0)
    body = body.edges(near(p, p, z)).fillet(GROOVE_R)

# 5) round the outer rim edges
for z in (0.0, WIDTH):
    p = R_OUT / sqrt(2.0)
    body = body.edges(near(p, p, z)).fillet(RIM_R)

# 6) chamfer both bore ends
for z in (0.0, WIDTH):
    p = R_BORE / sqrt(2.0)
    body = body.edges(near(p, p, z)).chamfer(CHAM)

result = body