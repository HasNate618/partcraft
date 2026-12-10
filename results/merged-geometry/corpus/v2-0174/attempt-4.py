import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
DISC_D = 70.0
DISC_R = DISC_D / 2.0
THICK = 6.0                 # disc thickness

GROOVE_W = 3.0              # channel width
GROOVE_DEPTH = 4.0          # cut depth into top face
PITCH = 5.0                 # spiral pitch
R_START = 6.5               # spiral start radius (just outside boss)
R_END = 25.5                # spiral end radius

BOSS_D = 10.0
BOSS_R = BOSS_D / 2.0
BOSS_H = 4.0                # rises 4 mm above the top face

HOLE_D = 5.0
HOLE_R = HOLE_D / 2.0
HOLE_RPOS = 30.5            # hole centre radius near the rim

# ---------------- Archimedean spiral path on the top face ----------------
a = PITCH / (2.0 * math.pi)          # radius growth per radian
theta_end = (R_END - R_START) / a    # ~3.8 turns

N = 240
pts = []
for i in range(N + 1):
    th = theta_end * i / N
    r = R_START + a * th
    pts.append(cq.Vector(r * math.cos(th), r * math.sin(th), THICK))
spiral_path = cq.Wire.assembleEdges([cq.Edge.makeSpline(pts)])
path_wp = cq.Workplane("XY").newObject([spiral_path])

# ---------------- profile frame at the path start ----------------
th0 = 0.0
p0 = cq.Vector(R_START * math.cos(th0), R_START * math.sin(th0), THICK)
tangent = cq.Vector(a * math.cos(th0) - R_START * math.sin(th0),
                    a * math.sin(th0) + R_START * math.cos(th0), 0.0).normalized()
outward = cq.Vector(tangent.y, -tangent.x, 0.0).normalized()   # radial, in plane

prof_plane = cq.Plane(origin=p0, xDir=outward, normal=tangent)
# local y axis = normal x xDir = -Z, so local y = -z
top_z = THICK + 1.0                 # margin above the face
bot_z = THICK - GROOVE_DEPTH        # groove floor
yc = -(top_z + bot_z) / 2.0
hh = top_z - bot_z

groove = (cq.Workplane(prof_plane)
          .center(0.0, yc)
          .rect(GROOVE_W, hh)
          .sweep(path_wp, isFrenet=True))

# ---------------- solid body ----------------
disc = cq.Workplane("XY").circle(DISC_R).extrude(THICK)
part = disc.cut(groove)

boss = cq.Workplane("XY").workplane(offset=THICK).circle(BOSS_R).extrude(BOSS_H)
part = part.union(boss)

hole = (cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(HOLE_RPOS, 0.0)
        .circle(HOLE_R)
        .extrude(THICK + 2.0))
part = part.cut(hole)

result = part