import cadquery as cq
from math import sin, cos, radians

# ---- parameters (mm) ----
W, D = 180.0, 100.0          # base width (X), depth (Y)
BASE_T, WALL_T = 8.0, 4.0    # base thickness, wall thickness
BACK_H = 90.0                # back wall height above base top
SLOT_W = 12.0                # slot width (perpendicular to phone face)
SLOT_ANG = 75.0              # slot / phone lean angle from horizontal
DIV = 20.0                   # divider between the two slots
CH_W = 8.0                   # cable channel width
FLOOR_Z = 2.0                # groove floor height above base bottom
CORNER_R, TOP_R = 12.0, 8.0

TOP_Z = BASE_T + BACK_H      # 98

# ---- derived geometry ----
ang = radians(90.0 - SLOT_ANG)
ax, az = sin(ang), cos(ang)          # along-slot dir (Y,Z)  (0.2588, 0.9659)
nx, nz = -az, ax                     # slot normal, forward-up (-0.9659, 0.2588)
P0y, P0z = D - WALL_T, TOP_Z         # back wall front-top edge (96, 98)

def line_y(y0, z0, z):
    return y0 + ax * (z - z0) / az

back_y = lambda z: line_y(P0y, P0z, z)                                   # slot back wall
front_y = lambda z: line_y(P0y + SLOT_W * nx, P0z + SLOT_W * nz, z)      # slot front plane

TOP_CUT = 10.0
fy = front_y(BASE_T)                 # vertical groove front wall
poly = [(back_y(TOP_CUT), TOP_CUT), (back_y(FLOOR_Z), FLOOR_Z), (fy, FLOOR_Z), (fy, TOP_CUT)]

slot_len = (W - 2 * WALL_T - DIV) / 2.0
slot_x0 = [WALL_T, W - WALL_T - slot_len]
CH_END = 69.5

# ---- base plate ----
base = (cq.Workplane("XY")
        .box(W, D, BASE_T, centered=(False, False, False))
        .edges("|Z").edges("<Y").fillet(CORNER_R))

# ---- back wall ----
wall = (cq.Workplane("XY")
        .box(W, WALL_T, TOP_Z, centered=(False, False, False))
        .translate((0, D - WALL_T, 0)))
wall = wall.edges("|Y").edges(">Z").fillet(TOP_R)

part = base.union(wall)

# ---- two angled phone slots ----
for x0 in slot_x0:
    prof = cq.Workplane("YZ").polyline(poly).close()
    part = part.cut(prof.extrude(slot_len).translate((x0, 0, 0)))

# ---- two cable channels (8 mm) ----
for xc in [WALL_T + slot_len / 2.0, W - WALL_T - slot_len / 2.0]:
    ch = (cq.Workplane("XY")
          .box(CH_W, CH_END, 12.0, centered=(False, False, False))
          .translate((xc - CH_W / 2.0, 0.0, -1.0)))
    part = part.cut(ch)

# ---- strengthen the internal corner where the back wall meets the base ----
part = part.edges(cq.selectors.NearestToPointSelector((W / 2.0, D - WALL_T, BASE_T))).fillet(3.0)

result = part