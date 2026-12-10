import cadquery as cq
import math

# ---- parameters (mm) ----
W        = 100.0          # width (X)
D        = 80.0           # base depth (Y)
BASE_T   = 8.0            # base thickness
LIP_T    = 6.0            # front lip wall thickness
LIP_H    = 12.0           # front lip height above base top
WALL     = 6.0            # all wall thicknesses
ANG      = 55.0           # backrest angle from the base plane (degrees)
BL       = 110.0          # backrest length along its incline
SLOT     = 20.0           # phone slot (lip face -> backrest face at base top)

a  = math.radians(ANG)
uy, uz = math.cos(a), math.sin(a)      # up-slope direction in (Y,Z)
ny, nz = math.sin(a), -math.cos(a)     # into-material normal of the backrest

# backrest front face: foot on base top, top end 110 mm up-slope
F0 = (LIP_T + SLOT, BASE_T)
F1 = (F0[0] + BL * uy, F0[1] + BL * uz)
# backrest back face (6 mm behind the front face)
B0 = (F0[0] + WALL * ny, F0[1] + WALL * nz)
B1 = (F1[0] + WALL * ny, F1[1] + WALL * nz)
# where the back face crosses the base top plane / the rear plane
sA = (BASE_T - B0[1]) / uz
A  = (B0[0] + sA * uy, BASE_T)
sC = (D - B0[0]) / uy
C  = (D, B0[1] + sC * uz)

# ---- outer side profile: base + front lip + inclined backrest ----
outer = [
    (0.0, 0.0),
    (D, 0.0),
    C,                                   # rear edge up to the back face
    B1,                                  # along the back face
    F1,                                  # top end face (6 mm)
    F0,                                  # down the front (phone) face
    (LIP_T, BASE_T),                     # slot floor
    (LIP_T, BASE_T + LIP_H),             # lip inner face
    (0.0, BASE_T + LIP_H),               # lip top
]

part = (cq.Workplane("YZ", origin=(-W / 2, 0, 0))
        .polyline(outer).close()
        .extrude(W))

# ---- hollow the inside, leaving 6 mm triangular side walls ----
pocket = [A, (D, BASE_T), C]
part = part.cut(cq.Workplane("YZ", origin=(-W / 2 + WALL, 0, 0))
                .polyline(pocket).close()
                .extrude(W - 2 * WALL))

# ---- 10 mm cable notch through the centre of the front lip ----
notch = (cq.Workplane("XY")
         .box(10, 8, 13, centered=(True, True, False))
         .translate((0, 3.0, BASE_T)))
part = part.cut(notch)

# ---- 4 mm deep rubber pad recesses in the underside ----
for px in (-30.0, 30.0):
    for py in (18.0, 62.0):
        pad = (cq.Workplane("XY")
               .center(px, py)
               .circle(10.0)
               .extrude(4.0))
        part = part.cut(pad)

result = part