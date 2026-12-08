import cadquery as cq
import math

# Hollow wedge doorstop
# Base 110 mm long, 85 mm tall at back, 6 mm leading edge, 70 mm wide body
# 3 mm walls, 12 mm ballast holes through top wall into cavity,
# 1.5 mm deep ribbed grooves on underside, 25 mm loop handle at tall end.

L = 110.0   # base length
H = 85.0    # back height
TIP = 6.0   # leading edge height
W = 70.0    # body width
T = 3.0     # wall thickness

slope = (H - TIP) / L
theta = math.atan(slope)
dz_top = T / math.cos(theta)  # vertical offset for 3 mm perpendicular top wall

# Outer wedge profile in XZ (x = length, z = height)
outer = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (L, 0), (L, TIP), (0, H)])
    .close()
    .extrude(W)
    .translate((0, W, 0))
)  # y in [0, W]

# Inner cavity: 3 mm from bottom, back, front and sloped top.
# Cavity stops 8 mm short of the tip so the leading edge stays solid.
xi0, xi1 = T, L - 8.0
z_top_i_back = H - slope * xi0 - dz_top
z_top_i_front = H - slope * xi1 - dz_top
cavity = (
    cq.Workplane("XZ")
    .polyline([(xi0, T), (xi1, T), (xi1, z_top_i_front), (xi0, z_top_i_back)])
    .close()
    .extrude(W - 2 * T)
    .translate((0, W - T, 0))
)  # y in [T, W-T]

body = outer.cut(cavity)

# Ballast holes: 12 mm dia vertical holes through the top wall into the cavity
for xh in (25.0, 50.0, 75.0):
    zt = H - slope * xh  # outer top surface height at this x
    zstart = zt - 10.0
    hole = (
        cq.Workplane("XY", origin=(xh, W / 2, zstart))
        .circle(6.0)
        .extrude(100.0 - zstart)
    )
    body = body.cut(hole)

# Ribbed pad pattern on underside: transverse grooves 3 mm wide, 1.5 mm deep
xg = 8.0
while xg <= 104.0:
    groove = (
        cq.Workplane("XY")
        .box(3.0, W + 4.0, 1.5, centered=(True, True, False))
        .translate((xg, W / 2, 0))
    )
    body = body.cut(groove)
    xg += 9.0

# Loop handle at tall (back) end: 25 mm OD ring, 5 mm tube, protruding from back face.
# Ring spans x = -10 .. +1 so its bore is fully embedded in the 3 mm back wall
# (no thin wall between bore and cavity) and it overlaps the body solidly.
ring = (
    cq.Workplane("YZ")
    .workplane(offset=-10.0)
    .center(W / 2, 55.0)
    .circle(12.5)
    .circle(7.5)
    .extrude(11.0)
)  # x from -10 to +1

result = body.union(ring)