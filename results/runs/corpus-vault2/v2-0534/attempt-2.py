import cadquery as cq
import math

# ---------------- parameters ----------------
W, D, H = 160.0, 90.0, 100.0      # overall envelope
BASE_T = 10.0                     # solid base slab
WALL = 3.0                        # wall thickness
SLOT_W = 12.0                     # phone slot width (measured perpendicular to phone)
ANG = 70.0                        # phone slot angle from horizontal
TOP_Z = 60.0                      # top of phone cradle
LIP_H = 22.0                      # top of front lip
PUCK_D = 45.0                     # watch puck recess diameter
PUCK_DEPTH = 5.0                  # recess depth (base stays solid below)
CRADLE_W = 98.0                   # width of phone cradle (left side)
SLOT_Y0 = 0.0                     # y of slot floor rear corner (sits on base top)

a = math.radians(ANG)
ux, uz = math.cos(a), math.sin(a)      # along phone plane, leaning back
nx, nz = -math.sin(a), math.cos(a)     # slot normal (forward + up)

# slot floor = flat top of the base slab; both slot walls rise from it at 70 deg
Ey, Ez = SLOT_Y0, BASE_T
# bottom of slot front wall (front wall is offset SLOT_W perpendicular from back wall)
Dy, Dz = Ey + nx * SLOT_W, Ez
# where slot front wall meets top of front lip
t1 = (LIP_H - Dz) / uz
Cy = Dy + ux * t1
# where slot back wall reaches top of cradle
t2 = (TOP_Z - Ez) / uz
Fy = Ey + ux * t2

profile = [
    (-D / 2, 0.0),
    (-D / 2, LIP_H),
    (Cy, LIP_H),
    (Dy, Dz),
    (Ey, Ez),
    (Fy, TOP_Z),
    (D / 2 - WALL, TOP_Z),
    (D / 2 - WALL, 0.0),
]

# ---------------- base slab ----------------
body = cq.Workplane("XY").box(W, D, BASE_T, centered=(True, True, False))

# ---------------- full width back wall (3 mm) ----------------
body = body.union(
    cq.Workplane("XY")
    .box(W, WALL, H - BASE_T, centered=(True, True, False))
    .translate((0, D / 2 - WALL / 2, BASE_T))
)

# ---------------- phone cradle (left) ----------------
cradle = (
    cq.Workplane("YZ")
    .polyline(profile)
    .close()
    .extrude(CRADLE_W)
    .translate((-W / 2, 0, 0))
)
body = body.union(cradle)

# ---------------- watch puck recess ----------------
puck_x = W / 2 - 32.5                      # 47.5
body = body.cut(
    cq.Workplane("XY")
    .workplane(offset=BASE_T - PUCK_DEPTH)
    .center(puck_x, 0)
    .circle(PUCK_D / 2)
    .extrude(PUCK_DEPTH + 1)
)

# cable channel from recess to back face (runs under the back wall)
body = body.cut(
    cq.Workplane("XY")
    .box(10.0, 23.5, 4.0, centered=False)
    .translate((puck_x - 5.0, PUCK_D / 2, BASE_T - 4.0))
)

# ---------------- 3 mm rims around the watch tray ----------------
body = body.union(
    cq.Workplane("XY")
    .box(WALL, 87.0, 12.0, centered=False)
    .translate((W / 2 - WALL, -D / 2, BASE_T))
)
body = body.union(
    cq.Workplane("XY")
    .box(62.0, WALL, 12.0, centered=False)
    .translate((18.0, -D / 2, BASE_T))
)

result = body