import cadquery as cq
from math import radians, sin, cos

# ---- parameters (mm) ----
W       = 120.0   # width of the stand
BASE_T  = 8.0     # base plate thickness
TOP_Z   = 90.0    # overall height
BACK_X  = 84.0    # overall depth
ANG     = radians(70.0)          # tablet lean-back angle from horizontal
u = (cos(ANG), sin(ANG))         # up-slope direction of the rest face
n = (-sin(ANG), cos(ANG))        # outward normal of the rest face

A = (36.0, BASE_T)                        # rest face meets base top
B = (A[0] + 14.0*u[0], A[1] + 14.0*u[1])  # notch floor: tablet bottom-back corner
C = (B[0] + 18.0*n[0], B[1] + 18.0*n[1])  # lip front-top corner (18mm cradle depth)
k = (C[1] - BASE_T)/u[1]
D = (C[0] - k*u[0], BASE_T)               # lip front face meets base top
E = (A[0] + (TOP_Z - BASE_T)/u[1]*u[0], TOP_Z)   # rest face meets top

pts = [(0.0, 0.0), (BACK_X, 0.0), (BACK_X, TOP_Z), E, B, C, D, (0.0, BASE_T)]

result = (cq.Workplane("XZ")
          .polyline(pts).close()
          .extrude(W/2.0, both=True))