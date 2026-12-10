import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BASE_W, BASE_D, BASE_T = 85.0, 75.0, 7.0   # base plate
WALL_T   = 6.0        # wall thickness (front lip / backrest)
CRADLE_W = 40.0       # width of lip and backrest
LIP_H    = 15.0       # front lip height above base top
LIP_Y0   = 5.0        # inset of lip from base front edge
SLOT     = 18.0       # slot between lip inner face and backrest front face
RAKE     = 18.0       # backrest rake from vertical (deg)
BR_H     = 90.0       # backrest height above base top

CABLE_D  = 8.0        # cable pass-through diameter
CABLE_X  = 30.0
CABLE_Y  = 14.0

R_CORNER = 8.0        # base corner radius
R_EDGE   = 2.0        # general edge fillet
R_JUNC   = 2.0        # blend where lip / backrest meet the base top

rad = math.radians(RAKE)
T, C, S = math.tan(rad), math.cos(rad), math.sin(rad)

lip_y1 = LIP_Y0 + WALL_T          # 11.0  lip inner face
br_y   = lip_y1 + SLOT            # 29.0  backrest front face at Z = BASE_T
z_top  = BASE_T + BR_H            # 97.0  top of backrest

# ---------------- base plate ----------------
base = cq.Workplane("XY").box(BASE_W, BASE_D, BASE_T, centered=(True, False, False))
base = base.edges("|Z").fillet(R_CORNER)            # rounded corners
base = base.faces(">Z").edges().fillet(R_EDGE)      # rounded top rim

# ---------------- front lip ----------------
lip = (cq.Workplane("XY")
       .box(CRADLE_W, WALL_T, LIP_H + BASE_T, centered=(True, False, False))
       .translate((0, LIP_Y0, 0)))
lip = lip.edges("|Z").fillet(R_EDGE)
lip = lip.faces(">Z").edges().fillet(R_EDGE)

# ---------------- raked backrest ----------------
yb0 = br_y - BASE_T * T                       # front face at Z = 0
yb1 = br_y + BR_H * T                         # front face at Z = 97
A  = (yb0, 0.0)                               # front, bottom
B  = (yb1, z_top)                             # front, top
Cp = (yb1 + WALL_T * C, z_top - WALL_T * S)   # back, top
D  = (yb0 + WALL_T / C, 0.0)                  # back, bottom
# domed top: arc across the 6 mm wall
P1 = (B[0] - 2.0 * S, B[1] - 2.0 * C)
P2 = (Cp[0] - 2.0 * S, Cp[1] - 2.0 * C)
M  = (((P1[0] + P2[0]) / 2) + 3.0 * S, ((P1[1] + P2[1]) / 2) + 3.0 * C)

back = (cq.Workplane("YZ")
        .moveTo(*A).lineTo(*P1)
        .threePointArc(M, P2)
        .lineTo(*D).close()
        .extrude(CRADLE_W)
        .translate((-CRADLE_W / 2, 0, 0)))
# round the four raked edges (all edges of the end face), then the top ends
back = back.faces(">X").edges().fillet(R_EDGE)
back = back.faces("<X").edges().fillet(R_EDGE)

# ---------------- union ----------------
part = base.union(lip).union(back)

# ---------------- blend lip and backrest into the base top ----------------
sel_lip  = cq.selectors.BoxSelector((-CRADLE_W / 2 - 1, LIP_Y0 - 1, BASE_T - 0.5),
                                    (CRADLE_W / 2 + 1, lip_y1 + 1, BASE_T + 0.5))
sel_back = cq.selectors.BoxSelector((-CRADLE_W / 2 - 1, br_y - 1, BASE_T - 0.5),
                                    (CRADLE_W / 2 + 1, br_y + WALL_T / C + 1, BASE_T + 0.5))
part = part.edges(sel_lip).fillet(R_JUNC)
part = part.edges(sel_back).fillet(R_JUNC)

# ---------------- two 8 mm cable pass-throughs ----------------
for sx in (-1, 1):
    part = part.cut(cq.Workplane("XY", origin=(sx * CABLE_X, CABLE_Y, 0.0))
                    .circle(CABLE_D / 2)
                    .extrude(BASE_T * 3, both=True))

result = part