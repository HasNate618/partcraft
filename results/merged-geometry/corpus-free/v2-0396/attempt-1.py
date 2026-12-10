import math
import cadquery as cq
from cadquery import Vector

# ---------------- parameters (mm) ----------------
BASE_W, BASE_D, BASE_H, BASE_R = 78.0, 56.0, 8.0, 10.0   # plinth
TOWER_W    = 46.0          # tower width (X)
FRONT_Y0   = -22.0         # front face at base level
BACK_Y     = 22.0          # vertical back face
TOP_Z      = 84.0          # overall height
LEAN       = 20.0          # lean back angle from vertical (deg)

PUCK_DIA   = 31.0          # charging puck recess
PUCK_DEPTH = 5.5           # puck thickness allowance

# ---------------- derived geometry ----------------
rise = TOP_Z - BASE_H
dy   = rise * math.tan(math.radians(LEAN))
front_top_y = FRONT_Y0 + dy

# slope unit vector in the YZ plane, and its outward normal
slope = Vector(0, dy, rise).normalized()
n_out = Vector(0, -slope.z, slope.y)      # points forward/up out of the sloped face
n_in  = n_out.multiply(-1.0)

t_puck  = 50.0                                    # distance up the slope to puck centre
face_pt = Vector(0, FRONT_Y0, BASE_H).add(slope.multiply(t_puck))
floor_pt = face_pt.add(n_in.multiply(PUCK_DEPTH))

# ---------------- base plinth ----------------
base = (
    cq.Workplane("XY")
    .box(BASE_W, BASE_D, BASE_H, centered=(True, True, False))
    .edges("|Z")
    .fillet(BASE_R)
)

# ---------------- leaning tower ----------------
profile = [
    (FRONT_Y0, BASE_H),      # front bottom
    (front_top_y, TOP_Z),    # front top
    (BACK_Y, TOP_Z),         # back top
    (BACK_Y, BASE_H),        # back bottom
]
tower = (
    cq.Workplane("YZ")
    .polyline(profile)
    .close()
    .extrude(TOWER_W / 2.0, both=True)
)

# rounded vertical corner edges (front pair, then back pair)
tower = tower.edges(
    cq.selectors.BoxSelector((-TOWER_W/2 - 3, -16, 40), (TOWER_W/2 + 3, -2, 52))
).fillet(4.0)
tower = tower.edges(
    cq.selectors.BoxSelector((-TOWER_W/2 - 3, 16, 40), (TOWER_W/2 + 3, 30, 52))
).fillet(4.0)
# rounded top edges so the watch band drapes over smoothly
tower = tower.edges(
    cq.selectors.BoxSelector((-TOWER_W/2 - 3, 0, 80), (TOWER_W/2 + 3, 30, 90))
).fillet(3.5)

body = base.union(tower)

# ---------------- puck recess ----------------
pocket = cq.Solid.makeCylinder(
    PUCK_DEPTH + 3.0, PUCK_DIA / 2.0, face_pt.add(n_out.multiply(3.0)), n_in
)

# ---------------- cable channel straight out the back ----------------
cable = cq.Solid.makeCylinder(
    28.0, 5.5, floor_pt.add(n_out.multiply(2.0)), n_in
)

# ---------------- adhesive foot pockets ----------------
feet = (
    cq.Workplane("XY")
    .pushPoints([(28, 18), (-28, 18), (28, -18), (-28, -18)])
    .circle(6.0)
    .extrude(1.6)
)

result = body.cut(pocket).cut(cable).cut(feet)