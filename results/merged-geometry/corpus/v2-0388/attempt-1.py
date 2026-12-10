import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
TOP_R    = 40.0    # top outer radius  -> 80 mm top diameter
H_TOT    = 60.0    # overall height
SPOUT_R  = 6.0     # spout outer radius -> 12 mm spout OD
BORE_R   = 4.0     # spout bore radius  -> 8 mm bore (2 mm wall)
Z_JOIN   = 20.0    # height where the outer cone meets the spout
WALL     = 2.0     # wall thickness
VENT_W   = 3.0     # air-vent groove width at the bore surface
VENT_D   = 1.0     # air-vent groove depth (leaves 1 mm of wall)
CHAM     = 0.5     # lead-in chamfer on the spout tip

# ---------------- derived geometry ----------------
slope = (TOP_R - SPOUT_R) / (H_TOT - Z_JOIN)      # dr/dz of the outer cone
nn = math.hypot(1.0, slope)
nr, nz = -1.0 / nn, slope / nn                    # inward unit normal of cone wall

# inner cone surface = outer cone surface offset WALL along the inward normal
r0, z0 = TOP_R + WALL * nr, H_TOT + WALL * nz
def r_in(z):
    return r0 + slope * (z - z0)
R_TOP_IN = r_in(H_TOT)                            # inner radius at the top rim
Z_THROAT = z0 + (BORE_R - r0) / slope             # where inner cone meets the bore

# ---------------- funnel body (revolved closed profile) ----------------
profile = [
    (BORE_R, 0.0),
    (BORE_R, Z_THROAT),
    (R_TOP_IN, H_TOT),
    (TOP_R, H_TOT),
    (SPOUT_R, Z_JOIN),
    (SPOUT_R, CHAM),
    (SPOUT_R - CHAM, 0.0),
]
body = (cq.Workplane("XZ")
        .polyline(profile).close()
        .revolve(360.0, (0, 0, 0), (0, 0, 1)))

# ---------------- air-vent groove inside the spout ----------------
half_w = VENT_W / 2.0
c_cut = ((BORE_R + VENT_D) ** 2 - BORE_R ** 2 - half_w ** 2) / (2.0 * VENT_D)
r_cut = (BORE_R + VENT_D) - c_cut
vent = (cq.Workplane("XY")
        .moveTo(c_cut, 0.0)
        .circle(r_cut)
        .extrude(26.0)
        .translate((0.0, 0.0, -1.0)))

result = body.cut(vent)

print("slope", slope, "R_TOP_IN", R_TOP_IN, "Z_THROAT", Z_THROAT)
print("cutter c", c_cut, "r", r_cut)
assert result.val().isValid()