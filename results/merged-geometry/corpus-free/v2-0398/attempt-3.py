import cadquery as cq
import math

# ---------------- overall dimensions (mm) ----------------
W      = 200.0            # width  (becomes Y)
D      = 105.0            # depth  (X)
H      = 200.0            # height (becomes Z)
T      = 8.0              # wall thickness of the hollow shell
LIP_H  = 26.0             # height of the page-stop lip at the front
LIP_D  = 12.0             # depth of that lip
ANG    = math.radians(64.0)   # reading angle from horizontal (26 deg off vertical -> printable)

u   = (math.cos(ANG), math.sin(ANG))          # up-slope direction
nrm = (-math.sin(ANG), math.cos(ANG))         # outward normal of the sloped page face

top_x = LIP_D + (H - LIP_H) / math.tan(ANG)

# everything is modelled flat in XY as  (depth, height)  then rotated upright
outer = [(0, 0), (0, LIP_H), (LIP_D, LIP_H), (top_x, H), (D, H), (D, 0)]

def prism(pts, z0, z1):
    pl = cq.Plane(origin=(0, 0, z0), xDir=(1, 0, 0), normal=(0, 0, 1))
    return cq.Workplane(pl).polyline(pts).close().extrude(z1 - z0)

body = prism(outer, -W / 2.0, W / 2.0)

# ---------------- hollow the inside ----------------
qx = LIP_D + T * nrm[0]
qz = LIP_H + T * nrm[1]
z_floor = LIP_H - T
x_meet  = qx + (z_floor - qz) / u[1] * u[0]
z_back  = qz + (D - T - qx) / u[0] * u[1]

cav = [(T, T), (D - T, T), (D - T, z_back), (x_meet, z_floor), (T, z_floor)]
cavity = prism(cav, -W / 2.0 + T, W / 2.0 - T)

part = body.cut(cavity)

# ---------------- page-holding spring fingers ----------------
GAP  = 3.0     # clearance between finger and the sloped page face
TH   = 4.0     # finger thickness
FLEN = 130.0   # finger length along the slope
FW   = 8.0     # finger width
YC   = 70.0    # finger centre offset from the spine centre line

S0 = (LIP_D - 10.0 * u[0], LIP_H - 10.0 * u[1])       # root, buried in the lip
A  = (S0[0] + GAP * nrm[0],       S0[1] + GAP * nrm[1])
B  = (S0[0] + (GAP + TH) * nrm[0], S0[1] + (GAP + TH) * nrm[1])
C  = (B[0] + FLEN * u[0],          B[1] + FLEN * u[1])
Dp = (A[0] + FLEN * u[0],          A[1] + FLEN * u[1])
fprof = [A, B, C, Dp]

part = part.union(prism(fprof,  YC - FW / 2.0,  YC + FW / 2.0))
part = part.union(prism(fprof, -YC - FW / 2.0, -YC + FW / 2.0))

# ---------------- stand it up ----------------
result = part.rotate((0, 0, 0), (1, 0, 0), 90).clean()