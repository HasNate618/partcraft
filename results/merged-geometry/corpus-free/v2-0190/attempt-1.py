import cadquery as cq
import math

r = 4.0          # rod radius (8 mm dia rod)
LX = 106.0       # leg centreline X (outer width 220)
TOPZ = 296.0     # top rod centreline (outer 300)
R_TOP = 40.0     # top bend centreline radius
R_FOOT = 20.0    # foot bend centreline radius
FOOT_Z = 4.0     # foot centreline height (rod rests on bed)
FOOT_TIP = -60.0 # foot tip Y
BEND_END = -20.0 # Y where foot bend finishes
LEG_TOP = TOPZ - R_TOP  # 256
LEG_BOT = FOOT_Z + R_FOOT  # 24

def arc_mid(c, p1, p2):
    """midpoint of a 90 deg arc (centre c, endpoints p1,p2)"""
    u1 = [p1[i] - c[i] for i in range(3)]
    u2 = [p2[i] - c[i] for i in range(3)]
    n1 = math.sqrt(sum(v * v for v in u1))
    n2 = math.sqrt(sum(v * v for v in u2))
    R = n1
    s = [u1[i] / n1 + u2[i] / n2 for i in range(3)]
    ns = math.sqrt(sum(v * v for v in s))
    return tuple(c[i] + R * s[i] / ns for i in range(3))

# ---------------- main inverted-U hoop with feet ----------------
P0 = (LX, FOOT_TIP, FOOT_Z)
P1 = (LX, BEND_END, FOOT_Z)
P2 = (LX, 0.0, LEG_BOT)
P3 = (LX, 0.0, LEG_TOP)
P4 = (LX - R_TOP, 0.0, TOPZ)
P5 = (-(LX - R_TOP), 0.0, TOPZ)
P6 = (-LX, 0.0, LEG_TOP)
P7 = (-LX, 0.0, LEG_BOT)
P8 = (-LX, BEND_END, FOOT_Z)
P9 = (-LX, FOOT_TIP, FOOT_Z)

a1c = (LX, BEND_END, LEG_BOT)
a2c = (LX - R_TOP, 0.0, LEG_TOP)
a3c = (-(LX - R_TOP), 0.0, LEG_TOP)
a4c = (-LX, BEND_END, LEG_BOT)

edges = [
    cq.Edge.makeLine(cq.Vector(*P0), cq.Vector(*P1)),
    cq.Edge.makeThreePointArc(cq.Vector(*P1), cq.Vector(*arc_mid(a1c, P1, P2)), cq.Vector(*P2)),
    cq.Edge.makeLine(cq.Vector(*P2), cq.Vector(*P3)),
    cq.Edge.makeThreePointArc(cq.Vector(*P3), cq.Vector(*arc_mid(a2c, P3, P4)), cq.Vector(*P4)),
    cq.Edge.makeLine(cq.Vector(*P4), cq.Vector(*P5)),
    cq.Edge.makeThreePointArc(cq.Vector(*P5), cq.Vector(*arc_mid(a3c, P5, P6)), cq.Vector(*P6)),
    cq.Edge.makeLine(cq.Vector(*P6), cq.Vector(*P7)),
    cq.Edge.makeThreePointArc(cq.Vector(*P7), cq.Vector(*arc_mid(a4c, P7, P8)), cq.Vector(*P8)),
    cq.Edge.makeLine(cq.Vector(*P8), cq.Vector(*P9)),
]
hoop_wire = cq.Wire.assembleEdges(edges)

prof = cq.Workplane(cq.Plane(origin=cq.Vector(*P0),
                             xDir=cq.Vector(1, 0, 0),
                             normal=cq.Vector(0, 1, 0))).circle(r)
hoop = prof.sweep(cq.Workplane("XY").newObject([hoop_wire]),
                  makeSolid=True, isFrenet=False, transition="right")

# ---------------- clip bar across the back at 200 mm height ----------------
CZ = 200.0
RB = 6.0
CBY = -2.0   # start inside the leg so the parts fuse
CB_ARM_Y = 15.0 - RB   # 9
CB_X = LX - RB         # 100

A = (LX, CBY, CZ)
B = (LX, CB_ARM_Y, CZ)
C = (CB_X, 15.0, CZ)
D = (-CB_X, 15.0, CZ)
E = (-LX, CB_ARM_Y, CZ)
F = (-LX, CBY, CZ)

b1c = (CB_X, CB_ARM_Y, CZ)
b2c = (-CB_X, CB_ARM_Y, CZ)

cedges = [
    cq.Edge.makeLine(cq.Vector(*A), cq.Vector(*B)),
    cq.Edge.makeThreePointArc(cq.Vector(*B), cq.Vector(*arc_mid(b1c, B, C)), cq.Vector(*C)),
    cq.Edge.makeLine(cq.Vector(*C), cq.Vector(*D)),
    cq.Edge.makeThreePointArc(cq.Vector(*D), cq.Vector(*arc_mid(b2c, D, E)), cq.Vector(*E)),
    cq.Edge.makeLine(cq.Vector(*E), cq.Vector(*F)),
]
clip_wire = cq.Wire.assembleEdges(cedges)

cprof = cq.Workplane(cq.Plane(origin=cq.Vector(*A),
                              xDir=cq.Vector(1, 0, 0),
                              normal=cq.Vector(0, 1, 0))).circle(r)
clip = cprof.sweep(cq.Workplane("XY").newObject([clip_wire]),
                   makeSolid=True, isFrenet=False, transition="right")

result = hoop.union(clip).clean()