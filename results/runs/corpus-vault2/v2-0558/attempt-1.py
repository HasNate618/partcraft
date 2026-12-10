import cadquery as cq
import math

# ---- parameters (mm) ----
W = 340.0        # overall width  (X)
D = 230.0        # overall depth  (Y)
H = 55.0         # rear height    (Z)
LIP_H = 20.0     # front lip height above the desk
LIP_T = 25.5     # front lip block depth (set by the 15 deg incline run)
PLAT_T = 6.0     # platform plate thickness (normal to the incline)
WALL = 4.0       # side / rear wall thickness
ANG = 15.0       # platform incline
FEET_D = 10.0    # rubber foot recess diameter
FEET_Z = 2.0     # rubber foot recess depth

t = math.tan(math.radians(ANG))
run = H / t                  # horizontal run of the incline = 205.2
y_tip = D - run              # 24.79 : incline meets the desk level

# ---- wedge body: incline at exactly 15 deg from (y_tip,0) to (D,H) ----
wedge = (cq.Workplane("YZ")
         .polyline([(y_tip, 0.0), (D, 0.0), (D, H)])
         .close()
         .extrude(W))

# ---- front lip (20 mm tall, at the very front) ----
lip = (cq.Workplane("YZ")
       .polyline([(0.0, 0.0), (LIP_T, 0.0), (LIP_T, LIP_H), (0.0, LIP_H)])
       .close()
       .extrude(W))

body = wedge.union(lip)

# ---- hollow interior, open at the bottom ----
off = PLAT_T / math.cos(math.radians(ANG))       # vertical offset of the ceiling
y_front = 70.0
z_front = H - off - (D - y_front) * t
y_rear = D - WALL
z_rear = H - off - (D - y_rear) * t
cav = (cq.Workplane("YZ")
       .polyline([(y_front, 0.0), (y_rear, 0.0), (y_rear, z_rear), (y_front, z_front)])
       .close()
       .extrude(W - 2.0 * WALL)
       .translate((WALL, 0.0, 0.0)))
body = body.cut(cav)

# ---- rear corner pads: solid landing pads for the rear rubber feet ----
for x0 in (WALL, W - WALL - 26.0):
    pad = (cq.Workplane("XY")
           .box(26.0, 26.0, 18.0, centered=False)
           .translate((x0, D - WALL - 26.0, 0.0)))
    body = body.union(pad)

# ---- rubber foot recesses, 10 mm dia x 2 mm deep, at the four corners ----
feet = (cq.Workplane("XY")
        .pushPoints([(15, 15), (W - 15, 15), (15, D - 15), (W - 15, D - 15)])
        .circle(FEET_D / 2.0)
        .extrude(FEET_Z))
result = body.cut(feet)