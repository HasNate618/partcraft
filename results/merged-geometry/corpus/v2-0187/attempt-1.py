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
XC = PLATE_T + ARM_LEN              # hook arc centre X = 75
ZC = ARM_Z + HOOK_R                 # hook arc centre Z = 47
A0, A1 = -90.0, 150.0               # hook sweep limits (deg), 240 deg open hook

# ---------------- wall plate ----------------
plate = cq.Workplane("XY").box(PLATE_T, PLATE_W, PLATE_H, centered=(False, True, False))
plate = plate.edges("|X").fillet(CORNER_R)
for zc in (PLATE_H / 2 - HOLE_SP / 2, PLATE_H / 2 + HOLE_SP / 2):
    plate = plate.cut(
        cq.Workplane("YZ").workplane(offset=-2.0).center(0, zc)
        .circle(HOLE_D / 2).extrude(PLATE_T + 4.0)
    )

# ---------------- straight arm (x = 3 .. 75) ----------------
rod = (
    cq.Workplane("YZ").workplane(offset=3.0).center(0, ARM_Z)
    .circle(ROD_R).extrude(XC - 3.0)
)

# ---------------- hook: 240 deg of a 25 mm radius bend ----------------
hook = (
    cq.Workplane("YZ").center(-HOOK_R, 0).circle(ROD_R)
    .revolve(A1 - A0, (0, 0), (0, 1))
    .rotate((0, 0, 0), (1, 0, 0), 90)
    .translate((XC, 0, ZC))
)

# ---------------- ball tip ----------------
ball = (
    cq.Workplane("XY").sphere(BALL_R)
    .translate((XC + HOOK_R * cos(radians(A1)), 0, ZC + HOOK_R * sin(radians(A1))))
)

# ---------------- base fillet ring at arm / plate junction ----------------
rin = ROD_R - 0.2
mid = (PLATE_T + FILLET_R * (1 - cos(radians(45))),
       ARM_Z + ROD_R + FILLET_R * (1 - cos(radians(45))))
fil = (
    cq.Workplane("XZ")
    .moveTo(PLATE_T, ARM_Z + rin)
    .lineTo(PLATE_T + FILLET_R, ARM_Z + rin)
    .lineTo(PLATE_T + FILLET_R, ARM_Z + ROD_R)
    .threePointArc(mid, (PLATE_T, ARM_Z + ROD_R + FILLET_R))
    .close()
    .revolve(360, (0, ARM_Z), (1, ARM_Z))
)

result = plate.union(rod).union(hook).union(ball).union(fil)