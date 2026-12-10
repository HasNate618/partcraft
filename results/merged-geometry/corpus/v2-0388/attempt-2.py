import cadquery as cq
import math

TOP_R, H_TOT, SPOUT_R, BORE_R, Z_JOIN = 40.0, 60.0, 6.0, 4.0, 20.0
WALL, VENT_W, VENT_D, CHAM = 2.0, 3.0, 1.0, 0.5

slope = (TOP_R - SPOUT_R) / (H_TOT - Z_JOIN)
nn = math.hypot(1.0, slope)
nr, nz = -1.0 / nn, slope / nn
r0, z0 = TOP_R + WALL * nr, H_TOT + WALL * nz
R_TOP_IN = r0 + slope * (H_TOT - z0)
Z_THROAT = z0 + (BORE_R - r0) / slope

profile = [(BORE_R, 0.0), (BORE_R, Z_THROAT), (R_TOP_IN, H_TOT),
           (TOP_R, H_TOT), (SPOUT_R, Z_JOIN), (SPOUT_R, CHAM), (SPOUT_R - CHAM, 0.0)]
body = (cq.Workplane("XZ").polyline(profile).close()
        .revolve(360.0, (0, 0, 0), (0, 0, 1)))
print("derived:", slope, R_TOP_IN, Z_THROAT)
print("body valid:", body.val().isValid(), "vol", round(body.val().Volume(), 1))

half_w = VENT_W / 2.0
c_cut = ((BORE_R + VENT_D) ** 2 - BORE_R ** 2 - half_w ** 2) / (2.0 * VENT_D)
r_cut = (BORE_R + VENT_D) - c_cut
print("cutter c/r:", c_cut, r_cut)

cyl = (cq.Workplane("XY").moveTo(c_cut, 0.0).circle(r_cut)
       .extrude(20.0).translate((0.0, 0.0, -1.0)))
sph = cq.Workplane("XY").sphere(r_cut).translate((c_cut, 0.0, 19.0))
cutter = cyl.union(sph)
print("cutter valid:", cutter.val().isValid())

result = body.cut(cutter)
print("result valid:", result.val().isValid(), "vol", round(result.val().Volume(), 1))
print("bbox", result.val().BoundingBox())