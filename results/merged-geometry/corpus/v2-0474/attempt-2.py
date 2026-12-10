import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 200.0   # overall width (X)
BASE_D   = 100.0   # base plate depth, front edge to rear edge (Y)
BASE_T   = 8.0     # base plate thickness
LIP_T    = 6.0     # front lip wall thickness
LIP_H    = 15.0    # front lip height above base top
FOOT_L   = 80.0    # rear foot rearward extension
FOOT_H   = 25.0    # rear foot height (deep stabilising block on the bed)
WALL     = 6.0     # backrest wall thickness
ANG      = 75.0    # backrest angle from the bed plane (deg)
BACK_LEN = 130.0   # backrest length along its slope
SLOT_W   = 10.0    # cable slot width
R        = 4.0     # fillet radius

a = math.radians(ANG)
dx, dz = math.cos(a), math.sin(a)     # up-slope direction (Y,Z)
nx, nz = math.sin(a), -math.cos(a)    # front face -> back face

def unit(v):
    m = math.hypot(v[0], v[1])
    return (v[0] / m, v[1] / m)

def fillet_corner(P, A, B, r):
    """Fillet arc (start, mid, end) of radius r at corner P with neighbours A, B."""
    u = unit((A[0] - P[0], A[1] - P[1]))
    v = unit((B[0] - P[0], B[1] - P[1]))
    ang = math.acos(max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1])))
    t = r / math.tan(ang / 2.0)
    T1 = (P[0] + t * u[0], P[1] + t * u[1])
    T2 = (P[0] + t * v[0], P[1] + t * v[1])
    bis = unit((u[0] + v[0], u[1] + v[1]))
    C = (P[0] + (r / math.sin(ang / 2.0)) * bis[0],
         P[1] + (r / math.sin(ang / 2.0)) * bis[1])
    d1 = unit((T1[0] - C[0], T1[1] - C[1]))
    d2 = unit((T2[0] - C[0], T2[1] - C[1]))
    dm = unit((d1[0] + d2[0], d1[1] + d2[1]))
    M = (C[0] + r * dm[0], C[1] + r * dm[1])
    return T1, M, T2

# ---------------- side profile (local x = depth Y, local y = height Z) --------
A = (0.0, 0.0)                                 # front bottom corner
B = (0.0, BASE_T + LIP_H)                      # lip top, front
C = (LIP_T, BASE_T + LIP_H)                    # lip top, rear
D = (LIP_T, BASE_T)                            # lip foot / seat front
Q = (BASE_D + 0.2, BASE_T)                     # back face meets base top (just past rear edge)
Pf = (Q[0] - WALL * nx, Q[1] - WALL * nz)
E = (Pf[0] - (Pf[1] - BASE_T) * dx / dz, BASE_T)   # backrest front face meets base top
F = (E[0] + BACK_LEN * dx, E[1] + BACK_LEN * dz)   # backrest top, front edge
G = (F[0] + WALL * nx, F[1] + WALL * nz)           # backrest top, back edge
H = (Q[0] + (FOOT_H - BASE_T) * dx / dz, FOOT_H)   # back face meets rear foot top
I = (BASE_D + FOOT_L, FOOT_H)                      # foot top, rear
J = (BASE_D + FOOT_L, 0.0)                         # foot bottom, rear

T1b, Mb, T2b = fillet_corner(B, A, C, R)   # rounded lip top
T1d, Md, T2d = fillet_corner(D, C, E, R)   # lip to seat
T1e, Me, T2e = fillet_corner(E, D, F, R)   # seat to backrest
T1h, Mh, T2h = fillet_corner(H, G, I, R)   # backrest to rear foot

profile = (cq.Workplane("YZ")
           .moveTo(*A)
           .lineTo(*T1b)
           .threePointArc(Mb, T2b)
           .lineTo(*C)
           .lineTo(*T1d)
           .threePointArc(Md, T2d)
           .lineTo(*T1e)
           .threePointArc(Me, T2e)
           .lineTo(*F)
           .lineTo(*G)
           .lineTo(*T1h)
           .threePointArc(Mh, T2h)
           .lineTo(*I)
           .lineTo(*J)
           .close())

body = profile.extrude(W)

# 10 mm cable slot through the lip and base, centred on the width
slot = (cq.Workplane("XY")
        .box(SLOT_W, 34.0, 40.0, centered=(True, True, True))
        .translate((0.0, 14.0, 12.0)))

result = body.cut(slot)

print("solids:", len(result.solids()))
print("volume cm3:", round(result.val().Volume() / 1000.0, 1))
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)