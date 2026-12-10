import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
L, W, H = 130.0, 75.0, 45.0    # length (back -> nose), width, back height
TIP = 4.0                      # blunt nose thickness
R = 10.0                       # rounding of back corners + spine

# ---------------- wedge blank ----------------
# side profile in the XZ plane, extruded symmetrically about y = 0
body = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(L, 0)
    .lineTo(L, TIP)
    .lineTo(0, H)
    .close()
    .extrude(W)
    .translate((0, W / 2.0, 0))
)

# ---------------- round the two back corners and the top spine ----------------
body = body.edges(
    cq.selectors.BoxSelector((-1, -W, 5), (1, W, H + 1))
).fillet(R)

# ---------------- grip grooves across the sloping face ----------------
theta = math.atan2(H - TIP, L)          # slope angle below horizontal
nx, nz = math.sin(theta), math.cos(theta)   # outward normal of the slope

for x in (40.0, 60.0, 80.0, 100.0, 118.0):
    zs = H - x * (H - TIP) / L          # point on the slope surface
    c = -0.5                            # push cutter 2.0 mm below surface
    cutter = (
        cq.Workplane("XY")
        .box(3.0, W + 20.0, 3.0)
        .rotate((0, 0, 0), (0, 1, 0), math.degrees(theta))
        .translate((x + nx * c, 0, zs + nz * c))
    )
    body = body.cut(cutter)

# ---------------- lanyard hole through the back ----------------
body = body.cut(
    cq.Workplane("XZ")
    .moveTo(14, 26)
    .circle(4.5)
    .extrude(W + 60.0)
    .translate((0, (W + 60.0) / 2.0, 0))
)

# ---------------- recesses for rubber grip pads on the base ----------------
for x in (24.0, 62.0, 100.0):
    body = body.cut(
        cq.Workplane("XY").box(12.0, 50.0, 2.6).translate((x, 0, 1.2))
    )

result = body