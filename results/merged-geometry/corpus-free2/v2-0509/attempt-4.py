import cadquery as cq
import math

W = 200.0
t = 4.0
Lb = 245.0
c20 = math.cos(math.radians(20))
s20 = math.sin(math.radians(20))

A = (0.0, 6.0)
Ptop_f = (A[0] - Lb * s20, A[1] + Lb * c20)
Ptop_b = (Ptop_f[0] - t * c20, Ptop_f[1] - t * s20)
B0 = (A[0] - t * c20, A[1] - t * s20)

def back_pt(z):
    s = (z - B0[1]) / c20
    return (B0[0] - s * s20, z)

P_b100 = back_pt(100.0)

profile = [
    (26.0, 0.0), (26.0, 24.0), (22.0, 24.0), (22.0, 6.0),
    A, Ptop_f, Ptop_b, P_b100, (-95.0, 45.0), (-95.0, 0.0),
]

result = (cq.Workplane("YZ")
          .polyline(profile).close()
          .extrude(W)
          .translate((-W / 2, 0, 0)))