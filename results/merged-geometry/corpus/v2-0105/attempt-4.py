import cadquery as cq
from math import radians, sin, cos

# ---------------- parameters ----------------
TILT   = radians(8.0)     # arm slopes gently downward toward the tip (drains away from wall)
ROD_R  = 5.0              # 10 mm arm - big radius, no creasing of wet fabric
BALL_R = 6.5              # anti-snag ball tip
BEND_R = 14.0             # centreline radius of the up-turn
ARM_LEN = 32.0
PLATE_T = 8.0
Z_ROOT = 36.0
PLATE_W = 50.0
PLATE_H = 80.0

dx, dz = cos(-TILT), sin(-TILT)      # arm heading (slightly downward)
nx, nz = -sin(-TILT), cos(-TILT)     # left normal

P0 = (PLATE_T, Z_ROOT)                                    # arm axis at plate face
P1 = (P0[0] + ARM_LEN*dx, P0[1] + ARM_LEN*dz)             # end of straight run
C  = (P1[0] + BEND_R*nx, P1[1] + BEND_R*nz)               # bend centre
P2 = (C[0], C[1] - BEND_R)                                # bend end, heading up
a0 = -98.0
Pm = (C[0] + BEND_R*cos(radians(a0+49.0)), C[1] + BEND_R*sin(radians(a0+49.0)))
P3 = (P2[0], P2[1] + 5.5)                                 # rod tip
S  = (P0[0] - 4.0*dx, P0[1] - 4.0*dz)                     # start a bit inside the plate

# ---------------- mounting plate (flat wall plate, rounded) ----------------
plate = (
    cq.Workplane("XZ")
    .moveTo(-19, 0).lineTo(19, 0)
    .threePointArc((23.24, 1.76), (25, 6))
    .lineTo(25, 55)
    .threePointArc((0, PLATE_H), (-25, 55))
    .lineTo(-25, 6)
    .threePointArc((-23.24, 1.76), (-19, 0))
    .close()
    .extrude(-PLATE_T)
)

# ---------------- hook arm (cylinder + revolved bend + tip cylinder) ----------------
d3 = cq.Vector(0, dx, dz)
# straight run, 1 mm past the bend start so no coincident faces
straight = cq.Solid.makeCylinder(ROD_R, 37.0, cq.Vector(0, S[0], S[1]), d3)

# 98 deg bend: revolve a disc that lies in a plane containing the bend axis
bend_plane = cq.Plane(origin=(0, P1[0], P1[1]), xDir=(1, 0, 0), normal=(dx, dz, 0))
bend = (
    cq.Workplane(bend_plane)
    .circle(ROD_R)
    .revolve(98.0, (0, C[0], C[1]), (1, C[0], C[1]))
)

# short vertical run to the tip
tip = cq.Solid.makeCylinder(ROD_R, P3[1] - P2[1] + 1.0,
                            cq.Vector(0, P2[0], P2[1] - 1.0), cq.Vector(0, 0, 1))

arm = (
    cq.Workplane(obj=straight)
    .union(bend)
    .union(cq.Workplane(obj=tip))
)

# ---------------- root cone (prints at ~40 deg, no overhang problem) ----------------
cone = cq.Solid.makeCone(11.0, 4.0, 12.0, cq.Vector(0, PLATE_T, Z_ROOT), cq.Vector(dx, dz, 0))

# ---------------- ball tip ----------------
ball = cq.Solid.makeSphere(BALL_R, cq.Vector(0, P3[0], P3[1]))

# ---------------- assemble ----------------
part = (
    plate
    .union(cq.Workplane(obj=cone))
    .union(cq.Workplane(obj=arm))
    .union(cq.Workplane(obj=ball))
)

# ---------------- countersunk screw holes (2, on the vertical centreline) ----------------
for zc in (13.0, 58.0):
    bore = cq.Solid.makeCylinder(2.4, 24.0, cq.Vector(0, PLATE_T, zc), cq.Vector(0, -1, 0))
    sink = cq.Solid.makeCone(4.3, 2.4, 1.9, cq.Vector(0, PLATE_T, zc), cq.Vector(0, -1, 0))
    part = part.cut(cq.Workplane(obj=bore)).cut(cq.Workplane(obj=sink))

result = part