import cadquery as cq
from math import tan, radians, cos

# ---------------- parameters (mm) ----------------
W      = 300.0                 # overall width  (X)
D      = 200.0                 # overall depth  (Y, front = 0)
ANG    = 20.0                  # incline angle from horizontal
S      = tan(radians(ANG))
CS     = cos(radians(ANG))
Z0     = 10.0                  # height of incline plane at Y = 0
LIP_Y  = 5.0                   # front lip wall thickness
LIP_TOP= 28.0                  # front lip top height
T      = 3.0                   # wall thickness
BASE_T = 3.0                   # base plate thickness

H_BACK = Z0 + S * D            # top of the back edge

def zceil(y):
    """underside of the inclined plate at station y"""
    return Z0 + S * y - T / CS

# ---------------- outer wedge profile (Y,Z) ----------------
outer_pts = [
    (0.0, 0.0),
    (D,   0.0),
    (D,   H_BACK),
    (LIP_Y, Z0 + S * LIP_Y),
    (LIP_Y, LIP_TOP),
    (0.0, LIP_TOP),
]

# ---------------- inner cavity profile (Y,Z) ----------------
YC1 = D + 15.0                 # run cavity out through the open back
cav_pts = [
    (LIP_Y, BASE_T),
    (YC1,   BASE_T),
    (YC1,   zceil(YC1)),
    (LIP_Y, zceil(LIP_Y)),
]

body = (
    cq.Workplane("YZ").polyline(outer_pts).close().extrude(W)
    .cut(
        cq.Workplane("YZ").workplane(offset=T)
        .polyline(cav_pts).close().extrude(W - 2 * T)
    )
)

# ---------------- central stiffening rib ----------------
rib_pts = [
    (LIP_Y, BASE_T),
    (D,     BASE_T),
    (D,     zceil(D)),
    (LIP_Y, zceil(LIP_Y)),
]
rib = (
    cq.Workplane("YZ").workplane(offset=W / 2 - 1.2)
    .polyline(rib_pts).close().extrude(2.4)
)

result = body.union(rib).clean()