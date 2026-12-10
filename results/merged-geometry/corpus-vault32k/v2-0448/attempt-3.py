import math
import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D          = 320.0, 240.0      # width (X), depth (Y)
H_FRONT       = 12.0              # height of the front edge
H_BACK        = 110.0             # height of the back edge
WALL          = 5.0               # shell wall thickness
LIP_H, LIP_T  = 60.0, 8.0         # front lip height / thickness
FIL           = 4.0               # fillet radius on exposed edges
SLOT_W        = 8.0               # slot width  (X)
SLOT_L        = 30.0              # slot length (Y)
N_SLOTS       = 5
SLOT_YC       = 140.0             # slot centre measured up the slope

SLOPE = (H_BACK - H_FRONT) / D
def top_z(y):
    return H_FRONT + SLOPE * y

def _unit(v):
    l = math.hypot(v[0], v[1])
    return (v[0] / l, v[1] / l)

def round_corner(prev_pt, corner, next_pt, r):
    """tangent points + arc midpoint of a 2D round at a polygon corner"""
    a = _unit((prev_pt[0] - corner[0], prev_pt[1] - corner[1]))
    b = _unit((next_pt[0] - corner[0], next_pt[1] - corner[1]))
    theta = math.acos(max(-1.0, min(1.0, a[0] * b[0] + a[1] * b[1])))
    t = r / math.tan(theta / 2.0)
    d = r / math.sin(theta / 2.0)
    bis = _unit((a[0] + b[0], a[1] + b[1]))
    ctr = (corner[0] + d * bis[0], corner[1] + d * bis[1])
    t1 = (corner[0] + t * a[0], corner[1] + t * a[1])
    t2 = (corner[0] + t * b[0], corner[1] + t * b[1])
    m = _unit((corner[0] - ctr[0], corner[1] - ctr[1]))
    mid = (ctr[0] + r * m[0], ctr[1] + r * m[1])
    return t1, mid, t2

# ---------------- side profile (YZ plane: local u = Y, local v = Z) ----------
A = (0.0, 0.0)                       # front bottom
B = (D, 0.0)                         # back bottom
C = (D, H_BACK)                      # back top
Dp = (LIP_T, top_z(LIP_T))           # lip inner face / slope junction (concave)
E = (LIP_T, LIP_H - FIL)             # top of the lip inner face
F = (0.0, LIP_H - FIL)               # top of the front face

tC1, mC, tC2 = round_corner(B, C, Dp, FIL)   # back-top edge
tD1, mD, tD2 = round_corner(C, Dp, E, FIL)   # lip / slope junction (concave)

profile = (
    cq.Workplane("YZ")
    .moveTo(*A)
    .lineTo(*B)
    .lineTo(*tC1)
    .threePointArc(mC, tC2)
    .lineTo(*tD1)
    .threePointArc(mD, tD2)
    .lineTo(*E)
    .threePointArc((LIP_T - FIL, LIP_H), F)  # 4 mm full round lip top
    .lineTo(*A)
    .close()
)

body = profile.extrude(W)

# 4 mm fillets on the six vertical corner edges
body = body.edges("|Z").fillet(FIL)

# ---------------- hollow underside: 5 mm walls, open bottom ----------------
cav = (
    cq.Workplane("YZ")
    .polyline([
        (LIP_T, -2.0),
        (D - WALL, -2.0),
        (D - WALL, top_z(D - WALL) - WALL),
        (LIP_T, top_z(LIP_T) - WALL),
    ])
    .close()
    .extrude(W - 2 * WALL)
    .translate((WALL, 0, 0))
)
body = body.cut(cav)

# ---------------- five 30 x 8 ventilation slots ----------------
pitch = W / N_SLOTS
centres = [(pitch * (i + 0.5), SLOT_YC) for i in range(N_SLOTS)]
body = body.cut(cq.Workplane("XY").pushPoints(centres).box(SLOT_W, SLOT_L, 200))

result = body