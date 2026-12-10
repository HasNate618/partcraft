import cadquery as cq
import math

R_out = 13.4
R_in = 10.4
W = 25.0
HALF = 12.5

# C-shaped clamp: 3 mm wall, 20.8 mm bore, 25 mm wide along the bar
outer = cq.Workplane("XZ").circle(R_out).extrude(HALF, both=True)
inner = cq.Workplane("XZ").circle(R_in).extrude(HALF, both=True)
clamp = outer.cut(inner)

# Bottom mouth, 120 deg opening (lips at 210 and 330 deg)
p1 = (0.0, 0.0)
p2 = (30.0 * math.cos(math.radians(210)), 30.0 * math.sin(math.radians(210)))
p3 = (30.0 * math.cos(math.radians(330)), 30.0 * math.sin(math.radians(330)))
mouth = cq.Workplane("XZ").polyline([p1, p2, p3]).close().extrude(HALF, both=True)
clamp = clamp.cut(mouth)

# Long back plate / towel hook spine from the left lip
plate = cq.Workplane("XY").box(3.0, W, 68.6).translate((-10.4, 0.0, -39.3))

# Bottom towel-hook foot and upturned retaining lip
foot = cq.Workplane("XY").box(11.9, W, 3.6).translate((-5.95, 0.0, -74.8))
upturn = cq.Workplane("XY").box(3.0, W, 7.6).translate((0.5, 0.0, -69.8))

# 40 mm lever arm from the right lip, used to spring the C open
A = (10.6, -6.0)
B = (18.0, -45.3)
dx = B[0] - A[0]
dz = B[1] - A[1]
L = math.hypot(dx, dz)
u = (dx / L, dz / L)
n = (-u[1], u[0])
t = 1.5
A_l = (A[0] - n[0] * t, A[1] - n[1] * t)
A_r = (A[0] + n[0] * t, A[1] + n[1] * t)
B_l = (B[0] - n[0] * t, B[1] - n[1] * t)
B_r = (B[0] + n[0] * t, B[1] + n[1] * t)
lever = cq.Workplane("XZ").polyline([A_l, A_r, B_r, B_l]).close().extrude(HALF, both=True)

# Single-piece solid
result = clamp.union(plate).union(foot).union(upturn).union(lever)
result = result.clean()