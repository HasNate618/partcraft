import cadquery as cq
from math import sin, cos, radians

# ---------------- parameters (mm) ----------------
BASE_W, BASE_D, BASE_T = 100.0, 85.0, 6.0
CORNER_R = 10.0
LIP_H, LIP_D = 20.0, 8.0          # front lip height / depth
TILT     = 20.0                   # lean-back angle from vertical
PLATE_T  = 10.0                   # back plate thickness
PLATE_W  = 88.0                   # back plate width
PLATE_H  = 120.0                  # back plate top height above bed
GAP      = 11.5                   # lip inner face -> back plate bottom (8.6 device + clearance)

t = radians(TILT)
ux, uz = sin(t), cos(t)           # up-slope direction along the back plate
nx, nz = cos(t), -sin(t)          # outward normal of the plate rear face

YF = -BASE_D / 2.0                # front edge of base
y_lip = YF + LIP_D                # lip inner face
yB = y_lip + GAP                  # bottom edge of plate front face

P1  = (yB, BASE_T)                                     # front-face bottom
P2  = (P1[0] + (PLATE_H - BASE_T) / uz * ux, PLATE_H)  # front-face top
P1b = (P1[0] + PLATE_T * nx, P1[1] + PLATE_T * nz)     # rear-face bottom
P2b = (P2[0] + PLATE_T * nx, P2[1] + PLATE_T * nz)     # rear-face top

# ---------------- rounded footprint sketch ----------------
sk = cq.Sketch().rect(BASE_W, BASE_D).vertices().fillet(CORNER_R)

# ---------------- base plate ----------------
base = cq.Workplane("XY").placeSketch(sk).extrude(BASE_T)

# ---------------- front lip ----------------
lip_full = cq.Workplane("XY").placeSketch(sk).extrude(LIP_H)
limiter = (
    cq.Workplane("XY")
    .box(BASE_W + 50, BASE_D + 50, 200, centered=(True, True, False))
    .translate((0, y_lip + (BASE_D + 50) / 2, 0))
)
lip = lip_full.intersect(limiter)

# ---------------- back rest plate ----------------
plate = (
    cq.Workplane("YZ")
    .polyline([P1, P2, P2b, P1b])
    .close()
    .extrude(PLATE_W / 2, both=True)
)
top_edges = cq.selectors.BoxSelector((-BASE_W, -BASE_D, PLATE_H - 6), (BASE_W, BASE_D, PLATE_H + 4))
plate = plate.edges(top_edges).fillet(3.0)

# ---------------- rear gusset ribs ----------------
zC = 62.0
yC = P1b[0] + (zC - P1b[1]) / uz * ux      # point on plate rear face at zC
A = (P1b[0] - 1.0, BASE_T)   # starts inside the plate so the rib hugs it
B = (BASE_D / 2 - 5.0, BASE_T)
C = (yC - 2.0, zC + 1.0)

def make_rib(x0, x1):
    r = cq.Workplane("YZ").polyline([A, B, C]).close().extrude(x1 - x0)
    return r.translate((x0, 0, 0))

rib_r = make_rib(24.0, 32.0)
rib_l = make_rib(-32.0, -24.0)

result = base.union(lip).union(plate).union(rib_r).union(rib_l)