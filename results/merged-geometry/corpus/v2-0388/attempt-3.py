import cadquery as cq
import math

TOP_R, H_TOT, SPOUT_R, BORE_R, Z_JOIN = 40.0, 60.0, 6.0, 4.0, 20.0
WALL, CHAM = 2.0, 0.5

slope = (TOP_R - SPOUT_R) / (H_TOT - Z_JOIN)
nn = math.hypot(1.0, slope)
nr, nz = -1.0 / nn, slope / nn
r0, z0 = TOP_R + WALL * nr, H_TOT + WALL * nz
R_TOP_IN = r0 + slope * (H_TOT - z0)
Z_THROAT = z0 + (BORE_R - r0) / slope

profile = [(BORE_R, 0.0), (BORE_R, Z_THROAT), (R_TOP_IN, H_TOT),
           (TOP_R, H_TOT), (SPOUT_R, Z_JOIN), (SPOUT_R, CHAM), (SPOUT_R - CHAM, 0.0)]
result = (cq.Workplane("XZ").polyline(profile).close()
          .revolve(360.0, (0, 0, 0), (0, 0, 1)))
print("slope", slope, "R_TOP_IN", R_TOP_IN, "Z_THROAT", Z_THROAT)
print("valid", result.val().isValid(), "watertight", result.val().isValid())
print("vol", result.val().Volume(), "bb", result.val().BoundingBox())