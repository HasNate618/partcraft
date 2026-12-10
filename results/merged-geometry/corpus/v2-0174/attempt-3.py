import cadquery as cq
import math

PITCH = 5.0
R_START = 6.5
R_END = 25.5
GROOVE_W = 3.0
THICK = 6.0
GROOVE_DEPTH = 4.0

a = PITCH / (2.0 * math.pi)
theta_end = (R_END - R_START) / a

N = 240
pts = []
for i in range(N + 1):
    th = theta_end * i / N
    r = R_START + a * th
    pts.append(cq.Vector(r * math.cos(th), r * math.sin(th), THICK))

spiral_path = cq.Wire.assembleEdges([cq.Edge.makeSpline(pts)])

th0 = 0.0
p0 = cq.Vector(R_START * math.cos(th0), R_START * math.sin(th0), THICK)
tangent = cq.Vector(a * math.cos(th0) - R_START * math.sin(th0),
                    a * math.sin(th0) + R_START * math.cos(th0), 0.0).normalized()
outward = cq.Vector(tangent.y, -tangent.x, 0.0).normalized()

prof_plane = cq.Plane(origin=p0, xDir=outward, normal=tangent)
top_z = THICK + 1.0
bot_z = THICK - GROOVE_DEPTH
yc = -(top_z + bot_z) / 2.0
hh = top_z - bot_z

prof = cq.Workplane(prof_plane).center(0.0, yc).rect(GROOVE_W, hh)
print("profile face area:", prof.val().Area())

path_wp = cq.Workplane("XY").newObject([spiral_path])
groove = prof.sweep(path_wp, isFrenet=True)
print("swept volume:", groove.val().Volume())
print("swept bbox:", groove.val().BoundingBox())

result = groove