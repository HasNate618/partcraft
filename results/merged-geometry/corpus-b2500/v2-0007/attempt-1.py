import cadquery as cq
import math

# ---- Parameters (mm) ----
L = 110.0      # length front tip -> back
W  = 60.0      # width
H  = 22.0      # height at back
TIP = 2.5      # thickness of leading edge
R  = 8.0       # plan-corner radius

a = math.degrees(math.atan2(H - TIP, L))   # ramp angle ~10.1 deg

# ---- Base block with rounded plan corners ----
solid = (
    cq.Workplane("XY")
    .rect(L, W)
    .vertices()
    .fillet(R)
    .extrude(H)
)

# ---- Ramp cut: plane through (front, TIP) and (back, H) ----
ca = math.cos(math.radians(a))
sa = math.sin(math.radians(a))
ramp = cq.Plane(
    origin=(-L / 2.0, 0, TIP),
    xDir=(ca, 0, sa),
    normal=(-sa, 0, ca),
)
solid = solid.cut(
    cq.Workplane(ramp).box(4 * L, 3 * W, 60, centered=(True, True, False))
)

# ---- Grip grooves across the ramp (full-width pockets, 5 mm side rails) ----
ramp_len = math.hypot(L, H - TIP)
n = 6
u0 = 28.0
du = (ramp_len - 34.0 - u0) / (n - 1)
for i in range(n):
    u = u0 + i * du
    solid = solid.cut(
        cq.Workplane(ramp)
        .center(u, 0)
        .box(3.0, W - 10.0, 6.0)
    )

# ---- Lanyard hole through the sides (rear region) ----
solid = solid.cut(
    cq.Workplane("XZ").workplane(offset=0)
    .center(L / 2.0 - 14.0, 12.0)
    .circle(4.0)
    .extrude(W)
    .translate((0, W / 2.0, 0))
)

result = solid