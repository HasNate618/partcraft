import cadquery as cq
from math import radians, sin, cos

# ---------------- parameters ----------------
BASE_X, BASE_Y, BASE_Z = 80.0, 57.0, 8.0
BASE_CY = 3.0
BASE_R = 11.0

ARM_W = 40.0
DISC_R = 19.0
DISC_T = 13.0
PUCK_D = 28.4
PUCK_DEPTH = 5.0
TILT = 45.0            # disc axis tilt from vertical
CABLE_W = 10.0

t = radians(TILT)
N = cq.Vector(0.0, -sin(t), cos(t))     # disc face normal (forward + up)
V = cq.Vector(0.0, cos(t), sin(t))      # in-plane "up-slope" direction

P0 = cq.Vector(0.0, 6.0, 56.0)          # centre of the disc's back face
disc_plane = cq.Plane(origin=P0, xDir=cq.Vector(1, 0, 0), normal=N)

# ---------------- base ----------------
base = (cq.Workplane("XY")
        .box(BASE_X, BASE_Y, BASE_Z, centered=(True, True, False))
        .translate((0, BASE_CY, 0))
        .edges("|Z").fillet(BASE_R)
        .edges(">Z").fillet(2.0))

# ---------------- arm / tower ----------------
half = DISC_R + 1.0                      # half length of the tilted face
Th = (P0.y + half * cos(t), P0.z + half * sin(t))
Tl = (P0.y - half * cos(t), P0.z - half * sin(t))
arm_pts = [(-18.0, 4.0), (28.0, 4.0), (28.0, 58.0), Th, Tl]
arm = (cq.Workplane("YZ").polyline(arm_pts).close()
       .extrude(ARM_W / 2.0, both=True))

# ---------------- head disc (holds the charging puck) ----------------
head = cq.Workplane(disc_plane).circle(DISC_R).extrude(DISC_T)

# puck recess in the front face
recess = (cq.Workplane(disc_plane)
          .workplane(offset=DISC_T - PUCK_DEPTH)
          .circle(PUCK_D / 2.0)
          .extrude(PUCK_DEPTH + 1.0))

# cable exit notch through the lower rim
notch = (cq.Workplane(disc_plane)
         .workplane(offset=DISC_T - PUCK_DEPTH)
         .center(0.0, -13.0)
         .rect(CABLE_W, 26.0)
         .extrude(6.0))

result = base.union(arm).union(head).cut(recess).cut(notch)