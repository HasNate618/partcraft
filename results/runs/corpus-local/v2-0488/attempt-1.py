import cadquery as cq
from math import sin, cos, tan, radians

# ---------------- parameters (mm) ----------------
BASE_W, BASE_D, BASE_T = 100.0, 85.0, 6.0
CORNER_R = 10.0
LIP_H, LIP_D = 20.0, 8.0          # front lip: height, depth
TILT     = 20.0                   # lean-back angle from vertical
PLATE_T  = 10.0                   # back plate thickness
PLATE_W  = 88.0                   # back plate width
PLATE_H  = 120.0                  # back plate top height above bed
GAP      = 11.5                   # lip inner face -> back plate bottom (8.6 device + clearance)
DEV_T    = 10.0                   # device thickness used to place the plate

t  = radians(TILT)
ux, uz = sin(t), cos(t)           # up-slope direction of the back plate
nx, nz = cos(t), -sin(t)          # outward normal of the plate rear face

# lip inner face
y_lip = LIP_D
# bottom edge of the plate front face (where the device's rear-bottom edge sits)
yB = y_lip + GAP
P1  = (yB, BASE_T)
# top edge of the plate front face
s = (PLATE_H - BASE_T) / uz
P2  = (yB + s * ux, PLATE_H)
# rear face = offset by PLATE_T along n
P1b = (P1[0] + PLATE_T * nx, P1[1] + PLATE_T * nz)
P2b = (P2[0] + PLATE_T * nx, P2[1] + PLATE_T * nz)

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .center(0, BASE_D / 2)
    .rect(BASE_W, BASE_D)
    .vertices().fillet(CORNER_R)
    .extrude(BASE_T)
)

# ---------------- front lip ----------------
lip_profile = (
    cq.Workplane("XY")
    .center(0, BASE_D / 2)
    .rect(BASE_W, BASE_D)
    .vertices().fillet(CORNER_R)
    .extrude(LIP_H)
)
lip_cut = cq.Workplane("XY").box(200, 200, 100, centered=(True, True, False)).translate((0, y_lip + 100, 0))
lip = lip_profile.intersect(lip_cut)

# ---------------- back rest plate ----------------
plate = (
    cq.Workplane("YZ")
    .polyline([P1, P2, P2b, P1b])
    .close()
    .extrude(PLATE_W / 2, both=True)
)
# soften the top of the plate
plate = plate.edges(">Z[115]").fillet(3.0)

# ---------------- rear gusset ribs ----------------
zC = 62.0
yC = P1b[0] + (zC - P1b[1]) / uz * ux      # point on plate rear face at zC
A = (35.0, BASE_T)
B = (80.0, BASE_T)
C = (yC - 2.0, zC + 1.0)                   # tuck slightly into the plate

def make_rib(x0, x1):
    r = (
        cq.Workplane("YZ")
        .polyline([A, B, C])
        .close()
        .extrude(x1 - x0)
    )
    return r.translate((x0, 0, 0))

rib_r = make_rib(24.0, 32.0)
rib_l = make_rib(-32.0, -24.0)

result = base.union(lip).union(plate).union(rib_r).union(rib_l)