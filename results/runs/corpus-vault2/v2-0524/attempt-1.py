import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 160.0   # overall width
DEPTH    = 105.0   # base depth, front -> back
BASE_T   = 8.0     # base plate thickness
LIP_D    = 17.0    # front lip depth
LIP_H    = 26.0    # front lip height from table
ANG      = 65.0    # backrest angle from horizontal (25 deg from vertical)
BACK_L   = 140.0   # backrest length
BACK_T   = 8.0     # backrest thickness
BACK_X0  = 34.0    # where backrest front face meets base top
GUS_T    = 8.0     # side gusset thickness
GUS_TOPZ = 100.0   # gusset height measured along backrest back face
SLOT_W   = 16.0    # charging cable slot width
R_FRONT  = 12.0    # front corner radius
R_TOP    = 3.0     # lip top edge roundover

a = math.radians(ANG)
ux, uz = math.cos(a), math.sin(a)     # up-slope unit vector
nx, nz = math.sin(a), -math.cos(a)    # back/down normal of the inclined plate

# backrest front-face line: through A, along (ux,uz)
A  = (BACK_X0, BASE_T)
B  = (A[0] + BACK_L * ux, A[1] + BACK_L * uz)
A2 = (A[0] + BACK_T * nx, A[1] + BACK_T * nz)
B2 = (B[0] + BACK_T * nx, B[1] + BACK_T * nz)

# ---------------- base slab ----------------
result = cq.Workplane("XY").box(DEPTH, W, BASE_T, centered=(False, True, False))

# ---------------- front lip ----------------
result = result.union(
    cq.Workplane("XY").box(LIP_D, W, LIP_H, centered=(False, True, False))
)

# ---------------- inclined backrest ----------------
back = (
    cq.Workplane("XZ")
    .moveTo(*A)
    .lineTo(*B)
    .lineTo(*B2)
    .lineTo(*A2)
    .close()
    .extrude(W / 2, both=True)
)
result = result.union(back)

# ---------------- side gussets ----------------
P1 = (A2[0] + (BASE_T - A2[1]) / uz * ux, BASE_T)          # on backrest back face
P2 = (DEPTH, BASE_T)                                       # base rear top edge
P3 = (A2[0] + (GUS_TOPZ - A2[1]) / uz * ux, GUS_TOPZ)      # up the back face

gusset = (
    cq.Workplane("XZ")
    .moveTo(*P1)
    .lineTo(*P2)
    .lineTo(*P3)
    .close()
    .extrude(GUS_T / 2, both=True)
)
result = result.union(gusset.translate((0,  W / 2 - GUS_T / 2, 0)))
result = result.union(gusset.translate((0, -W / 2 + GUS_T / 2, 0)))

# ---------------- charging cable slot ----------------
slot = (
    cq.Workplane("XY")
    .box(LIP_D + 2, SLOT_W, LIP_H + 2, centered=(False, True, False))
    .translate((-1, 0, -1))
)
result = result.cut(slot)

# ---------------- soften the two front vertical corners ----------------
result = (
    result.edges("|Z")
    .filter(lambda e: abs(e.Center().x) < 0.5 and abs(abs(e.Center().y) - W / 2) < 0.5)
    .fillet(R_FRONT)
)

# ---------------- round the lip front top edge ----------------
result = (
    result.edges("|Y")
    .filter(lambda e: abs(e.Center().z - LIP_H) < 0.5 and abs(e.Center().x) < 0.5)
    .fillet(R_TOP)
)

result = result.clean()