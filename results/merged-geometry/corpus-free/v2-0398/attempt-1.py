import cadquery as cq
import math

# ---------------- overall dimensions (mm) ----------------
W      = 200.0            # width  (Y)
D      = 105.0            # depth  (X)
H      = 200.0            # height (Z)
T      = 8.0              # wall thickness of the hollow shell
LIP_H  = 26.0             # height of the page-stop lip at the front
LIP_D  = 12.0             # depth of that lip
ANG    = math.radians(64.0)   # reading angle from horizontal (26 deg from vertical -> printable)

u   = (math.cos(ANG), math.sin(ANG))          # up-slope direction in XZ
nrm = (-math.sin(ANG), math.cos(ANG))         # outward normal of the sloped face in XZ

# sloped face runs from (LIP_D, LIP_H) up to z = H
top_x = LIP_D + (H - LIP_H) / math.tan(ANG)

outer = [(0, 0), (0, LIP_H), (LIP_D, LIP_H), (top_x, H), (D, H), (D, 0)]

body = (cq.Workplane("XZ")
        .polyline(outer).close()
        .extrude(W / 2.0, both=True))

# ---------------- hollow the inside ----------------
qx = LIP_D + T * nrm[0]
qz = LIP_H + T * nrm[1]
z_floor = LIP_H - T                                   # underside of the lip top wall
x_meet  = qx + (z_floor - qz) / u[1] * u[0]           # sloped-face offset meets the floor
z_back  = qz + (D - T - qx) / u[0] * u[1]             # sloped-face offset meets back wall

cav = [(T, T), (D - T, T), (D - T, z_back), (x_meet, z_floor), (T, z_floor)]
cavity = (cq.Workplane("XZ")
          .polyline(cav).close()
          .extrude(W / 2.0 - T, both=True))

part = body.cut(cavity)

# ---------------- page-holding spring fingers ----------------
GAP  = 3.0     # clearance between finger and the sloped page support face
TH   = 4.0     # finger thickness (flexes outwards as pages are slipped in)
FLEN = 130.0   # finger length along the slope
FW   = 8.0     # finger width in Y
YC   = 70.0    # finger centre offset from the spine line

S0 = (LIP_D - 10.0 * u[0], LIP_H - 10.0 * u[1])       # root, buried inside the lip

A  = (S0[0] + GAP * nrm[0],       S0[1] + GAP * nrm[1])
B  = (S0[0] + (GAP + TH) * nrm[0], S0[1] + (GAP + TH) * nrm[1])
C  = (B[0] + FLEN * u[0],          B[1] + FLEN * u[1])
Dp = (A[0] + FLEN * u[0],          A[1] + FLEN * u[1])

prof = [(A[0], A[1]), (B[0], B[1]), (C[0], C[1]), (Dp[0], Dp[1])]

def finger(y_hi):
    f = (cq.Workplane("XZ")
         .polyline(prof).close()
         .extrude(FW))
    # extrude() on XZ runs toward -Y; shift so it spans [y_hi-FW, y_hi]
    return f.translate((0, y_hi, 0))

part = part.union(finger(YC + FW / 2.0))      # right finger
part = part.union(finger(-(YC - FW / 2.0)))   # left finger

# ---------------- finish ----------------
result = part.clean()