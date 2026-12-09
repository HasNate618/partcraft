import cadquery as cq
from math import radians, cos, sin

# --- parameters (mm) ---
plate_L, plate_W, plate_T = 50.0, 30.0, 5.0
rod_d = 16.0            # rod socket bore
socket_depth = 25.0     # bore depth along rod axis
wall = 5.0              # socket wall
angle = 60.0            # rod axis angle from base plate plane

r_out = rod_d / 2 + wall   # 13.0
r_in = rod_d / 2           # 8.0

ux, uz = cos(radians(angle)), sin(radians(angle))
axis = cq.Vector(ux, 0.0, uz)
A = cq.Vector(-5.0, 0.0, 0.0)          # axis pierces plate bottom at x=-5

def P(t):
    return A.add(axis.multiply(t))

def wp_at(t):
    return cq.Workplane(cq.Plane(origin=P(t), normal=axis, xDir=cq.Vector(0, 1, 0)))

t_bore_bot = 12.0                       # bore floor, clears plate top (z=6.39)
t_bore_top = t_bore_bot + socket_depth  # 37.0
t_out_bot = -12.0                       # buried below plate bottom

# base plate
plate = cq.Workplane("XY").box(plate_L, plate_W, plate_T, centered=(True, True, False))

# tilted socket, 26 mm OD
socket = wp_at(t_out_bot).circle(r_out).extrude(t_bore_top - t_out_bot)

# blind bore, 16 mm dia x 25 mm deep
bore = wp_at(t_bore_bot).circle(r_in).extrude(socket_depth + 6.0)

# 1 mm lead-in chamfer at the bore mouth
cham = cq.Solid.makeCone(
    r_in, r_in + 1.0, 1.0,
    cq.Vector(P(t_bore_top - 1.0)),
    cq.Vector(axis),
)

part = plate.union(socket).cut(bore).cut(cham)

# flat bottom: remove anything below the build plate
part = part.cut(cq.Workplane("XY").box(200, 200, 100, centered=(True, True, False))
                .translate((0, 0, -100)))

# 4 x Ø4.5 mounting holes
for sx in (-1, 1):
    for sy in (-1, 1):
        part = part.cut(
            cq.Workplane("XY").center(20 * sx, 10 * sy).circle(2.25).extrude(20)
        )

result = part.clean()