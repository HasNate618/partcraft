import cadquery as cq
from math import tan, radians, sin, cos, sqrt

# ---------------- parameters (mm) ----------------
R_TOP = 100.0        # 200 mm top diameter
R_BASE = 45.0        # 90 mm base diameter
H = 90.0             # overall height
WALL = 3.0           # wall thickness
FLOOR = 4.0          # floor thickness
BAND_H = 12.0        # 12 mm wide rim band
D2 = tan(radians(2.0))   # 2 degree draft

Z_BAND = H - BAND_H                  # 78 -> start of rim band
R_BAND_BOT = R_TOP - BAND_H * D2     # 99.58 -> drafted rim band

# --------- smooth, drafted outer wall: cubic Bezier from base to band ---------
P0 = (R_BASE, 0.0)
P3 = (R_BAND_BOT, Z_BAND)
a0 = radians(40.0)                   # launch angle from the base (from vertical)
chord = sqrt((P3[0] - P0[0]) ** 2 + (P3[1] - P0[1]) ** 2)
P1 = (P0[0] + 0.45 * chord * sin(a0), P0[1] + 0.45 * chord * cos(a0))
P2 = (P3[0], P3[1] - 0.35 * chord)   # vertical tangent at top of the wall


def bez(t):
    mt = 1.0 - t
    b0, b1, b2, b3 = mt ** 3, 3 * mt * mt * t, 3 * mt * t * t, t ** 3
    x = b0 * P0[0] + b1 * P1[0] + b2 * P2[0] + b3 * P3[0]
    z = b0 * P0[1] + b1 * P1[1] + b2 * P2[1] + b3 * P3[1]
    dx = 3 * mt * mt * (P1[0] - P0[0]) + 6 * mt * t * (P2[0] - P1[0]) + 3 * t * t * (P3[0] - P2[0])
    dz = 3 * mt * mt * (P1[1] - P0[1]) + 6 * mt * t * (P2[1] - P1[1]) + 3 * t * t * (P3[1] - P2[1])
    return x, z, dx, dz


NS = 200
op, ip = [], []
for i in range(NS + 1):
    x, z, dx, dz = bez(i / NS)
    L = sqrt(dx * dx + dz * dz)
    nx, nz = -dz / L, dx / L          # unit normal pointing into the bowl
    op.append((x, z))
    ip.append((x + WALL * nx, z + WALL * nz))

# where the 3 mm offset wall crosses the 4 mm floor plane
cross = None
for i in range(len(ip) - 1):
    if ip[i][1] <= FLOOR <= ip[i + 1][1]:
        f = (FLOOR - ip[i][1]) / (ip[i + 1][1] - ip[i][1])
        cross = (ip[i][0] + f * (ip[i + 1][0] - ip[i][0]), FLOOR)
        break

wall_pts = [cross]
above = [p for p in ip if p[1] > FLOOR]
for j, p in enumerate(above):
    if j % 4 == 0 and ((p[0] - cross[0]) ** 2 + (p[1] - cross[1]) ** 2) > 2.25:
        wall_pts.append(p)
if wall_pts[-1] != above[-1]:
    wall_pts.append(above[-1])

outer_spl = op[::4]
if outer_spl[-1] != op[-1]:
    outer_spl.append(op[-1])

V = cq.Vector
Z_TOP_I = 95.0                                     # cavity runs a little above the rim
R_IN_BAND = R_BAND_BOT - WALL
R_IN_95 = R_IN_BAND + (Z_TOP_I - Z_BAND) * D2

# ---------------- outer body (profile in XY: x = radius, y = height) ----------
outer_edges = [
    cq.Edge.makeLine(V(0, 0, 0), V(R_BASE, 0, 0)),
    cq.Edge.makeSpline([V(x, z, 0) for (x, z) in outer_spl]),
    cq.Edge.makeLine(V(R_BAND_BOT, Z_BAND, 0), V(R_TOP, H, 0)),
    cq.Edge.makeLine(V(R_TOP, H, 0), V(0, H, 0)),
    cq.Edge.makeLine(V(0, H, 0), V(0, 0, 0)),
]
outer_wire = cq.Wire.assembleEdges(outer_edges)

# ---------------- inner cavity ----------------
inner_edges = [
    cq.Edge.makeLine(V(0, FLOOR, 0), V(cross[0], FLOOR, 0)),
    cq.Edge.makeSpline([V(x, z, 0) for (x, z) in wall_pts]),
    cq.Edge.makeLine(V(R_IN_BAND, Z_BAND, 0), V(R_IN_95, Z_TOP_I, 0)),
    cq.Edge.makeLine(V(R_IN_95, Z_TOP_I, 0), V(0, Z_TOP_I, 0)),
    cq.Edge.makeLine(V(0, Z_TOP_I, 0), V(0, FLOOR, 0)),
]
inner_wire = cq.Wire.assembleEdges(inner_edges)

body = cq.Workplane("XY", obj=outer_wire).revolve(360, (0, 0, 0), (0, 1, 0))
cavity = cq.Workplane("XY", obj=inner_wire).revolve(360, (0, 0, 0), (0, 1, 0))

result = body.cut(cavity).rotate((0, 0, 0), (1, 0, 0), 90)