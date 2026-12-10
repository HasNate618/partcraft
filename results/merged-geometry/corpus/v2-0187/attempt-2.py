import cadquery as cq
from math import cos, sin, radians

# ---------------- parameters (mm) ----------------
PLATE_W = 30.0          # wall plate width  (Y)
PLATE_H = 60.0          # wall plate height (Z)
PLATE_T = 5.0           # wall plate thickness (X)
HOLE_D = 4.0            # mounting hole dia
HOLE_SP = 40.0          # mounting hole spacing (vertical)
ARM_LEN = 70.0          # straight arm projection from plate front face
HOOK_R = 25.0           # hook bend radius (centreline)
ROD_R = 3.0             # 6 mm rod section
BALL_R = 6.0            # 12 mm ball tip
FILLET_R = 3.0          # arm-to-plate base fillet
CORNER_R = 3.0          # plate corner rounds

ARM_Z = 22.0                        # arm centreline height above plate bottom
XC = PLATE_T + ARM_LEN              # 75 = hook arc centre X
ZC = ARM_Z + HOOK_R                 # 47 = hook arc centre Z
A1 = 150.0                          # hook end angle (240 deg sweep from -90)
X0 = 3.0                            # tube start (buried in plate)


def pt(ang):
    """point on the hook centreline (world x, z)"""
    return (XC + HOOK_R * cos(radians(ang)), ZC + HOOK_R * sin(radians(ang)))


# ---------------- wall plate ----------------
plate = cq.Workplane("XY").box(PLATE_T, PLATE_W, PLATE_H, centered=(False, True, False))
plate = plate.edges("|X").fillet(CORNER_R)
for zc in (PLATE_H / 2 - HOLE_SP / 2, PLATE_H / 2 + HOLE_SP / 2):
    plate = plate.cut(
        cq.Workplane("YZ").workplane(offset=-2.0).center(0, zc)
        .circle(HOLE_D / 2).extrude(PLATE_T + 4.0)
    )

# ---------------- arm + hook: single swept tube ----------------
path = (
    cq.Workplane("XZ")
    .moveTo(X0, ARM_Z)
    .lineTo(XC, ARM_Z)
    .threePointArc(pt(-30.0), pt(30.0))
    .threePointArc(pt(90.0), pt(A1))
)
arm = (
    cq.Workplane("YZ").workplane(offset=X0).center(0, ARM_Z)
    .circle(ROD_R).sweep(path)
)

# ---------------- ball tip ----------------
bx, bz = pt(A1)
ball = cq.Workplane("XY").sphere(BALL_R).translate((bx, 0, bz))

part = plate.union(arm).union(ball)


# ---------------- 3 mm fillet where the arm meets the plate ----------------
class NearPt(cq.selectors.Selector):
    def __init__(self, pnt, tol=0.5):
        self.pnt = cq.Vector(*pnt)
        self.tol = tol

    def filter(self, objectList):
        return [o for o in objectList if (o.Center() - self.pnt).Length < self.tol]


result = part.edges(NearPt((PLATE_T, 0, ARM_Z))).fillet(FILLET_R)