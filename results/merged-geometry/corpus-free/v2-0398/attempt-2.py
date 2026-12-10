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

top_x = LIP_D + (H - LIP_H) / math.tan(ANG)

outer = [(0, 0), (0, LIP_H), (LIP_D, LIP_H), (top_x, H), (D, H), (D, 0)]

body = (cq.Workplane("XZ")
        .polyline(outer).close()
        .extrude(W, both=True))

# ---------------- hollow the inside ----------------
qx = LIP_D + T * nrm[0]
qz = LIP_H + T * nrm[1]
z_floor = LIP_H - T
x_meet  = qx + (z_floor - qz) / u[1] * u[0]
z_back  = qz + (D - T - qx) / u[0] * u[1]

cav = [(T, T), (D - T, T), (D - T, z_back), (x_meet, z_floor), (T, z_floor)]
cavity = (cq.Workplane("XZ")
          .polyline(cav).close()
          .extrude(W - 2.0 * T, both=True))

part = body.cut(cavity)

# ---------------- page-holding spring fingers ----------------
GAP  = 3.0     # clearance between finger and the sloped page face
TH   = 4.0     # finger thickness (springs outwards when pages are slipped in)
FLEN = 130.0   # finger length along the slope
FW   = 8.0     # finger width in Y
YC   = 70.0    # finger centre offset from the spine centre line

S0 = (LIP_D - 10.0 * u[0], LIP_H - 10.0 * u[1])       # root, buried in the lip
A  = (S0[0] + GAP * nrm[0], S0[1] + GAP * nrm[1])     # back-face corner at the root

def finger(y_lo):
    pl = cq.Plane(origin=(A[0], y_lo, A[1]),
                  xDir=(u[0], 0, u[1]),
                  normal=(nrm[0], 0, nrm[1]))
    return (cq.Workplane(pl)
            .rect(FLEN, FW, centered=False)
            .extrude(TH))

part = part.union(finger(YC - FW / 2.0))
part = part.union(finger(-YC - FW / 2.0))

result = part.clean()